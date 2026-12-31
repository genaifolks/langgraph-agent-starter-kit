from typing import TypedDict, Annotated
from operator import add
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    query: str
    audit: Annotated[list[str], add]

g = StateGraph(State)
g.add_node("receive", lambda s: {"audit": ["received"]})
g.add_node("inspect", lambda s: {"audit": ["inspected"]})
g.add_edge(START, "receive")
g.add_edge("receive", "inspect")
g.add_edge("inspect", END)
result = g.compile().invoke({"query": "order", "audit": []})
assert result["audit"] == ["received", "inspected"]
print(result)
