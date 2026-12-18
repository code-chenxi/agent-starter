# 40-cors：白名单放行 + 预检（模拟浏览器行为）
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Process-Time"],
)


@app.get("/ping")
async def ping():
    return {"pong": True}


if __name__ == "__main__":
    client = TestClient(app)
    # 白名单来源的预检：应放行
    r = client.options("/ping", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173", r.headers
    # 陌生来源的预检：不应放行
    r = client.options("/ping", headers={
        "Origin": "http://evil.example.com",
        "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in r.headers
    # 真请求：响应带放行头（回显具体域名，因开了凭据）
    r = client.get("/ping", headers={"Origin": "http://localhost:5173"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"
    print("40 OK：白名单预检放行、陌生来源拒绝、真请求带放行头")
