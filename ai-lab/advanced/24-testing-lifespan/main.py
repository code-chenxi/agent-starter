# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/24-testing-lifespan/main.py
"""阶段 2 / 24-testing-lifespan：测试带生命周期依赖的应用。

被测对象就是 21-lifespan 那组路由：/version 与 /release-notes
共用一个启动时建好的 HTTP 客户端去查 GitHub。测试时不想真联网，
就把共享客户端这个生命周期依赖整个覆盖掉，换成一个
"发请求时直接返回写死响应"的假客户端，两个路由一次测完。

两个关键点：
- 请求必须发在 `with TestClient(app) as client` 块内，
  进入块触发启动逻辑，离开块触发清理逻辑；
- 覆盖要在进入 with 之前就设置好，因为启动那一刻
  FastAPI 就要去解析生命周期依赖了。

真实项目里应用和测试分文件（test_main.py 里 from .main import ...，
旁边放空的 __init__.py）；这里按单文件要求放一起。
httpx2 已包含在 fastapi[standard] 里。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/24-testing-lifespan/main.py`
测试：在 ai-lab 目录执行 `uv run pytest advanced/24-testing-lifespan/main.py`
（需环境装有 pytest；也可以 import 后直接调用 test_ 函数。）
"""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.testclient import TestClient
from httpx2 import AsyncClient, MockTransport, Request, Response


# ---------------------------------------------------------------------------
# 被测应用（与 21-lifespan 写法一相同，单文件自带一份）。
# ---------------------------------------------------------------------------


def github_api_url() -> str:
    return "https://api.github.com"


async def github_client(
    base_url: Annotated[str, Depends(github_api_url, scope="lifespan")],
):
    # 启动时建一份、关闭时关掉的共享客户端。
    async with AsyncClient(base_url=base_url) as client:
        yield client


GitHubDep = Annotated[AsyncClient, Depends(github_client, scope="lifespan")]


async def get_latest_release(github: GitHubDep) -> dict:
    response = await github.get("/repos/fastapi/fastapi/releases/latest")
    response.raise_for_status()
    return response.json()


ReleaseDep = Annotated[dict, Depends(get_latest_release)]

app = FastAPI()


@app.get("/version")
async def read_version(release: ReleaseDep):
    return {"version": release["tag_name"]}


@app.get("/release-notes", response_class=PlainTextResponse)
async def read_release_notes(release: ReleaseDep):
    return release["body"] or ""


# ---------------------------------------------------------------------------
# 测试：用 MockTransport 把"发往 GitHub 的请求"在本地截住，
# 每次都返回同一份写死的发行信息，于是断言可以写死期望值、离线可跑。
# ---------------------------------------------------------------------------


def github_response(request: Request):
    # 顺手断言请求确实打到了预期的路径，路径写错测试立刻红。
    assert request.url.path == "/repos/fastapi/fastapi/releases/latest"
    return Response(200, json={"tag_name": "1.2.3", "body": "Added CSV export."})


async def override_github_client():
    # 覆盖版依赖：形状和原依赖一样（yield 一个 AsyncClient），
    # 只是给客户端装了 MockTransport，请求不出本机。
    async with AsyncClient(
        base_url="https://api.github.com", transport=MockTransport(github_response)
    ) as client:
        yield client


def test_release():
    # 覆盖的键是原依赖函数本身；必须在进入 with（即启动）之前设置。
    app.dependency_overrides[github_client] = override_github_client
    try:
        with TestClient(app) as client:
            response = client.get("/version")
            assert response.status_code == 200
            assert response.json() == {"version": "1.2.3"}

            notes = client.get("/release-notes")
            assert notes.status_code == 200
            assert notes.text == "Added CSV export."
        # 离开 with 时共享客户端被关闭，清理逻辑在这里被真实执行。
    finally:
        # 无论断言成败都摘掉覆盖，免得污染后面的测试。
        del app.dependency_overrides[github_client]


# ---------------------------------------------------------------------------
# 补充：用 FastAPI(lifespan=...) 写的 app，测试模式完全一样，
# 都是 with TestClient(app) 包住请求，启动/清理在进出块时发生。
# ---------------------------------------------------------------------------

ml_models: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    ml_models["answer_to_everything"] = lambda x: x * 42
    yield
    ml_models.clear()


app_with_lifespan_cm = FastAPI(lifespan=lifespan)


@app_with_lifespan_cm.get("/predict")
async def predict(x: float):
    return {"result": ml_models["answer_to_everything"](x)}


def test_lifespan_context_manager():
    # 没进入 with 之前模型还没加载；进入后 /predict 才能工作。
    assert ml_models == {}
    with TestClient(app_with_lifespan_cm) as client:
        response = client.get("/predict", params={"x": 2})
        assert response.status_code == 200
        assert response.json() == {"result": 84}
    # 离开 with 后清理已执行，字典被清空。
    assert ml_models == {}
