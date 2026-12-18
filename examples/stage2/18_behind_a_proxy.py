"""阶段2 18：反向代理之后（本地用 root_path 模拟）。"""
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

app = FastAPI(root_path="/api")

@app.get("/chat", name="chat")
def chat(request: Request):
    return {"self_url": str(request.url_for("chat")),
            "root_path": request.scope.get("root_path", "")}

if __name__ == "__main__":
    # 本地模拟：代理把 /api 前缀剥掉再转发，应用靠 root_path 生成对外地址
    c = TestClient(app, root_path="/api")
    r = c.get("/chat")
    assert r.json()["root_path"] == "/api"
    assert r.json()["self_url"].endswith("/api/chat")
    print("18-behind-a-proxy OK")
