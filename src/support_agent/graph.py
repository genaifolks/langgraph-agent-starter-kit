from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, RetryPolicy
from pydantic import ValidationError
from .state import SupportState
from .model import get_model, Decision
from .tools import order_lookup, shipping, policy_search, eligible, escalation
from .tools import RefundLedger

MAX_CALLS = 3

def classify(query: str) -> str:
    q = query.lower()
    if "refund" in q:
        return "refund"
    if any(word in q for word in ("order", "shipping", "arriv", "track")):
        return "tracking"
    if "policy" in q:
        return "policy"
    return "unknown"

def triage(s: SupportState):
    return {"intent": classify(s["query"]), "facts": {}, "calls": [],
            "error": "", "proposed": {}, "approval": "", "status": "running",
            "response": "", "audit": ["triage"]}

def build_graph(ledger: RefundLedger, model=None, checkpointer=None,
                lookup=order_lookup):
    model = model or get_model()
    saver = checkpointer if checkpointer is not None else InMemorySaver()

    def decide(s):
        if len(s["calls"]) >= MAX_CALLS:
            return {"chosen": "finish", "audit": ["budget reached"]}
        try:
            selected = Decision.model_validate(model.choose(s)).tool
        except Exception:
            return {"chosen": "finish", "error": "Model decision failed"}
        allowed = {"tracking": {"order", "shipping", "policy"},
                   "refund": {"order", "policy"}, "policy": {"policy"}}
        if selected == "finish":
            return {"chosen": "finish"}
        if selected not in allowed.get(s["intent"], set()) or selected in s["calls"]:
            return {"chosen": "finish", "error": "Tool denied or repeated"}
        return {"chosen": selected, "audit": ["selected:" + selected]}

    def execute_tool(s):
        name = s["chosen"]
        try:
            if name == "order":
                result = lookup(s["order_id"], s["customer_id"])
            elif name == "shipping":
                result = shipping(s["facts"]["order"])
            elif name == "policy":
                result = policy_search()
            else:
                raise ValueError("Tool not allowed")
        except (ValueError, KeyError, ValidationError):
            return {"error": "Tool input or resource unavailable", "audit": ["tool rejected"]}
        # TimeoutError is handled by RetryPolicy; exhausted retries reach caller.
        return {"facts": {**s["facts"], name: result},
                "calls": [*s["calls"], name], "audit": ["tool:" + name]}

    def resolve(s):
        f = s["facts"]
        required = {"tracking": {"order", "shipping", "policy"},
                    "refund": {"order", "policy"}, "policy": {"policy"}}
        if s["error"] or not required.get(s["intent"], set()) or not (
                required[s["intent"]] <= f.keys()):
            return {"status": "escalated", "response": escalation("insufficient evidence"),
                    "audit": ["escalate"]}
        if s["intent"] == "refund" and eligible(f["order"]):
            return {"proposed": {"order_id": s["order_id"], "policy": "P1",
                                 "request_id": s["request_id"]},
                    "status": "awaiting_approval"}
        if s["intent"] == "refund":
            response = "Not eligible under P1; no refund performed."
        elif s["intent"] == "tracking":
            response = f"Order {s['order_id']}: {f['shipping']['status']}. {f['policy']['text']}"
        else:
            response = f["policy"]["text"]
        return {"response": response, "status": "complete"}

    def approval(s):
        value = interrupt({"action": "simulate_refund", **s["proposed"]})
        # Only a trusted, authenticated caller may submit a resume value.
        approved = isinstance(value, dict) and value.get("decision") == "approve" and (
            value.get("request_id") == s["request_id"])
        return {"approval": "approved" if approved else "rejected",
                "audit": ["approved" if approved else "rejected"]}

    def refund(s):
        # Recheck business rules and ownership, not model assertions.
        if s["approval"] != "approved" or not eligible(
                lookup(s["order_id"], s["customer_id"])):
            return {"status": "rejected", "response": "No refund performed."}
        result = ledger.execute(s["order_id"], s["request_id"])
        return {"status": result, "response": f"Refund {result} (local simulation).",
                "audit": ["refund:" + result]}

    def reject(s):
        return {"status": "rejected", "response": "No refund performed."}

    g = StateGraph(SupportState)
    for name, fn in (("triage", triage), ("decide", decide), ("resolve", resolve),
                     ("approval", approval), ("refund", refund), ("reject", reject)):
        g.add_node(name, fn)
    g.add_node("tool", execute_tool, retry_policy=RetryPolicy(
        max_attempts=2, initial_interval=0.01, jitter=False,
        retry_on=TimeoutError))
    g.add_edge(START, "triage")
    g.add_conditional_edges("triage", lambda s: "resolve" if s["intent"] == "unknown" else "decide",
                            ["resolve", "decide"])
    g.add_conditional_edges("decide", lambda s: "resolve" if s["chosen"] == "finish" else "tool",
                            ["resolve", "tool"])
    g.add_conditional_edges("tool", lambda s: "resolve" if s["error"] else "decide",
                            ["resolve", "decide"])
    g.add_conditional_edges("resolve", lambda s: "approval" if s["status"] == "awaiting_approval" else END,
                            ["approval", END])
    g.add_conditional_edges("approval", lambda s: "refund" if s["approval"] == "approved" else "reject",
                            ["refund", "reject"])
    g.add_edge("refund", END)
    g.add_edge("reject", END)
    return g.compile(checkpointer=saver)

def config(thread: str):
    return {"configurable": {"thread_id": thread}, "recursion_limit": 20}

def request(query: str, request_id: str, order_id="A100", customer_id="demo-alice"):
    return {"query": query, "request_id": request_id, "order_id": order_id,
            "customer_id": customer_id}

def run(graph, payload, cfg):
    """Boundary fallback for exhausted retries; never claims an action succeeded."""
    try:
        return graph.invoke(payload, cfg)
    except TimeoutError:
        return {"status": "escalated", "response": "Temporary service failure; review checkpoint."}
