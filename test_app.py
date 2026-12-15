from fastapi.testclient import TestClient

from app import app

client = TestClient(app)

r = client.get("/health")
assert r.status_code == 200 and r.json()["mode"] == "mock"

r = client.post("/agent", json={"text": "calc 12*8+5"})
assert r.json() == {"tool": "calculator", "args": {"expr": "12*8+5"}, "result": "101"}, r.json()

r = client.post("/agent", json={"text": "todo 明天下午3点开会"})
assert r.json()["tool"] == "make_todo" and "明天下午3点开会" in r.json()["result"]

r = client.post("/agent", json={"text": "calc 1/0"})
assert "兜底" in r.json()["result"]

r = client.post("/agent", json={"text": ""})
assert r.status_code == 422

print("5 tests passed")
