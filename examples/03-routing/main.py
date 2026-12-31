from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from support_agent.graph import classify

class State(TypedDict):
    query: str
    intent: str

g = StateGraph(State)
g.add_node("triage", lambda s: {"intent": classify(s["query"])})
g.add_node("track", lambda s: {})
g.add_node("other", lambda s: {})
g.add_edge(START, "triage")
g.add_conditional_edges("triage", lambda s: "track" if s["intent"] == "tracking" else "other",
                        ["track", "other"])
g.add_edge("track", END)
g.add_edge("other", END)
for event in g.compile().stream({"query": "track order"}, stream_mode="updates"):
    print(event)
