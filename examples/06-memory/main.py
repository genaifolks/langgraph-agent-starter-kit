from tempfile import TemporaryDirectory
from langgraph.checkpoint.sqlite import SqliteSaver
from support_agent.graph import build_graph, config, request
from support_agent.tools import RefundLedger

with TemporaryDirectory() as tmp:
    cfg = config("alice")
    ledger = RefundLedger(tmp + "/ledger.sqlite")
    with SqliteSaver.from_conn_string(tmp + "/checkpoint.sqlite") as saver:
        build_graph(ledger, checkpointer=saver).invoke(request("track", "one"), cfg)
    with SqliteSaver.from_conn_string(tmp + "/checkpoint.sqlite") as saver:
        g = build_graph(ledger, checkpointer=saver)
        print("Restored:", g.get_state(cfg).values["status"])
        print(g.invoke(request("policy", "two"), cfg)["audit"])
