# yield 依赖⭐

清单：[阶段1 33-dependencies-dependencies-with-yield](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/dependencies/dependencies-with-yield/

## 本节目标

- 会用 yield 依赖管理连接、会话、文件等需释放的资源。
- 理解获取/注入/释放的时机与异常路径保证。
- 会写事务型依赖（成功提交、失败回滚）。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 结构：`db = get_conn(); try: yield db; finally: db.close()`，与 `with` 上下文管理器同一思想。
- 时机：yield 前在接口执行前跑，yield 后在**响应发出之后**跑，接口里拿到的资源在整个处理期间有效。
- **finally 保证释放**：接口正常返回、抛 HTTPException、抛未预料异常，释放代码都执行，连接不会泄漏。
- 事务型依赖：`try: yield; except: rollback; else: commit; finally: close`，成功提交、失败回滚一处写清。
- 只能 yield 一次：依赖函数里出现第二个 yield 是错误，框架按上下文管理器协议处理。
- 异步版用 `async def` + yield，获取/释放里可 await，如异步数据库会话。
- 子依赖链中每层可各自 yield，释放顺序与获取相反（内层先释放），像栈一样。
- 释放阶段抛错要小心：响应已发出，此时异常只能记录日志，改不了已返回的结果。
- 类比 Spring：像 `@Transactional` 的环绕通知，或请求作用域 Bean 的销毁回调。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

FastAPI 支持那些在完成后执行一些<dfn title="有时也称为：“退出代码”、“清理代码”、“拆卸代码”、“关闭代码”、“上下文管理器退出代码”等">额外步骤</dfn>的依赖项。

为此，使用 `yield` 而不是 `return`，并把这些额外步骤（代码）写在后面。

> **提示：提示**
>
>
> 确保在每个依赖里只使用一次 `yield`。
>

> **注意：技术细节**
>
>
> 任何可以与以下装饰器一起使用的函数：
>
> * [`@contextlib.contextmanager`](https://docs.python.org/3/library/contextlib.html#contextlib.contextmanager) 或
> * [`@contextlib.asynccontextmanager`](https://docs.python.org/3/library/contextlib.html#contextlib.asynccontextmanager)
>
> 都可以作为 **FastAPI** 的依赖项。
>
> 实际上，FastAPI 在内部就是用的这两个装饰器。
>

### 使用 `yield` 的数据库依赖项 { #a-database-dependency-with-yield }

例如，你可以用这种方式创建一个数据库会话，并在完成后将其关闭。

在创建响应之前，只会执行 `yield` 语句及其之前的代码：

```python
async def get_db():
    db = DBSession()
    try:
        yield db
    finally:
        db.close()
```

`yield` 产生的值会注入到 *路径操作* 和其他依赖项中：

```python
async def get_db():
    db = DBSession()
    try:
        yield db
    finally:
        db.close()
```

`yield` 语句后面的代码会在响应之后执行：

```python
async def get_db():
    db = DBSession()
    try:
        yield db
    finally:
        db.close()
```

> **提示：提示**
>
>
> 你可以使用 `async` 或普通函数。
>
> **FastAPI** 会像处理普通依赖一样对它们进行正确处理。
>

### 生命周期依赖项 { #lifespan-dependencies }

上面的数据库会话属于单个请求。有些资源需要在应用的整个**生命周期**内保持打开，从启动直到关闭。

例如，假设 `get_http_client()` 打开一个 HTTP 客户端并通过 `yield` 返回它。使用 `Depends(get_http_client, scope="lifespan")` 时，FastAPI 会在启动时调用该依赖一次，在请求之间共享这个客户端，并在关闭时运行 `yield` 后的清理代码。

你可以在进阶教程的[生命周期依赖项](https://fastapi.tiangolo.com/zh/tutorial/..advanced/lifespan/)中了解更多。

### 同时使用 `yield` 和 `try` 的依赖项 { #a-dependency-with-yield-and-try }

如果你在带有 `yield` 的依赖中使用了 `try` 代码块，那么当使用该依赖时抛出的任何异常你都会收到。

例如，如果在中间的某处代码中（在另一个依赖或在某个 *路径操作* 中）发生了数据库事务“回滚”或产生了其他异常，你会在你的依赖中收到这个异常。

因此，你可以在该依赖中用 `except SomeException` 来捕获这个特定异常。

同样地，你可以使用 `finally` 来确保退出步骤一定会被执行，无论是否发生异常。

```python
async def get_db():
    db = DBSession()
    try:
        yield db
    finally:
        db.close()
```

### 使用 `yield` 的子依赖项 { #sub-dependencies-with-yield }

你可以声明任意大小和形状的子依赖及其“树”，其中任意一个或全部都可以使用 `yield`。

**FastAPI** 会确保每个带有 `yield` 的依赖中的“退出代码”按正确的顺序运行。

例如，`dependency_c` 可以依赖 `dependency_b`，而 `dependency_b` 则依赖 `dependency_a`：

```python
from typing import Annotated

from fastapi import Depends

async def dependency_a():
    dep_a = generate_dep_a()
    try:
        yield dep_a
    finally:
        dep_a.close()

async def dependency_b(dep_a: Annotated[DepA, Depends(dependency_a)]):
    dep_b = generate_dep_b()
    try:
        yield dep_b
    finally:
        dep_b.close(dep_a)

async def dependency_c(dep_b: Annotated[DepB, Depends(dependency_b)]):
    dep_c = generate_dep_c()
    try:
        yield dep_c
    finally:
        dep_c.close(dep_b)
```

并且它们都可以使用 `yield`。

在这种情况下，`dependency_c` 在执行其退出代码时需要 `dependency_b`（此处命名为 `dep_b`）的值仍然可用。

而 `dependency_b` 又需要 `dependency_a`（此处命名为 `dep_a`）的值在其退出代码中可用。

```python
from typing import Annotated

from fastapi import Depends

async def dependency_a():
    dep_a = generate_dep_a()
    try:
        yield dep_a
    finally:
        dep_a.close()

async def dependency_b(dep_a: Annotated[DepA, Depends(dependency_a)]):
    dep_b = generate_dep_b()
    try:
        yield dep_b
    finally:
        dep_b.close(dep_a)

async def dependency_c(dep_b: Annotated[DepB, Depends(dependency_b)]):
    dep_c = generate_dep_c()
    try:
        yield dep_c
    finally:
        dep_c.close(dep_b)
```

同样地，你可以将一些依赖用 `yield`，另一些用 `return`，并让其中一些依赖依赖于另一些。

你也可以有一个依赖需要多个带有 `yield` 的依赖，等等。

**FastAPI** 将确保一切都按正确的顺序运行。

> **注意：技术细节**
>
>
> 这要归功于 Python 的[上下文管理器](https://docs.python.org/3/library/contextlib.html)。
>
> **FastAPI** 在内部使用它们来实现这一点。
>

### 同时使用 `yield` 和 `HTTPException` 的依赖项 { #dependencies-with-yield-and-httpexception }

你已经看到可以在带有 `yield` 的依赖中使用 `try` 块尝试执行一些代码，然后在 `finally` 之后运行一些退出代码。

你也可以使用 `except` 来捕获引发的异常并对其进行处理。

例如，你可以抛出一个不同的异常，如 `HTTPException`。

> **提示：提示**
>
>
> 这是一种相对高级的技巧，在大多数情况下你并不需要使用它，因为你可以在应用的其他代码中（例如在 *路径操作函数* 里）抛出异常（包括 `HTTPException`）。
>
> 但是如果你需要，它就在这里。🤓
>

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

app = FastAPI()

data = {
    "plumbus": {"description": "Freshly pickled plumbus", "owner": "Morty"},
    "portal-gun": {"description": "Gun to create portals", "owner": "Rick"},
}

class OwnerError(Exception):
    pass

def get_username():
    try:
        yield "Rick"
    except OwnerError as e:
        raise HTTPException(status_code=400, detail=f"Owner error: {e}")

@app.get("/items/{item_id}")
def get_item(item_id: str, username: Annotated[str, Depends(get_username)]):
    if item_id not in data:
        raise HTTPException(status_code=404, detail="Item not found")
    item = data[item_id]
    if item["owner"] != username:
        raise OwnerError(username)
    return item
```

如果你想捕获异常并基于它创建一个自定义响应，请创建一个[自定义异常处理器](https://fastapi.tiangolo.com/zh/tutorial/.handling-errors/#install-custom-exception-handlers)。

### 同时使用 `yield` 和 `except` 的依赖项 { #dependencies-with-yield-and-except }

如果你在带有 `yield` 的依赖中使用 `except` 捕获了一个异常，并且你没有再次抛出它（或抛出一个新异常），FastAPI 将无法察觉发生过异常，就像普通的 Python 代码那样：

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

app = FastAPI()

class InternalError(Exception):
    pass

def get_username():
    try:
        yield "Rick"
    except InternalError:
        print("Oops, we didn't raise again, Britney 😱")

@app.get("/items/{item_id}")
def get_item(item_id: str, username: Annotated[str, Depends(get_username)]):
    if item_id == "portal-gun":
        raise InternalError(
            f"The portal gun is too dangerous to be owned by {username}"
        )
    if item_id != "plumbus":
        raise HTTPException(
            status_code=404, detail="Item not found, there's only a plumbus here"
        )
    return item_id
```

在这种情况下，客户端会像预期那样看到一个 *HTTP 500 Internal Server Error* 响应，因为我们没有抛出 `HTTPException` 或类似异常，但服务器将**没有任何日志**或其他关于错误是什么的提示。😱

#### 在带有 `yield` 和 `except` 的依赖中务必 `raise` { #always-raise-in-dependencies-with-yield-and-except }

如果你在带有 `yield` 的依赖中捕获到了一个异常，除非你抛出另一个 `HTTPException` 或类似异常，**否则你应该重新抛出原始异常**。

你可以使用 `raise` 重新抛出同一个异常：

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

app = FastAPI()

class InternalError(Exception):
    pass

def get_username():
    try:
        yield "Rick"
    except InternalError:
        print("We don't swallow the internal error here, we raise again 😎")
        raise

@app.get("/items/{item_id}")
def get_item(item_id: str, username: Annotated[str, Depends(get_username)]):
    if item_id == "portal-gun":
        raise InternalError(
            f"The portal gun is too dangerous to be owned by {username}"
        )
    if item_id != "plumbus":
        raise HTTPException(
            status_code=404, detail="Item not found, there's only a plumbus here"
        )
    return item_id
```

现在客户端仍会得到同样的 *HTTP 500 Internal Server Error* 响应，但服务器日志中会有我们自定义的 `InternalError`。😎

### 使用 `yield` 的依赖项的执行 { #execution-of-dependencies-with-yield }

下图从上到下展示一个请求的执行过程。请求依赖通过 `yield` 返回一个数据库会话。每个会话都从连接池获取连接，而这个连接池由生命周期依赖在启动时创建。

```mermaid
sequenceDiagram

participant client as Client
participant handler as Exception handler
participant dep as Dependency with yield
participant operation as Path Operation
participant tasks as Background tasks

    Note over client,tasks: At startup, a lifespan dependency creates and yields the shared connection pool
    Note over client,operation: Can raise exceptions, including HTTPException
    client ->> dep: Start request
    Note over dep: Get a connection from the pool
    opt raise Exception
        dep -->> handler: Raise Exception
        handler -->> client: HTTP error response
    end
    dep ->> operation: Yield the session
    opt raise
        operation -->> dep: Raise Exception (e.g. HTTPException)
        opt handle
            dep -->> dep: Can catch exception, raise a new HTTPException, raise other exception
        end
        handler -->> client: HTTP error response
    end

    operation ->> client: Return response to client
    Note over client,operation: Response is already sent, can't change it anymore
    opt Tasks
        operation -->> tasks: Send background tasks
    end
    opt Raise other exception
        tasks -->> tasks: Handle exceptions in the background task code
    end
    Note over dep: Return the connection to the pool
    Note over client,tasks: At shutdown, the lifespan dependency closes the pool
```

> **注意：注意**
>
>
> 只会向客户端发送**一次响应**。它可能是某个错误响应，或者是来自 *路径操作* 的响应。
>
> 在其中一个响应发送之后，就不能再发送其他响应了。
>

> **提示：提示**
>
>
> 如果 *路径操作函数* 抛出异常（包括 `HTTPException`），FastAPI 会将其传回为该请求进入的带有 `yield` 的依赖项。在大多数情况下，你会希望在带有 `yield` 的依赖中重新抛出相同的异常或一个新的异常，以确保它被正确处理。
>

### 提前退出与 `scope` { #early-exit-and-scope }

通常，带有 `yield` 的依赖的退出代码会在响应发送给客户端**之后**执行。

但如果你知道在从 *路径操作函数* 返回之后不再需要使用该依赖，你可以使用 `Depends(scope="function")` 告诉 FastAPI：应当在 *路径操作函数* 返回后、但在**响应发送之前**关闭该依赖。

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

def get_username():
    try:
        yield "Rick"
    finally:
        print("Cleanup up before response is sent")

@app.get("/users/me")
def get_user_me(username: Annotated[str, Depends(get_username, scope="function")]):
    return username
```

`Depends()` 接收一个 `scope` 参数，可为：

* `"function"`：在处理请求的 *路径操作函数* 之前启动依赖，在 *路径操作函数* 结束后结束依赖，但在响应发送给客户端**之前**。因此，依赖函数将围绕这个*路径操作函数*执行。
* `"request"`：在处理请求的 *路径操作函数* 之前启动依赖（与使用 `"function"` 时类似），但在响应发送给客户端**之后**结束。因此，依赖函数将围绕这个**请求**与响应周期执行。
* `"lifespan"` 让请求从启动到关闭期间共享一个值，如[生命周期依赖项](#lifespan-dependencies)一节所述。

如果未指定且依赖包含 `yield`，则默认 `scope` 为 `"request"`。

#### 子依赖的 `scope` { #scope-for-sub-dependencies }

带有 `yield` 的依赖需要其子依赖保持可用，直到自身的清理工作完成。

* `"lifespan"` 依赖只能使用其他 `"lifespan"` 依赖。FastAPI 会在关闭时按相反顺序运行它们的清理代码。
* 带有 `yield` 的 `"request"` 依赖可以使用 `"request"` 或 `"lifespan"` 依赖。
* `"function"` 依赖可以使用所有三种作用域。

例如，请求作用域的依赖可以使用共享的数据库连接池创建会话。随后，函数作用域的依赖可以使用请求作用域的依赖通过 `yield` 返回的值。

```mermaid
sequenceDiagram

participant client as Client
participant app as FastAPI
participant life as scope="lifespan"
participant dep_req as scope="request"
participant dep_func as scope="function"

    app ->> life: Create connection pool at startup
    life -->> app: Yield connection pool
    loop Each request
        client ->> app: Send request
        app ->> dep_req: Pass shared connection pool
        dep_req -->> app: Yield request-scoped value
        app ->> dep_func: Pass request-scoped value
        dep_func -->> app: Yield function-scoped value
        app ->> app: Run path operation
        app ->> dep_func: Run cleanup after yield
        app -->> client: Send response
        app ->> dep_req: Run cleanup after yield
    end
    app ->> life: Close connection pool at shutdown
```

### 包含 `yield`、`HTTPException`、`except` 和后台任务的依赖项 { #dependencies-with-yield-httpexception-except-and-background-tasks }

带有 `yield` 的依赖项随着时间演进以涵盖不同的用例并修复了一些问题。

如果你想了解在不同 FastAPI 版本中发生了哪些变化，可以在进阶指南中阅读更多：[高级依赖项 —— 包含 `yield`、`HTTPException`、`except` 和后台任务的依赖项](https://fastapi.tiangolo.com/zh/tutorial/..advanced/advanced-dependencies/#dependencies-with-yield-httpexception-except-and-background-tasks)。

### 上下文管理器 { #context-managers }

#### 什么是“上下文管理器” { #what-are-context-managers }

“上下文管理器”是你可以在 `with` 语句中使用的任意 Python 对象。

例如，[你可以用 `with` 来读取文件](https://docs.python.org/3/tutorial/inputoutput.html#reading-and-writing-files)：

```Python
with open("./somefile.txt") as f:
    contents = f.read()
    print(contents)
```

在底层，`open("./somefile.txt")` 会创建一个“上下文管理器”对象。

当 `with` 代码块结束时，它会确保文件被关闭，即使期间发生了异常。

当你用 `yield` 创建一个依赖时，**FastAPI** 会在内部为它创建一个上下文管理器，并与其他相关工具结合使用。

#### 将装饰后的函数用作依赖项 { #use-a-decorated-function-as-a-dependency }

如果你的依赖使用了 `yield`，并且带有 `@contextlib.contextmanager` 或 `@contextlib.asynccontextmanager` 装饰器，你可以将函数本身传给 `Depends()`。FastAPI 会进入上下文管理器，注入函数通过 `yield` 返回的值，并在依赖的作用域结束时运行清理代码。

例如，你可以通过生命周期依赖在请求之间共享一个 HTTP 客户端。

```python
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from httpx2 import AsyncClient

app = FastAPI()

@asynccontextmanager
async def github_client():
    async with AsyncClient(base_url="https://api.github.com") as client:
        yield client

GitHubClient = Annotated[AsyncClient, Depends(github_client, scope="lifespan")]

@app.get("/release")
async def read_release(github: GitHubClient):
    response = await github.get("/repos/fastapi/fastapi/releases/latest")
    response.raise_for_status()
    return response.json()["tag_name"]
```

在这里，FastAPI 会在启动时打开一个客户端，并在关闭时将其关闭。使用默认的请求作用域时，每个使用该依赖的请求都会获得一个新的客户端。

如果你编写的依赖仅供 FastAPI 使用，可以省略装饰器。如果你还想在 `with` 或 `async with` 块中调用同一个函数，则使用装饰器。

#### 在带有 `yield` 的依赖中使用上下文管理器 { #using-context-managers-in-dependencies-with-yield }

> **警告：警告**
>
>
> 这算是一个“高级”概念。
>
> 如果你刚开始使用 **FastAPI**，现在可以先跳过。
>

在 Python 中，你可以通过[创建一个带有 `__enter__()` 和 `__exit__()` 方法的类](https://docs.python.org/3/reference/datamodel.html#context-managers)来创建上下文管理器。

你也可以在 **FastAPI** 的带有 `yield` 的依赖中通过在依赖函数内部使用
`with` 或 `async with` 语句来使用它们：

```python
class MySuperContextManager:
    def __init__(self):
        self.db = DBSession()

    def __enter__(self):
        return self.db

    def __exit__(self, exc_type, exc_value, traceback):
        self.db.close()

async def get_db():
    with MySuperContextManager() as db:
        yield db
```

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
async def get_db():<br>
&nbsp;&nbsp;&nbsp;&nbsp;db = DBSession()<br>
&nbsp;&nbsp;&nbsp;&nbsp;try:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">yield db</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">finally:</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;db.close()<br>
<br>
@app.get(&quot;/items/&quot;)<br>
def read_items(db: Annotated[Session, <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Depends(get_db)</span>]): ...
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">yield</b>：官方：yield 前是准备、yield 的值注入接口、yield 后是清理</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">finally 清理</b>：响应发完后执行关闭，异常时也执行，约等于 Spring 的资源释放</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Depends</b>：用法和普通依赖一样，框架管生命周期</span></div>
</div>
</div>

## 增补：一问一答

**问**：yield 后的代码在什么时候执行？

<details><summary>看答案</summary>
响应发出之后，接口处理完成才执行释放。
</details>

**问**：接口抛异常时资源还释放吗，靠什么保证？

<details><summary>看答案</summary>
释放，靠 try/finally 包住 yield。
</details>

**问**：事务依赖成功与失败分别走哪条分支？

<details><summary>看答案</summary>
成功走 else 提交，异常走 except 回滚，finally 都关连接。
</details>

## 增补：项目对照（agent-starter）

- 数据库会话：41 节 SQL 数据库的 `get_db` 正是本节形态，一请求一会话、结束自动关，先学机制再接真库。
- 模型客户端连接、临时文件、工具执行的工作目录，都用 yield 依赖获取与清理，异常路径不留残留。
- Agent 事务边界：工具写操作与会话记录同事务，成功提交、失败回滚，避免「工具执行了但记录没存」或反之的半截状态。
- 测试照示例写事件断言：正常与异常两条路径都验证释放发生，连接泄漏在测试期就暴露。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**yield 依赖管资源生命周期：准备 → 注入 → 响应后清理**。数据库会话、事务都用它，清理写 finally。

## 本章自检

- [ ] 能默写 get_db 的 try/yield/finally 结构并说清三段时机。
- [ ] 能写事务依赖并区分 commit/rollback 分支。
- [ ] 能解释为什么释放代码在响应发出后执行。
- [ ] 运行示例，确认正常、异常、事务成功、事务失败四组事件断言通过。
