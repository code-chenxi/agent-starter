# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/21-lifespan/main.py
"""阶段 2 / 21-lifespan：应用生命周期与共享资源。

核心想法：有些资源（连接池、HTTP 客户端、模型）应该在应用启动时
只建一份、所有请求共用、关闭时统一释放，而不是每个请求现建现关。

文档给了两种写法，这里都实现、互不干扰：
- 主 app：生命周期依赖 Depends(..., scope="lifespan")，
  /version 与 /release-notes 共用一个启动时建好的 HTTP 客户端；
- app_with_lifespan_cm：底层写法 FastAPI(lifespan=...) 传一个
  @asynccontextmanager 函数，/predict 用启动时加载的假模型。
旧的 @app.on_event("startup"/"shutdown") 已弃用，不要再用；
迁移方法就是把启动逻辑放 yield 前、清理逻辑放 yield 后。

httpx2 已包含在 fastapi[standard] 里，不用再单独安装。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/21-lifespan/main.py`
"""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import PlainTextResponse
from httpx2 import AsyncClient


# ---------------------------------------------------------------------------
# 写法一（推荐）：生命周期依赖。
# scope="lifespan" 表示这个依赖在启动时执行一次、结果全程共享；
# 依赖函数用 yield 交出资源，yield 之后的代码在关闭时当清理执行。
# 不需要清理时也可以直接 return。依赖可以是 def 也可以是 async def。
# ---------------------------------------------------------------------------


def github_api_url() -> str:
    # 一个最普通的函数，也能当生命周期依赖的子依赖：
    # 先拿到地址，再把它传给下面建客户端的依赖。
    return "https://api.github.com"


# 文档里那个"建表"片段的补全版：假装启动时建一次表。
# 它没有返回值、纯粹为了副作用，靠下面 app 的 dependencies= 在启动时跑。
tables_created: list[str] = []


def create_db_and_tables() -> None:
    tables_created.append("hero")


async def github_client(
    base_url: Annotated[str, Depends(github_api_url, scope="lifespan")],
):
    # async with 打开客户端；yield 把它交给请求使用；
    # 应用关闭时退出 with 块，连接池随之关闭。
    # 多 worker 部署时每个进程各有一份，这是预期行为。
    async with AsyncClient(base_url=base_url) as client:
        yield client


# 把"共享客户端"这个依赖起个类型别名，路由里写起来短一点。
GitHubDep = Annotated[AsyncClient, Depends(github_client, scope="lifespan")]


async def get_latest_release(github: GitHubDep) -> dict:
    # 这是普通（每请求）依赖：客户端是共享的，但数据每次现查，
    # 所以上游发了新版本不用重启应用就能看到。
    response = await github.get("/repos/fastapi/fastapi/releases/latest")
    response.raise_for_status()
    return response.json()


ReleaseDep = Annotated[dict, Depends(get_latest_release)]

# dependencies=[...scope="lifespan"] 让一个没人要返回值的任务
# 也在启动时跑一遍（建表就是典型场景）；它若用 yield，
# yield 后的清理同样会在关闭时执行。
# 注意：include_router 进来的路由属于主应用，其生命周期依赖
# 会随主应用启动初始化；mount 的子应用则有自己独立的生命周期。
app = FastAPI(
    dependencies=[Depends(create_db_and_tables, scope="lifespan")],
)


@app.get("/version")
async def read_version(release: ReleaseDep):
    # 只取版本号字段返回。
    return {"version": release["tag_name"]}


@app.get("/release-notes", response_class=PlainTextResponse)
async def read_release_notes(release: ReleaseDep):
    # 发行说明是 Markdown 文本，原样以纯文本返回；为空时给空串。
    return release["body"] or ""


# ---------------------------------------------------------------------------
# 写法二：FastAPI(lifespan=...) 传生命周期上下文管理器。
# 这是 Starlette 的底层接口：已有现成的 lifespan 函数
# （或某个库提供了）时直接传进来即可；新代码优先用写法一，
# 因为资源能顺着 Depends 注入到路由里，不用靠全局字典传递。
# ---------------------------------------------------------------------------


def fake_answer_to_everything_ml_model(x: float):
    # 假装这是一个加载很贵、要常驻内存的模型。
    return x * 42


ml_models: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # yield 之前 = 启动阶段：把模型加载好放进字典。
    ml_models["answer_to_everything"] = fake_answer_to_everything_ml_model
    yield
    # yield 之后 = 关闭阶段：释放模型占的资源。
    ml_models.clear()


app_with_lifespan_cm = FastAPI(lifespan=lifespan)


@app_with_lifespan_cm.get("/predict")
async def predict(x: float):
    # 请求进来时模型已经在字典里了，直接调用。
    result = ml_models["answer_to_everything"](x)
    return {"result": result}
