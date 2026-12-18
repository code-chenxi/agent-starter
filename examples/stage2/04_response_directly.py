"""阶段2 04：直接返回响应。"""
from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

class UserOut(BaseModel):
    id: int
    name: str

@app.get("/users/me", response_model=UserOut)
def me():
    # 接管后手动挑字段，password 不出门
    return JSONResponse({"id": 1, "name": "chenxi"})

@app.get("/export")
def export():
    return PlainTextResponse("对话记录...", media_type="text/plain; charset=utf-8")

@app.get("/go-docs")
def go_docs():
    return RedirectResponse("/docs")

@app.get("/proxy")
def proxy():
    raw = b'{"from": "upstream"}'
    return Response(content=raw, media_type="application/json")

if __name__ == "__main__":
    c = TestClient(app, follow_redirects=False)
    assert c.get("/users/me").json() == {"id": 1, "name": "chenxi"}
    assert "对话记录" in c.get("/export").text
    r = c.get("/go-docs"); assert r.status_code == 307 and r.headers["location"] == "/docs"
    assert c.get("/proxy").json() == {"from": "upstream"}
    print("04-response-directly OK")
