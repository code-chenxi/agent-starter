# 生命周期事件 lifespan ⭐

清单：[阶段2 21-lifespan](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/lifespan/（MIT 许可）

## 本节目标

- 能默写 lifespan 骨架并解释 yield 前后时机
- 能区分 lifespan 与 yield 依赖的粒度
- 能说出本项目接真模型时哪些东西进 lifespan、哪些不进

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 写法：`@asynccontextmanager` 包一个 async 函数，**`yield` 之前是启动逻辑，之后是关闭逻辑**，传给 `FastAPI(lifespan=...)`。
- 资源挂 `app.state.xxx`，接口里用 `request.app.state.xxx` 取；不要用全局变量硬扛（测试时难替换）。
- **旧的 `@app.on_event("startup")` 已弃用**，新代码一律 lifespan。
- 启动逻辑失败（连不上数据库）应用就不该起来——让异常往外抛，别吞掉假装健康。
- **TestClient 只有进 `with` 才触发 lifespan**，裸 `TestClient(app)` 不跑启动逻辑（详见 24-testing-lifespan）。

</details>

使用 `Depends(your_dependency, scope="lifespan")` 可以在启动时创建一次资源，并在请求之间共享它。这就是**生命周期依赖项**。它的值在应用的整个**生命周期**中都可用，从启动一直到关闭。

你可以用 `def` 或 `async def` 编写依赖项。如果资源不需要清理，就用 `return` 返回它。否则，用 `yield` 返回它，并将清理代码放在 `yield` 之后。FastAPI 会在关闭时执行这些清理代码。

一些使用场景包括：

* 数据库连接池。
* HTTP 客户端。
* 机器学习模型。

### 在请求之间共享 HTTP 客户端 { #share-an-http-client-across-requests }

假设你希望更新检查器能够读取最新的 FastAPI 版本，也希望用户能查看更新内容。你可以在 `/version` 以 JSON 格式提供版本信息，在 `/release-notes` 以文本格式提供发行说明。两者都需要从 GitHub 获取最新的发行版本。共享一个 HTTP 客户端可以让它们复用已建立的 GitHub 连接。

使用 `uv add httpx2` 安装 HTTP 客户端。将此示例保存为 `main.py`，然后运行 `uv run fastapi dev`。

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import PlainTextResponse
from httpx2 import AsyncClient

app = FastAPI()

def github_api_url() -> str:
    return "https://api.github.com"

async def github_client(
    base_url: Annotated[str, Depends(github_api_url, scope="lifespan")],
):
    async with AsyncClient(base_url=base_url) as client:
        yield client

GitHubDep = Annotated[AsyncClient, Depends(github_client, scope="lifespan")]

async def get_latest_release(github: GitHubDep) -> dict:
    response = await github.get("/repos/fastapi/fastapi/releases/latest")
    response.raise_for_status()
    return response.json()

ReleaseDep = Annotated[dict, Depends(get_latest_release)]

@app.get("/version")
async def read_version(release: ReleaseDep):
    return {"version": release["tag_name"]}

@app.get("/release-notes", response_class=PlainTextResponse)
async def read_release_notes(release: ReleaseDep):
    return release["body"] or ""
```

打开 [`/version`](http://127.0.0.1:8000/version) 查看最新版本，然后打开 [`/release-notes`](http://127.0.0.1:8000/release-notes) 阅读该版本的发行说明。

#### 选择启动时运行的内容 { #choose-what-runs-at-startup }

`Depends(github_client, scope="lifespan")` 告诉 FastAPI 在启动时调用一次 `github_client()`。`async with` 代码块打开客户端，`yield` 使其可供请求使用。关闭时，代码块退出并关闭客户端。如果你运行[多个工作进程](https://fastapi.tiangolo.com/zh/.deployment/server-workers/)，每个工作进程都会有自己的客户端。

生命周期依赖项本身也可以依赖其他生命周期依赖项。这里，`github_client()` 需要 GitHub API URL，因此它也用 `scope="lifespan"` 声明了 `github_api_url`。FastAPI 会先获取 URL，再将其传给 `github_client()`。

两个*路径操作*都通过 `ReleaseDep` 声明了 `get_latest_release()`。这个普通依赖项使用共享客户端，在每次请求时获取发行版本，因此无需重启应用就能看到新发布的版本。

要使用已知的发行版本测试这两个路由，请参阅[测试生命周期依赖项](https://fastapi.tiangolo.com/zh/testing-lifespan/)。

#### 为整个应用运行依赖项 { #run-a-dependency-for-the-whole-application }

有时，即使没有端点需要某个任务的返回值，你也希望在启动时运行它。例如，[SQL 教程](https://fastapi.tiangolo.com/zh/.tutorial/sql-databases/#create-database-tables-on-startup)将创建表的函数注册为应用级依赖项。

```Python
app = FastAPI(dependencies=[Depends(create_db_and_tables, scope="lifespan")])
```

FastAPI 会在处理请求之前创建表。如果该任务也需要清理，它可以像 `github_client()` 一样使用 `yield`。

访问数据库时，你可以在请求之间共享引擎或连接池。为每个请求提供独立的[数据库会话](https://fastapi.tiangolo.com/zh/.tutorial/sql-databases/#create-a-session-dependency)，以便它提交或回滚自己的事务。

### 包含的路由器和挂载的应用 { #included-routers-and-mounted-applications }

通过 `app.include_router()` 添加的路由属于主应用。即使其中只有一个路由使用了某个生命周期依赖项，FastAPI 也会在应用启动时初始化它。

[挂载的子应用](https://fastapi.tiangolo.com/zh/sub-applications/)有自己的生命周期。启动主应用只会运行主应用的生命周期。

### 使用生命周期上下文管理器 { #use-a-lifespan-context-manager }

对于 FastAPI 中的启动和关闭逻辑，建议使用上文介绍的[生命周期依赖项](#share-an-http-client-across-requests)。它们让你的*路径操作*和其他依赖项能够通过 `Depends()` 使用启动时创建的资源。

FastAPI 也支持 Starlette 的底层生命周期接口。如果你已有生命周期处理函数，或者某个库提供了这样的函数，可以将该函数直接传给 `FastAPI(lifespan=...)`。在下面的示例中，`@asynccontextmanager` 允许你将处理函数编写为带有 `yield` 的异步函数。

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI

def fake_answer_to_everything_ml_model(x: float):
    return x * 42

ml_models = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the ML model
    ml_models["answer_to_everything"] = fake_answer_to_everything_ml_model
    yield
    # Clean up the ML models and release the resources
    ml_models.clear()

app = FastAPI(lifespan=lifespan)

@app.get("/predict")
async def predict(x: float):
    result = ml_models["answer_to_everything"](https://fastapi.tiangolo.com/zh/x)
    return {"result": result}
```

在这个示例中，`yield` 之前的代码使模型可供 `/predict` 使用。`yield` 之后的代码会在应用关闭时清理模型。

要将此示例转换为生命周期依赖项，请移除 `@asynccontextmanager` 和未使用的 `app` 参数。然后将该函数注册为[应用级依赖项](#run-a-dependency-for-the-whole-application)。

### 备选事件方式（已弃用） { #alternative-events-deprecated }

`@app.on_event("startup")` 和 `@app.on_event("shutdown")` 装饰器已弃用。要将两个事件处理函数中的初始化和清理逻辑迁移到一个生命周期依赖项中，请将初始化代码放在 `yield` 之前，清理代码放在它之后。如果你向 `FastAPI()` 传入 `lifespan` 处理函数，FastAPI 会跳过已弃用的事件处理函数。

### 技术细节 { #technical-details }

应用的启动和关闭是 [ASGI 生命周期协议](https://asgi.readthedocs.io/en/latest/specs/lifespan.html)的一部分。你还可以进一步了解 [Starlette 中的生命周期处理函数](https://starlette.dev/lifespan/)。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@asynccontextmanager<br>
async def <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">lifespan</span>(<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">app</span>: FastAPI):<br>
&nbsp;&nbsp;&nbsp;&nbsp;app.state.llm = make_client()&nbsp;&nbsp; # 启动<br>
&nbsp;&nbsp;&nbsp;&nbsp;yield<br>
&nbsp;&nbsp;&nbsp;&nbsp;await app.state.llm.aclose()&nbsp;&nbsp;&nbsp;&nbsp;# 关闭<br>
<br>
app = FastAPI(lifespan=lifespan)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">旧的 `@app.on_event(&quot;startup&quot;)` 已弃用</b>：，新代码一律 lifespan。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">TestClient 只有进 `with` 才触发 lifespan</b>：，裸 `TestClient(app)` 不跑启动逻辑（详见 24-testing-lifespan）。</span></div>
</div>
</div>

## 一问一答

**问**：为什么模型客户端不该在每个请求里新建？
2. lifespan 里 yield 之后的代码什么时候执行？
3. 测试时接口报 `app.state` 没有某属性，先怀疑什么？

<details><summary>看答案</summary>
1. 每次新建等于每次重新建连/握手，无连接池复用，慢且容易耗尽连接。
2. 应用关闭时（服务器停机或 TestClient 退出 with）。
3. 测试没用 `with TestClient(app)`，lifespan 没跑，资源没建。
</details>

## 项目对照（agent-starter）

第 2 周接真模型后，httpx 异步客户端应该在 lifespan 里建一个全局复用（连接池复用、统一超时），而不是 `/agent` 每次请求新建。工具注册表、提示词模板这类启动加载一次的东西也放这里。本项目现在 mock 模式无外部连接，所以还没用上——接真 API 时第一件事就是加 lifespan。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

**应用启动时建一次、关闭时释放一次的资源（连接池、模型客户端、缓存），放在 lifespan 里，不要每次请求重建。**

## 本章自检

- [ ] 能默写 lifespan 骨架并解释 yield 前后时机
- [ ] 能区分 lifespan 与 yield 依赖的粒度
- [ ] 能说出本项目接真模型时哪些东西进 lifespan、哪些不进
