from tempfile import TemporaryDirectory
from support_agent.graph import build_graph, config, request, run
from support_agent.tools import RefundLedger

def unavailable(*args):
    print("Injected timeout")
    raise TimeoutError("synthetic")

with TemporaryDirectory() as tmp:
    g = build_graph(RefundLedger(tmp + "/ledger.sqlite"), lookup=unavailable)
    print(run(g, request("track order", "a"), config("a")))
