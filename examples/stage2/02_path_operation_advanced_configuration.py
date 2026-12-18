"""阶段2 02：路径操作高级配置。"""
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.post("/chat", operation_id="chat", tags=["agent"],
          summary="对话", description="**流式**版见 /chat/stream")
def chat():
    return {"ok": True}

@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"ok": True}

@app.get("/v1/chat", deprecated=True, tags=["agent"])
def old_chat():
    return {"legacy": True}

if __name__ == "__main__":
    c = TestClient(app)
    assert c.get("/healthz").status_code == 200          # 藏文档但可访问
    spec = c.get("/openapi.json").json()
    assert "/healthz" not in spec["paths"]
    assert spec["paths"]["/chat"]["post"]["operationId"] == "chat"
    assert spec["paths"]["/v1/chat"]["get"]["deprecated"] is True
    print("02-path-operation-advanced-configuration OK")
