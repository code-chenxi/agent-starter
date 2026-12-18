"""阶段2 00-advanced：进阶总览——四条线在一个小应用里各露一面。"""
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.testclient import TestClient

app = FastAPI(title="advanced-overview")

def guard():
    return "ok"

@app.get("/ping", tags=["meta"], dependencies=[Depends(guard)])
def ping():
    return {"pong": True}                      # 默认行为：框架序列化

@app.get("/direct", tags=["response"])
def direct():
    return JSONResponse({"via": "direct"}, status_code=202)  # 接管响应

async def tokens():
    for t in ["你", "好"]:
        yield t

@app.get("/stream", tags=["stream"])
def stream():
    return StreamingResponse(tokens(), media_type="text/plain")  # 流式

if __name__ == "__main__":
    c = TestClient(app)
    assert c.get("/ping").json() == {"pong": True}
    r = c.get("/direct"); assert r.status_code == 202
    assert c.get("/stream").text == "你好"
    paths = c.get("/openapi.json").json()["paths"]
    assert {"/ping", "/direct", "/stream"} <= set(paths)
    print("00-advanced OK")
