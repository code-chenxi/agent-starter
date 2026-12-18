"""阶段2 28-openapi-callbacks：声明"服务端会回调你"的契约（只进文档）。

回调不会真的被 FastAPI 发出；它只是写进 OpenAPI，告诉对方要实现这个接口。
运行：.venv-learning/bin/python examples/stage2/28_openapi_callbacks.py
"""
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

callbacks = APIRouter()


class DoneEvent(BaseModel):
    task_id: str
    result: str


@callbacks.post("{$request.body.callback_url}/done")
def task_done(event: DoneEvent):
    """对方要实现的接收端点样子（URL 由请求体里的 callback_url 拼）。"""
    pass


app = FastAPI()


class TaskIn(BaseModel):
    text: str
    callback_url: str


@app.post("/tasks", callbacks=callbacks.routes)
def create_task(task: TaskIn):
    return {"task_id": "t-1", "status": "accepted"}


if __name__ == "__main__":
    client = TestClient(app)
    print(client.post("/tasks", json={"text": "算 1+1", "callback_url": "http://x.test"}).json())
    spec = client.get("/openapi.json").json()
    cb = spec["paths"]["/tasks"]["post"].get("callbacks", {})
    print("OpenAPI 里声明的回调:", list(cb.keys()))
    print("注意：没有真发回调请求，发送逻辑要自己写 httpx.post")
