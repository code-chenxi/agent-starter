# 47-frontend：临时 dist 目录 + app.frontend()（SPA fallback）
import tempfile
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

dist = Path(tempfile.mkdtemp())
(dist / "assets").mkdir()
(dist / "index.html").write_text("<h1>Agent 聊天</h1>", encoding="utf-8")
(dist / "assets" / "app.js").write_text("console.log('hi')", encoding="utf-8")

app = FastAPI()


@app.get("/api/health")
async def health():
    return {"status": "ok"}


app.frontend("/", directory=str(dist), fallback="index.html")

if __name__ == "__main__":
    client = TestClient(app)
    assert "Agent 聊天" in client.get("/").text
    assert "console.log" in client.get("/assets/app.js").text
    assert client.get("/api/health").json() == {"status": "ok"}  # API 优先
    # SPA 前端路由：带 HTML Accept 时回退 index.html
    r = client.get("/dashboard/settings", headers={"Accept": "text/html"})
    assert r.status_code == 200 and "Agent 聊天" in r.text
    # 缺失的静态资源仍 404，不回退
    assert client.get("/assets/missing.js").status_code == 404
    print("47 OK：首页/资源/API 优先/SPA 回退/资源 404 全部正确")
