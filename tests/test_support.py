import pytest
from langgraph.types import Command
from langgraph.checkpoint.sqlite import SqliteSaver
from support_agent.graph import build_graph, config, request, run, classify
from support_agent.tools import RefundLedger, order_lookup
from support_agent.model import Decision

@pytest.fixture
def ledger(tmp_path):
    return RefundLedger(str(tmp_path / "refunds.sqlite"))

@pytest.mark.parametrize("query,intent", [("refund", "refund"), ("track order", "tracking"),
    ("policy", "policy"), ("hello", "unknown")])
def test_triage(query, intent):
    assert classify(query) == intent

def test_tracking(ledger):
    result = build_graph(ledger).invoke(request("track order", "a"), config("a"))
    assert result["calls"] == ["order", "shipping", "policy"]
    assert result["status"] == "complete" and "delayed" in result["response"]

def test_policy(ledger):
    result = build_graph(ledger).invoke(request("policy", "a"), config("a"))
    assert result["calls"] == ["policy"]

def test_unauthorized(ledger):
    result = build_graph(ledger).invoke(request("track order", "a", "B200"), config("a"))
    assert result["status"] == "escalated" and not result["facts"]

def test_invalid_id(ledger):
    result = build_graph(ledger).invoke(request("track order", "a", "invalid"), config("a"))
    assert result["status"] == "escalated"

def test_approval_and_dedup(ledger):
    g = build_graph(ledger)
    for key, expected in [("a", "simulated"), ("b", "already_simulated")]:
        cfg = config(key)
        assert g.invoke(request("refund", key), cfg)["__interrupt__"]
        result = g.invoke(Command(resume={"decision": "approve", "request_id": key}), cfg)
        assert result["status"] == expected

@pytest.mark.parametrize("decision", [{"decision": "reject", "request_id": "a"},
    {"decision": "approve", "request_id": "wrong"}, "approve"])
def test_rejection(ledger, decision):
    g = build_graph(ledger)
    cfg = config("a")
    g.invoke(request("refund", "a"), cfg)
    assert g.invoke(Command(resume=decision), cfg)["status"] == "rejected"
    assert ledger.execute("A100", "check") == "simulated"

def test_ineligible(ledger):
    g = build_graph(ledger)
    result = g.invoke(request("refund", "a", "B200", "demo-bob"), config("bob"))
    assert result["status"] == "complete" and "Not eligible" in result["response"]

def test_repeat(ledger):
    class Repeater:
        def choose(self, s): return Decision(tool="order")
    r = build_graph(ledger, model=Repeater()).invoke(request("track", "a"), config("a"))
    assert r["calls"] == ["order"] and r["status"] == "escalated"

def test_denied_tool(ledger):
    class Invalid:
        def choose(self, s): return Decision(tool="order")
    r = build_graph(ledger, model=Invalid()).invoke(request("policy", "a"), config("a"))
    assert r["status"] == "escalated" and not r["calls"]

def test_retry(ledger):
    count = 0
    def flaky(*args):
        nonlocal count
        count += 1
        if count == 1: raise TimeoutError()
        return order_lookup(*args)
    r = build_graph(ledger, lookup=flaky).invoke(request("track", "a"), config("a"))
    assert count == 2 and r["status"] == "complete"

def test_retry_exhaustion(ledger):
    count = 0
    def broken(*args):
        nonlocal count
        count += 1
        raise TimeoutError()
    r = run(build_graph(ledger, lookup=broken), request("track", "a"), config("a"))
    assert count == 2 and r["status"] == "escalated"

def test_isolation(ledger):
    g = build_graph(ledger)
    g.invoke(request("track", "a"), config("a"))
    g.invoke(request("track", "b", "B200", "demo-bob"), config("b"))
    assert g.get_state(config("a")).values["facts"]["order"]["owner"] == "demo-alice"
    assert g.get_state(config("b")).values["facts"]["order"]["owner"] == "demo-bob"

def test_durable_resume(ledger, tmp_path):
    path = str(tmp_path / "checkpoints.sqlite")
    cfg = config("a")
    with SqliteSaver.from_conn_string(path) as saver:
        g = build_graph(ledger, checkpointer=saver)
        assert g.invoke(request("refund", "a"), cfg)["__interrupt__"]
    with SqliteSaver.from_conn_string(path) as saver:
        g = build_graph(ledger, checkpointer=saver)
        r = g.invoke(Command(resume={"decision":"approve","request_id":"a"}), cfg)
        assert r["status"] == "simulated"
