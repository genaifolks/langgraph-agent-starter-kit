from tempfile import TemporaryDirectory
from pathlib import Path
from langgraph.types import Command
from .graph import build_graph, config, request, run
from .tools import RefundLedger

with TemporaryDirectory() as tmp:
    graph = build_graph(RefundLedger(str(Path(tmp) / "ledger.sqlite")))
    print(run(graph, request("Where is my order?", "t1"), config("tracking"))["response"])
    cfg = config("refund")
    result = run(graph, request("Refund my order", "r1"), cfg)
    print("Pending:", result.get("__interrupt__"))
    print(run(graph, Command(resume={"decision": "approve", "request_id": "r1"}), cfg)["response"])
