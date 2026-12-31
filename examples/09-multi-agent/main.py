from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from support_agent.tools import order_lookup, shipping

class State(TypedDict):
    order_id: str
    customer_id: str
    order: dict
    shipping: dict

investigation = StateGraph(State)
investigation.add_node("lookup", lambda s: {"order": order_lookup(s["order_id"], s["customer_id"])})
investigation.add_node("shipping", lambda s: {"shipping": shipping(s["order"])})
investigation.add_edge(START, "lookup")
investigation.add_edge("lookup", "shipping")
investigation.add_edge("shipping", END)

parent = StateGraph(State)
parent.add_node("investigate", investigation.compile())
parent.add_edge(START, "investigate")
parent.add_edge("investigate", END)
print(parent.compile().invoke({"order_id":"A100","customer_id":"demo-alice"}))
