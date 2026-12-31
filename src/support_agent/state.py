from typing import TypedDict, Literal, Annotated
from operator import add

Intent = Literal["tracking", "refund", "policy", "unknown"]

class SupportState(TypedDict, total=False):
    query: str
    customer_id: str
    order_id: str
    request_id: str
    intent: Intent
    facts: dict
    calls: list[str]
    chosen: str
    proposed: dict
    approval: str
    status: str
    response: str
    error: str
    audit: Annotated[list[str], add]
