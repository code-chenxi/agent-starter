# 48-static-files：临时目录挂载 + url_for
import tempfile
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.testclient import TestClient

static_dir = Path(tempfile.mkdtemp())
(static_dir / "hello.txt").write_text("你好，静态文件", encoding="utf-8")
(static_dir / "sub").mkdir()
(static_dir / "sub" / "note.txt").write_text("子目录文件", encoding="utf-8")
(static_dir / "index.html").write_text("<h1>静态站首页</h1>", encoding="utf-8")

app = FastAPI()


@app.get("/hello-url")
async def hello_url(request: Request):
    return {"url": str(request.url_for("static", path="hello.txt"))}


app.mount("/static", StaticFiles(directory=str(static_dir), html=True), name="static")

if __name__ == "__main__":
    client = TestClient(app)
    assert client.get("/static/hello.txt").text == "你好，静态文件"
    assert client.get("/static/sub/note.txt").text == "子目录文件"
    assert client.get("/static/missing.txt").status_code == 404
    assert "静态站首页" in client.get("/static/").text
    url = client.get("/hello-url").json()["url"]
    assert client.get(url).status_code == 200
    print("48 OK：文件/子目录/404/html 首页/url_for 全部正确")
