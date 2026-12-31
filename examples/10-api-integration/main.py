# Run with: python examples/10-api-integration/main.py
from fastapi.testclient import TestClient
from support_agent.api import app

client = TestClient(app)
r = client.post("/support", json={"query":"refund","order_id":"A100"},
                headers={"x-demo-role":"customer"})
assert r.status_code == 200
data = r.json()
payload = {"decision":"approve","request_id":data["proposal"]["request_id"]}
url = "/approval/" + data["thread"]
assert client.post(url, json=payload).status_code == 403
print(client.post(url, json=payload, headers={"x-demo-role":"reviewer"}).json())
