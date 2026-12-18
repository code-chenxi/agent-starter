"""阶段2 26-async-tests ⭐：httpx.AsyncClient + ASGITransport 测异步接口。

不需要 pytest-asyncio：用 anyio.run / asyncio.run 包一层即可；
装了 pytest-asyncio 后可写 async def test_... + @pytest.mark.anyio。
运行：.venv-learning/bin/python examples/stage2/26_async_tests.py
"""
import asyncio

import httpx
from fastapi import FastAPI

app = FastAPI()


@app.get("/slow")
async def slow():
    await asyncio.sleep(0.01)  # 模拟等模型返回
    return {"reply": "done"}


async def fetch_all():
    transport = httpx.ASGITransport(app=app)  # 不开端口，直接打 ASGI 应用
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        results = await asyncio.gather(*(client.get("/slow") for _ in range(3)))
        return [r.json() for r in results]


if __name__ == "__main__":
    out = asyncio.run(fetch_all())
    print("并发 3 次结果:", out)
    assert out == [{"reply": "done"}] * 3
    print("异步测试通过：注意 lifespan 默认不随 AsyncClient 自动触发")
