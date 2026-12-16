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

def test_calculator_division_by_zero_rejected():
    r = client.post("/agent",json={"text": "calc 1/0"})
    assert r.status_code == 422
    assert "工具执行失败" in r.json()["detail"]

def test_empty_text_rejected():
    r = client.post("/agent",json={"text":""})
    assert r.status_code == 422

def test_whitespace_text_rejected():
    r = client.post("/agent", json={"text": "   "})
    assert r.status_code == 422

def test_calculator_rejects_bool():
    r = client.post("/agent", json={"text": "calc True+1"})
    assert r.status_code == 422
    assert "工具执行失败" in r.json()["detail"]

def test_calculator_rejects_non_finite():
    r = client.post("/agent", json={"text": "calc 1e999"})
    assert r.status_code == 422
    assert "工具执行失败" in r.json()["detail"]

def test_calculator_rejects_overflow_result():
    r = client.post("/agent", json={"text": "calc 1e308*10"})
    assert r.status_code == 422
    assert "工具执行失败" in r.json()["detail"]

def test_unknown_tool_rejected(monkeypatch):
    monkeypatch.setattr("app.mock_llm", lambda text: {"tool": "nope", "args": {}})
    r = client.post("/agent", json={"text": "calc 1+1"})
    assert r.status_code == 422
    assert "未知工具" in r.json()["detail"]

def test_malformed_model_output_rejected(monkeypatch):
    monkeypatch.setattr("app.mock_llm", lambda text: {"args": {}})
    r = client.post("/agent", json={"text": "calc 1+1"})
    assert r.status_code == 422
    assert "模型输出" in r.json()["detail"]

def test_missing_tool_args_rejected(monkeypatch):
    monkeypatch.setattr("app.mock_llm", lambda text: {"tool": "calculator", "args": {}})
    r = client.post("/agent", json={"text": "calc 1+1"})
    assert r.status_code == 422
    assert "工具执行失败" in r.json()["detail"]

def test_wrong_arg_type_rejected(monkeypatch):
    monkeypatch.setattr("app.mock_llm", lambda text: {"tool": "calculator", "args": {"expr": 123}})
    r = client.post("/agent", json={"text": "calc 1+1"})
    assert r.status_code == 422
    assert "工具执行失败" in r.json()["detail"]
