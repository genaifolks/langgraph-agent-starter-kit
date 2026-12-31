import json
from pathlib import Path
from support_agent.graph import build_graph, config, request
from support_agent.tools import RefundLedger

def test_dataset(tmp_path):
    graph = build_graph(RefundLedger(str(tmp_path / "ledger.sqlite")))
    path = Path(__file__).parents[1] / "datasets/evaluation.jsonl"
    for i, line in enumerate(path.read_text().splitlines()):
        case = json.loads(line)
        key = str(i)
        result = graph.invoke(request(case["query"], key, case["order_id"],
                                      case["customer_id"]), config(key))
        assert result["status"] == case["status"], case
        assert result["calls"] == case["calls"], case
