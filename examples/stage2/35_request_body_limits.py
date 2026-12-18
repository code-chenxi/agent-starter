"""阶段2 35-request-body-limits：max_body_size 给请求体封顶，超了 413。

新版 FastAPI 可在应用级/路由级设上限；含 multipart 开销一起算。
运行：.venv-learning/bin/python examples/stage2/35_request_body_limits.py
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel


class In(BaseModel):
    text: str


app = FastAPI(max_body_size=64)  # 全局上限 64 字节（演示用，生产按业务定）


@app.post("/agent")
def agent(body: In):
    return {"len": len(body.text)}


@app.post("/upload-note", max_body_size=4096)  # 单路由放宽，覆盖全局
def upload_note(body: In):
    return {"len": len(body.text)}


if __name__ == "__main__":
    c = TestClient(app, raise_server_exceptions=False)
    print("小请求:", c.post("/agent", json={"text": "hi"}).status_code)
    big = {"text": "x" * 500}
    r = c.post("/agent", json=big)
    print("超限请求:", r.status_code, r.text)
    print("放宽路由同请求:", c.post("/upload-note", json=big).status_code)
