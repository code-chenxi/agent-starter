"""阶段2 24-testing-lifespan：验证 startup/shutdown 是否按预期执行。

运行：.venv-learning/bin/python examples/stage2/24_testing_lifespan.py
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.testclient import TestClient

state = {"started": 0, "stopped": 0, "cache": None}


@asynccontextmanager
async def lifespan(app: FastAPI):
    state["started"] += 1
    state["cache"] = {"tools": ["calc", "search"]}  # 模拟启动时加载的缓存
    yield
    state["stopped"] += 1
    state["cache"] = None


app = FastAPI(lifespan=lifespan)


@app.get("/tools")
def tools():
    return state["cache"] or {"tools": []}


if __name__ == "__main__":
    bare = TestClient(app)  # 不进 with：lifespan 不跑，cache 还是空
    print("裸 TestClient:", bare.get("/tools").json(), "started =", state["started"])
    with TestClient(app) as client:  # 进 with 才触发 startup
        print("with 内:", client.get("/tools").json())
    print("退出后 started/stopped:", state["started"], state["stopped"], "cache =", state["cache"])
    assert state["started"] == state["stopped"] == 1
    print("lifespan 测试通过")
