"""Only synthetic data. Identity is supplied by trusted application code."""
from pydantic import BaseModel, Field
import sqlite3

ORDERS = {
    "A100": {"owner": "demo-alice", "status": "delayed", "days": 12},
    "B200": {"owner": "demo-bob", "status": "delivered", "days": 2},
}
POLICY = "P1: delayed orders after 10 days are eligible for simulated refund."

class Lookup(BaseModel):
    order_id: str = Field(pattern=r"^[A-Z][0-9]{3}$")
    customer_id: str

def order_lookup(order_id: str, customer_id: str) -> dict:
    args = Lookup(order_id=order_id, customer_id=customer_id)
    order = ORDERS.get(args.order_id)
    if not order or order["owner"] != args.customer_id:
        raise ValueError("Order unavailable")
    return dict(order)

def shipping(order: dict) -> dict:
    return {"status": order["status"], "days": order["days"]}

def policy_search() -> dict:
    return {"id": "P1", "text": POLICY}

def eligible(order: dict) -> bool:
    return order["status"] == "delayed" and order["days"] >= 10

def escalation(reason: str) -> str:
    return f"Escalation proposed: {reason}"

class RefundLedger:
    """SQLite uniqueness makes repeated simulated actions safe."""
    def __init__(self, path: str):
        self.path = path
        with sqlite3.connect(path) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS refunds ("
                         "order_id TEXT PRIMARY KEY, request_id TEXT NOT NULL)")
    def execute(self, order_id: str, request_id: str) -> str:
        with sqlite3.connect(self.path) as conn:
            cur = conn.execute("INSERT OR IGNORE INTO refunds VALUES (?, ?)",
                               (order_id, request_id))
            return "simulated" if cur.rowcount else "already_simulated"
