"""Local single-process demo. No real authentication or production deployment."""
from tempfile import TemporaryDirectory
from threading import Lock
from uuid import uuid4
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel
from langgraph.types import Command
from .graph import build_graph, request, config, run
from .tools import RefundLedger

app = FastAPI()
tmp = TemporaryDirectory()
graph = build_graph(RefundLedger(tmp.name + "/ledger.sqlite"))
lock = Lock()

class Query(BaseModel):
    query: str
    order_id: str

class Approval(BaseModel):
    decision: str
    request_id: str

@app.post("/support")
def support(q: Query, x_demo_role: str = Header(default="")):
    if x_demo_role != "customer":
        raise HTTPException(403)
    key = uuid4().hex
    with lock:
        result = run(graph, request(q.query, key, q.order_id), config(key))
    return {"thread": key, "status": result["status"], "response": result.get("response"),
            "proposal": result.get("proposed")}

@app.post("/approval/{thread}")
def approve(thread: str, a: Approval, x_demo_role: str = Header(default="")):
    if x_demo_role != "reviewer":
        raise HTTPException(403)
    with lock:
        state = graph.get_state(config(thread))
        if "approval" not in state.next or state.values.get("request_id") != a.request_id:
            raise HTTPException(409, "No matching pending approval")
        r = run(graph, Command(resume=a.model_dump()), config(thread))
    return {"status": r["status"], "response": r.get("response")}
