from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    query: str
    reply: str

def acknowledge(s: State):
    return {"reply": f"Received: {s['query']}"}

g = StateGraph(State)
g.add_node("acknowledge", acknowledge)
g.add_edge(START, "acknowledge")
g.add_edge("acknowledge", END)
print(g.compile().invoke({"query": "Where is my order?"}))
