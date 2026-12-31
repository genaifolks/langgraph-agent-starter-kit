from langchain_core.tools import tool
from support_agent.tools import order_lookup

@tool
def lookup(order_id: str, customer_id: str) -> dict:
    """Read a synthetic order owned by the authorized customer."""
    return order_lookup(order_id, customer_id)

print(lookup.invoke({"order_id": "A100", "customer_id": "demo-alice"}))
try:
    lookup.invoke({"order_id": "B200", "customer_id": "demo-alice"})
except ValueError as e:
    print("Denied:", e)
