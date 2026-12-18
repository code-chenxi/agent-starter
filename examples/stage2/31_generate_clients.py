"""阶段2 31-generate-clients：从 OpenAPI 生成客户端（本地模拟生成物）。

官方推荐 openapi-python-client 等工具读 /openapi.json 生成 SDK；
本机未装生成器，这里导出 schema 并手写一个等价的迷你客户端演示产物形态，
没有真运行生成器。
运行：.venv-learning/bin/python examples/stage2/31_generate_clients.py
"""
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI(title="Mock Agent")


class AgentIn(BaseModel):
    text: str


class AgentOut(BaseModel):
    reply: str


@app.post("/agent", response_model=AgentOut, operation_id="run_agent")
def run_agent(body: AgentIn):
    return {"reply": f"echo:{body.text}"}


class GeneratedClient:
    """模拟生成器产出的客户端：方法名来自 operation_id，类型来自 schema。"""

    def __init__(self, http: TestClient):
        self._http = http

    def run_agent(self, body: AgentIn) -> AgentOut:
        r = self._http.post("/agent", json=body.model_dump())
        r.raise_for_status()
        return AgentOut.model_validate(r.json())


if __name__ == "__main__":
    spec = app.openapi()
    print("schema 标题/路径:", spec["info"]["title"], list(spec["paths"]))
    print("operation_id:", spec["paths"]["/agent"]["post"]["operationId"])
    client = GeneratedClient(TestClient(app))
    print("客户端调用结果:", client.run_agent(AgentIn(text="你好")))
    print("真生成：pip install openapi-python-client 后 openapi-python-client generate --url .../openapi.json")
    print("schema 字节数:", len(json.dumps(spec)))
