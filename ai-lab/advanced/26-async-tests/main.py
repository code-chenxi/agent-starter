# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/26-async-tests/main.py
"""阶段 2 / 26-async-tests：写异步测试。

TestClient 是同步的：它在内部做了处理，让普通 def 测试能调用
异步的 FastAPI 应用。但测试函数本身若是 async def（比如还要
await 异步数据库查询），TestClient 就用不了了，要改用 httpx 的
AsyncClient + ASGITransport 直接在进程内异步发请求。

本文件把应用和测试放一起。ai-lab 没装 pytest，所以下面给 pytest
做了一个最小替身：装了 pytest 的环境用真货，没装也能 import 后
用 anyio.run(...) 手动跑这些 async 测试函数。
真实项目结构是 app/main.py + app/test_main.py，测试里 from .main import app。

启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/26-async-tests/main.py`
测试：在 ai-lab 目录执行 `uv run pytest advanced/26-async-tests/main.py`
（需环境装有 pytest，anyio 的 pytest 插件随 anyio 一起提供。）
"""

import asyncio
from contextlib import asynccontextmanager

import anyio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

try:
    import pytest
except ImportError:  # 没装 pytest 时的最小替身，只保证装饰器能用
    class _Mark:
        # 真 pytest 里 @pytest.mark.anyio 是给 anyio 插件看的标记，
        # 表示"这个 async 测试函数请用事件循环来跑"；替身里原样返回函数。
        @staticmethod
        def anyio(func):
            return func

    class _PytestStub:
        mark = _Mark()

        @staticmethod
        def fixture(func):
            return func

    pytest = _PytestStub()  # type: ignore[assignment]


# anyio 插件靠这个 fixture 知道用哪个后端跑异步测试；
# 真实项目通常把他写在 conftest.py 里，这里放本文件方便单文件运行。
@pytest.fixture
def anyio_backend():
    return "asyncio"


# ---------------------------------------------------------------------------
# 被测应用：根路由返回 Tomato，外加一个依赖启动加载的 /predict，
# 用来演示下面 LifespanManager 的用法。
# ---------------------------------------------------------------------------

ml_models: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    ml_models["answer_to_everything"] = lambda x: x * 42
    yield
    ml_models.clear()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def root():
    return {"message": "Tomato"}


@app.get("/predict")
async def predict(x: float):
    return {"result": ml_models["answer_to_everything"](x)}


# ---------------------------------------------------------------------------
# 异步测试本体。注意和同步版的三个区别：
# 1. 测试函数是 async def，并打上 @pytest.mark.anyio；
# 2. 客户端是 AsyncClient，transport 用 ASGITransport(app=app)
#    把请求直接喂给应用，不走网络；
# 3. 发请求要 await（同步版 client.get(...) 在这里变成 await ac.get(...)）。
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_root():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        response = await ac.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Tomato"}


# 测试函数既然是 async 的，里面自然也能 await 其他异步函数，
# 比如异步查数据库验证写入结果——这正是异步测试的主要用途。
async def fetch_expected_message() -> str:
    await asyncio.sleep(0)  # 假装这里是一次异步数据库查询
    return "Tomato"


@pytest.mark.anyio
async def test_root_with_async_helper():
    expected = await fetch_expected_message()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        response = await ac.get("/")
    assert response.json() == {"message": expected}


# ---------------------------------------------------------------------------
# 需要启动/关闭逻辑时：ASGITransport 本身不会发 lifespan 事件，
# 文档建议在 AsyncClient 外层套 asgi-lifespan 的 LifespanManager，
# 并把 manager.app 传给 ASGITransport。ai-lab 没装 asgi-lifespan，
# 这里手写一个最小版：手动按 ASGI lifespan 协议发 startup/shutdown。
# ---------------------------------------------------------------------------


class LifespanManager:
    """最小版 lifespan 管理器：进 with 时启动应用，出 with 时关闭。"""

    def __init__(self, app):
        self.app = app
        self._receive_queue: asyncio.Queue = asyncio.Queue()
        self._send_queue: asyncio.Queue = asyncio.Queue()
        self._task: asyncio.Task | None = None

    async def __aenter__(self):
        # 在后台任务里跑应用的 lifespan 通道，自己通过队列和它对话。
        self._task = asyncio.create_task(
            self.app(
                {"type": "lifespan", "asgi": {"version": "3.0"}},
                self._receive_queue.get,
                self._send_queue.put,
            )
        )
        await self._receive_queue.put({"type": "lifespan.startup"})
        message = await self._send_queue.get()
        assert message["type"] == "lifespan.startup.complete", message
        return self

    async def __aexit__(self, *exc_info):
        await self._receive_queue.put({"type": "lifespan.shutdown"})
        message = await self._send_queue.get()
        assert message["type"] == "lifespan.shutdown.complete", message
        if self._task is not None:
            await self._task


@pytest.mark.anyio
async def test_predict_with_lifespan():
    # 外层先启动 lifespan（模型加载好），内层再发请求。
    async with LifespanManager(app) as manager:
        async with AsyncClient(
            transport=ASGITransport(app=manager.app), base_url="http://test"
        ) as ac:
            response = await ac.get("/predict", params={"x": 2})
    assert response.status_code == 200
    assert response.json() == {"result": 84}
    # 退出后关闭逻辑已执行，模型被清掉。
    assert ml_models == {}


# 没装 pytest 时可以直接跑本文件手动验证三个测试：
#   uv run python advanced/26-async-tests/main.py
# 注意跨请求共享、绑定事件循环的资源要在异步生命周期依赖里创建，
# 否则容易撞上 "Task attached to a different loop" 之类的报错。
if __name__ == "__main__":
    anyio.run(test_root)
    anyio.run(test_root_with_async_helper)
    anyio.run(test_predict_with_lifespan)
    print("async tests passed")
