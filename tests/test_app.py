from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["mode"] == "mock"

def test_calculator():
    r = client.post("/agent",json={"text" : "calc 12*8+5"})
    assert r.status_code == 200
    assert r.json() == {"tool": "calculator", "args": {"expr": "12*8+5"}, "result": "101"}, r.json()

def test_make_todo():
    r = client.post("/agent",json={"text": "todo 明天下午3点开会"})
    assert r.status_code == 200
    assert r.json()["tool"] == "make_todo"
    assert "明天下午3点开会" in r.json()["result"]

# TODO(W01-T03): 修复工具失败伪装成功后，改期望为明确错误响应
def test_calculator_division_by_zero_fallback():
    r = client.post("/agent",json={"text": "calc 1/0"})
    assert "兜底" in r.json()["result"]

def test_empty_text_rejected():
    r = client.post("/agent",json={"text":""})
    assert r.status_code == 422

def test_whitespace_text_rejected():
    r = client.post("/agent", json={"text": "   "})
    assert r.status_code == 422

def test_calculator_rejects_bool():
    r = client.post("/agent", json={"text": "calc True+1"})
    assert "兜底" in r.json()["result"]

def test_calculator_rejects_non_finite():
    r = client.post("/agent", json={"text": "calc 1e999"})
    assert "兜底" in r.json()["result"]

def test_calculator_rejects_overflow_result():
    r = client.post("/agent", json={"text": "calc 1e308*10"})
    assert "兜底" in r.json()["result"]
