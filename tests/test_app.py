from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["mode"] == "mock"

def test_calculator():
    r= client.post("/agent",json={"text" : "calc 12*8+5"})
    assert r.status_code == 200
    assert r.json() == {"tool": "calculator", "args": {"expr": "12*8+5"}, "result": "101"}, r.json()
