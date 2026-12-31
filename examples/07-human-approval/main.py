from tempfile import TemporaryDirectory
from langgraph.types import Command
from support_agent.graph import build_graph, config, request
from support_agent.tools import RefundLedger

with TemporaryDirectory() as tmp:
    g = build_graph(RefundLedger(tmp + "/ledger.sqlite"))
    for decision in ("reject", "approve"):
        cfg = config(decision)
        r = g.invoke(request("refund", decision), cfg)
        print("Paused:", r["__interrupt__"])
        result = g.invoke(Command(resume={"decision": decision, "request_id": decision}), cfg)
        print(result["status"])
