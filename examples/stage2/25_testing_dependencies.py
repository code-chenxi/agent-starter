"""阶段2 25-testing-dependencies ⭐：dependency_overrides 把真依赖换成假的。

运行：.venv-learning/bin/python examples/stage2/25_testing_dependencies.py
"""
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient


def get_llm():
    """生产依赖：真实项目里返回连真模型的客户端。"""
    return {"mode": "real", "reply": "真模型回复（测试时绝不能走到这里）"}


app = FastAPI()


@app.post("/agent")
def agent(llm: Annotated[dict, Depends(get_llm)]):
    return {"mode": llm["mode"], "reply": llm["reply"]}


def fake_llm():
    return {"mode": "mock", "reply": "固定回复，可断言"}


if __name__ == "__main__":
    client = TestClient(app)
    print("覆盖前（会走真依赖）:", client.post("/agent").json()["mode"])
    app.dependency_overrides[get_llm] = fake_llm  # key 是原函数对象，不是名字
    try:
        r = client.post("/agent").json()
        print("覆盖后:", r)
        assert r == {"mode": "mock", "reply": "固定回复，可断言"}
    finally:
        app.dependency_overrides.clear()  # 用完必须清，否则污染后面的测试
    print("清理后:", client.post("/agent").json()["mode"])
