"""阶段2 21-lifespan ⭐：启动建资源、关闭释放，状态挂 app.state。

运行：.venv-learning/bin/python examples/stage2/21_lifespan.py
注意：只有用 with TestClient(app) 才触发 lifespan；裸 TestClient(app) 不触发。
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

events: list[str] = []


class FakeLLMClient:
    """模拟需要连接池的模型客户端：真实项目里换 httpx.AsyncClient。"""

    def __init__(self):
        self.closed = False

    async def aclose(self):
        self.closed = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    events.append("startup: 建客户端/预热模型")
    app.state.llm = FakeLLMClient()
    yield  # yield 之前=启动，之后=关闭；中间是应用运行期
    await app.state.llm.aclose()
    events.append("shutdown: 关客户端")


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health(request: Request):
    return {"llm_ready": not request.app.state.llm.closed}


if __name__ == "__main__":
    with TestClient(app) as client:  # 进入 with 才跑 startup
        print(client.get("/health").json())
        print("运行中事件:", events)
    print("退出后事件:", events)
