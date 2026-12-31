from tempfile import TemporaryDirectory
from support_agent.graph import build_graph, config, request
from support_agent.tools import RefundLedger

with TemporaryDirectory() as tmp:
    g = build_graph(RefundLedger(tmp + "/ledger.sqlite"))
    for event in g.stream(request("track order", "a"), config("a"), stream_mode="updates"):
        print(event)
