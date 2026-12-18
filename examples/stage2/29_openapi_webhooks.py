"""阶段2 29-openapi-webhooks：声明"我会主动推给你的事件"（只进文档）。

和 callbacks 的区别：webhooks 不绑某个接口，是独立的事件目录。
运行：.venv-learning/bin/python examples/stage2/29_openapi_webhooks.py
"""
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

webhooks = APIRouter()


class AgentFinished(BaseModel):
    task_id: str
    reply: str


@webhooks.post("agent-finished")
def agent_finished(body: AgentFinished):
    """订阅方要实现的接收端点样子；本服务并不会真的调用它。"""
    pass


app = FastAPI(webhooks=webhooks)


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    client = TestClient(app)
    print(client.get("/health").json())
    spec = client.get("/openapi.json").json()
    print("OpenAPI webhooks 目录:", list(spec.get("webhooks", {}).keys()))
    print("注意：真推送要自己实现签名、重试、幂等，框架只管文档")
