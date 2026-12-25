# 高级依赖

清单：[阶段2 10-advanced-dependencies](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/advanced-dependencies/（MIT 许可）

## 本节目标

- 能写带参数的依赖工厂
- 能把分页做成类依赖
- 知道依赖缓存默认行为

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **依赖工厂传参数**：def make_guard(role): return 依赖函数——同一逻辑不同配置复用
- **类即依赖**：类 __init__ 收查询参数、__call__ 或实例本身作依赖，适合分页参数组
- **yield 依赖管释放**：yield 前获取、后释放，异常时也能清理（阶段1 33节）
- **挂载位置分层**：全局 app 级、路由级、接口级、参数级，越靠外影响面越大
- **依赖结果可缓存**：同一请求内同一依赖默认只执行一次，use_cache=False 可关
- **依赖里抛 HTTPException**：鉴权失败直接抛，接口函数根本不会执行

</details>

### 参数化的依赖项 { #parameterized-dependencies }

目前我们看到的依赖项都是固定的函数或类。

但有时你可能希望为依赖项设置参数，而不必声明许多不同的函数或类。

假设我们要有一个依赖项，用来检查查询参数 `q` 是否包含某个固定内容。

但我们希望能够把这个固定内容参数化。

### “可调用”的实例 { #a-callable-instance }

在 Python 中，可以让某个类的实例变成“可调用对象”（callable）。

这里指的是类的实例（类本身已经是可调用的），而不是类本身。

为此，声明一个 `__call__` 方法：

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

class FixedContentQueryChecker:
    def __init__(self, fixed_content: str):
        self.fixed_content = fixed_content

    def __call__(self, q: str = ""):
        if q:
            return self.fixed_content in q
        return False

checker = FixedContentQueryChecker("bar")

@app.get("/query-checker/")
async def read_query_check(fixed_content_included: Annotated[bool, Depends(checker)]):
    return {"fixed_content_in_query": fixed_content_included}
```

在这种情况下，**FastAPI** 会使用这个 `__call__` 来检查附加参数和子依赖，并且稍后会调用它，把返回值传递给你的*路径操作函数*中的参数。

### 参数化实例 { #parameterize-the-instance }

现在，我们可以用 `__init__` 声明实例的参数，用来“参数化”这个依赖项：

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

class FixedContentQueryChecker:
    def __init__(self, fixed_content: str):
        self.fixed_content = fixed_content

    def __call__(self, q: str = ""):
        if q:
            return self.fixed_content in q
        return False

checker = FixedContentQueryChecker("bar")

@app.get("/query-checker/")
async def read_query_check(fixed_content_included: Annotated[bool, Depends(checker)]):
    return {"fixed_content_in_query": fixed_content_included}
```

在本例中，**FastAPI** 不会接触或关心 `__init__`，我们会在自己的代码中直接使用它。

### 创建实例 { #create-an-instance }

我们可以这样创建该类的实例：

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

class FixedContentQueryChecker:
    def __init__(self, fixed_content: str):
        self.fixed_content = fixed_content

    def __call__(self, q: str = ""):
        if q:
            return self.fixed_content in q
        return False

checker = FixedContentQueryChecker("bar")

@app.get("/query-checker/")
async def read_query_check(fixed_content_included: Annotated[bool, Depends(checker)]):
    return {"fixed_content_in_query": fixed_content_included}
```

这样就把依赖项“参数化”了，现在它内部带有属性 `checker.fixed_content` 的值 `"bar"`。

### 把实例作为依赖项 { #use-the-instance-as-a-dependency }

然后，我们可以在 `Depends(checker)` 中使用这个 `checker`，而不是 `Depends(FixedContentQueryChecker)`，因为依赖项是实例 `checker`，不是类本身。

解析依赖项时，**FastAPI** 会像这样调用 `checker`：

```Python
checker(q="somequery")
```

...并将其返回值作为依赖项的值，传给我们的*路径操作函数*中的参数 `fixed_content_included`：

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

class FixedContentQueryChecker:
    def __init__(self, fixed_content: str):
        self.fixed_content = fixed_content

    def __call__(self, q: str = ""):
        if q:
            return self.fixed_content in q
        return False

checker = FixedContentQueryChecker("bar")

@app.get("/query-checker/")
async def read_query_check(fixed_content_included: Annotated[bool, Depends(checker)]):
    return {"fixed_content_in_query": fixed_content_included}
```

> **提示：提示**
>
>
> 这些看起来可能有些牵强，目前它的用处也许还不太明显。
>
> 这些示例刻意保持简单，但展示了整体的工作方式。
>
> 在安全相关的章节里，有一些工具函数就是以相同的方式实现的。
>
> 如果你理解了这里的内容，你就已经知道那些安全工具在底层是如何工作的。
>

### 限制依赖项并发数 { #limit-dependency-concurrency }

在某些情况下，你可能希望限制同时使用某个依赖项的请求数量。

例如，你的数据库可用连接数可能有限。你可以让新请求在创建会话之前等待，直到另一个请求使用完它的会话。

你可以通过 `Depends()` 中的 `max_concurrency` 来实现这一点。

我们来更新 [SQL 数据库教程](https://fastapi.tiangolo.com/zh/.tutorial/sql-databases/)中的 `SessionDep` 别名：

```Python
SessionDep = Annotated[Session, Depends(get_session, max_concurrency=5)]
```

现在，最多可以有**五个请求**同时通过这个依赖项保持数据库会话打开。

如果另一个请求需要会话，它会等待，直到其中一个会话关闭。

等待期间，它**不会占用工作线程**，因此这些线程可以运行其他代码。

该值必须是正整数。默认值是 `None`，表示 FastAPI 不限制该依赖项同时运行的次数。

#### 在路由之间共享限制 { #share-the-limit-between-routes }

该示例中的所有路由都使用同一个 `SessionDep` 别名，因此它们共享五个会话的限制。

要共享限制，请复用**同一个 `Depends()` 对象**，例如像这里一样在 `Annotated` 别名中使用它。

如果你为每个路由都编写一个新的 `Depends(get_session, max_concurrency=5)`，那么每个路由都会有各自独立的五个会话的限制。即使它们都使用同一个 `get_session` 函数，也是如此。

在另一个应用中复用同一个 `SessionDep` 也会共享限制，前提是两个应用运行在同一个事件循环中。这也包括挂载的应用。

例如，如果两个应用为同一个数据库连接池使用这个 `SessionDep`，那么它们通过这个依赖项总共最多可以保持五个会话打开。

如果这些应用使用不同的连接池，并且需要独立的限制，请为每个应用创建单独的 `Depends()` 对象。

#### 关闭会话后再允许创建下一个 { #close-the-session-before-allowing-another-one }

在这个示例中，`get_session` 使用了 `yield`。在退出代码完成会话关闭之前，该会话会一直占用并发名额。

依赖项的 `scope` 决定了退出代码何时运行：

* 使用默认的 `scope="request"` 时，它会在响应发送之后运行。
* 使用 `scope="function"` 时，它会在*路径操作函数*结束后、发送响应之前运行。
* 使用 `scope="lifespan"` 时，它会在应用关闭时运行。各请求共享启动时创建的值。如果你以这种方式共享数据库连接池，并希望限制并发会话数，请在为每个请求提供会话的依赖项上设置 `max_concurrency`，而不是在使用 `scope="lifespan"` 的依赖项上设置。

你可以阅读关于[提前退出与作用域](https://fastapi.tiangolo.com/zh/.tutorial/dependencies/dependencies-with-yield/#early-exit-and-scope)的更多内容。

对于不带 `yield` 的依赖项，调用只会在函数结束之前占用并发名额。

如果你在 WebSocket 处理函数中使用请求作用域的带 `yield` 的依赖项，它会一直占用并发名额，直到处理函数退出且依赖项的退出代码执行完毕。

> **注意：注意**
>
>
> 复用[缓存的依赖项值](https://fastapi.tiangolo.com/zh/.tutorial/dependencies/sub-dependencies/#using-the-same-dependency-multiple-times)不会再次占用并发名额。如果不同的声明共享该值，只有实际调用依赖项的声明才会占用其自身的并发名额。
>

#### 为应用选择限制值 { #choose-a-limit-for-your-application }

根据这些会话可用的数据库连接数，选择合适的限制值。

如果应用的其他部分也使用这些连接，请为它们预留空间。FastAPI 不知道你的数据库连接池大小。

每个工作进程都有自己的限制。例如，使用这个依赖项的两个工作进程总共最多可以保持十个会话打开。

> **注意：技术细节**
>
>
> 每个事件循环的限制也是独立的。在不同事件循环中运行的应用不会共享限制，即使它们复用了同一个 `Depends()` 对象。
>

#### 需要多个资源的依赖项 { #dependencies-that-need-more-than-one-resource }

FastAPI 会先运行依赖项的子依赖项，然后再应用该依赖项的限制。

因此，要限制数据库会话数，请在创建会话的 `Depends(get_session, ...)` 上设置 `max_concurrency`。

如果一个请求在仍持有某个会话时又需要另一个会话，而持有的会话只有在请求结束时才会关闭，那么该请求可能会陷入阻塞。

例如，假设同一个请求两次使用了一个共享的 `Depends(get_session, max_concurrency=1, use_cache=False)`。

第一次调用创建一个会话。第二次调用等待该会话关闭。但第一个会话必须等请求结束才能关闭，而请求正在等待第二次调用。

两个请求也可能陷入阻塞：一个持有会话并等待另一个资源，而另一个持有该资源并等待会话。

如果你的请求需要多个资源，请按相同的顺序获取它们。FastAPI 会分别应用每个限制，不会提前预留请求所需的全部资源。

### 带 `yield` 的依赖项、`HTTPException`、`except` 与后台任务 { #dependencies-with-yield-httpexception-except-and-background-tasks }

> **警告：警告**
>
>
> 你很可能不需要了解这些技术细节。
>
> 这些细节主要在你的 FastAPI 应用版本低于 0.121.0 且你正遇到带 `yield` 的依赖项问题时才有用。
>

带 `yield` 的依赖项随着时间演进以覆盖不同用例并修复一些问题，下面是变更摘要。

#### 带 `yield` 的依赖项与 `scope` { #dependencies-with-yield-and-scope }

在 0.121.0 版本中，FastAPI 为带 `yield` 的依赖项新增了 `Depends(scope="function")` 的支持。

使用 `Depends(scope="function")` 时，`yield` 之后的退出代码会在*路径操作函数*结束后、响应发送给客户端之前立即执行。

而当使用默认的 `Depends(scope="request")` 时，`yield` 之后的退出代码会在响应发送之后执行。

你可以在文档 [带 `yield` 的依赖项 - 提前退出与 `scope`](https://fastapi.tiangolo.com/zh/.tutorial/dependencies/dependencies-with-yield/#early-exit-and-scope) 中了解更多。

#### 带 `yield` 的依赖项与 `StreamingResponse`（技术细节） { #dependencies-with-yield-and-streamingresponse-technical-details }

在 FastAPI 0.118.0 之前，如果你使用带 `yield` 的依赖项，它会在*路径操作函数*返回后、发送响应之前运行 `yield` 之后的退出代码。

这样做的目的是避免在等待响应通过网络传输期间不必要地占用资源。

这也意味着，如果你返回的是 `StreamingResponse`，那么该带 `yield` 的依赖项的退出代码会在开始发送响应前就已经执行完毕。

例如，如果你在带 `yield` 的依赖项中持有一个数据库会话，那么 `StreamingResponse` 在流式发送数据时将无法使用该会话，因为会话已经在 `yield` 之后的退出代码里被关闭了。

在 0.118.0 中，这一行为被回退为：让 `yield` 之后的退出代码在响应发送之后再执行。

> **注意：注意**
>
>
> 如你在下文所见，这与 0.106.0 之前的行为非常相似，但对若干边界情况做了改进和修复。
>

##### 需要提前执行退出代码的用例 { #use-cases-with-early-exit-code }

在某些特定条件下，旧的行为（在发送响应之前执行带 `yield` 依赖项的退出代码）会更有利。

例如，设想你在带 `yield` 的依赖项中仅用数据库会话来校验用户，而在*路径操作函数*中并不会再次使用该会话；同时，响应需要很长时间才能发送完，比如一个缓慢发送数据的 `StreamingResponse`，且它出于某种原因并不使用数据库。

这种情况下，会一直持有数据库会话直到响应发送完毕；但如果并不再使用它，就没有必要一直占用。

代码可能如下：

```python
import time
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from sqlmodel import Field, Session, SQLModel, create_engine

engine = create_engine("postgresql+psycopg://postgres:postgres@localhost/db")

class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str

app = FastAPI()

def get_session():
    with Session(engine) as session:
        yield session

def get_user(user_id: int, session: Annotated[Session, Depends(get_session)]):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=403, detail="Not authorized")

def generate_stream(query: str):
    for ch in query:
        yield ch
        time.sleep(0.1)

@app.get("/generate", dependencies=[Depends(get_user)])
def generate(query: str):
    return StreamingResponse(content=generate_stream(query))
```

退出代码（自动关闭 `Session`）位于：

```python
def get_session():
    with Session(engine) as session:
        yield session
```

...会在响应把慢速数据发送完之后才运行：

```python
def generate_stream(query: str):
    for ch in query:
        yield ch
        time.sleep(0.1)

@app.get("/generate", dependencies=[Depends(get_user)])
def generate(query: str):
    return StreamingResponse(content=generate_stream(query))
```

但由于 `generate_stream()` 并不使用数据库会话，因此在发送响应期间保持会话打开并非必要。

如果你使用的是 SQLModel（或 SQLAlchemy）并碰到这种特定用例，你可以在不再需要时显式关闭会话：

```python
def get_user(user_id: int, session: Annotated[Session, Depends(get_session)]):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=403, detail="Not authorized")
    session.close()
```

这样会话会释放数据库连接，让其他请求可以使用。

如果你还有其他需要在 `yield` 依赖项中提前退出的用例，请创建一个 [GitHub 讨论问题](https://github.com/fastapi/fastapi/discussions/new?category=questions)，说明你的具体用例以及为何提前关闭会对你有帮助。

如果确有有力的用例需要提前关闭，我会考虑新增一种选择性启用提前关闭的方式。

#### 带 `yield` 的依赖项与 `except`（技术细节） { #dependencies-with-yield-and-except-technical-details }

在 FastAPI 0.110.0 之前，如果你在带 `yield` 的依赖项中用 `except` 捕获了一个异常，并且没有再次抛出它，那么该异常会被自动抛出/转发给任意异常处理器或内部服务器错误处理器。

在 0.110.0 中对此作出了变更，以修复将异常转发为未处理（内部服务器错误）时造成的内存消耗问题，并使其与常规 Python 代码的行为保持一致。

#### 后台任务与带 `yield` 的依赖项（技术细节） { #background-tasks-and-dependencies-with-yield-technical-details }

在 FastAPI 0.106.0 之前，`yield` 之后抛出异常是不可行的，因为带 `yield` 的依赖项中的退出代码会在响应发送之后才执行，此时[异常处理器](https://fastapi.tiangolo.com/zh/.tutorial/handling-errors/#install-custom-exception-handlers)已经运行完毕。

之所以这样设计，主要是为了允许在后台任务中继续使用依赖项通过 `yield`“产出”的对象，因为退出代码会在后台任务完成之后才执行。

在 FastAPI 0.106.0 中，这一行为被修改，目的是避免在等待响应通过网络传输时一直占用资源。

> **提示：提示**
>
>
> 另外，后台任务通常是一段独立的逻辑，应该单独处理，并使用它自己的资源（例如它自己的数据库连接）。
>
> 因此，这样做你的代码通常会更清晰。
>

如果你过去依赖于旧行为，现在应在后台任务内部自行创建所需资源，并且只在内部使用不依赖于带 `yield` 依赖项资源的数据。

例如，不要复用相同的数据库会话，而是在后台任务内部创建一个新的会话，并用这个新会话从数据库获取对象。然后，不是把数据库对象本身作为参数传给后台任务函数，而是传递该对象的 ID，并在后台任务函数内部再次获取该对象。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">def</span> require_role(role: str):<br>
&nbsp;&nbsp;&nbsp;&nbsp;def checker(user=Depends(current_user)):<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;if user.role != role: raise <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">HTTPException</span>(403)<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return user<br>
&nbsp;&nbsp;&nbsp;&nbsp;return checker<br>
<br>
@<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">app</span>.delete(&#x27;/x&#x27;, dependencies=[Depends(require_role(&#x27;admin&#x27;))])
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">依赖工厂传参数</b>：def make_guard(role): return 依赖函数——同一逻辑不同配置复用</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">挂载位置分层</b>：全局 app 级、路由级、接口级、参数级，越靠外影响面越大</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">依赖里抛 HTTPException</b>：鉴权失败直接抛，接口函数根本不会执行</span></div>
</div>
</div>

## 一问一答

**问**：依赖工厂解决什么？

<details><summary>看答案</summary>
同一依赖逻辑带不同配置复用。
</details>

**问**：类依赖的好处？

<details><summary>看答案</summary>
参数组打包，签名干净、文档仍展开。
</details>

**问**：同一依赖一请求跑几次？

<details><summary>看答案</summary>
默认一次，结果复用。
</details>

## 项目对照（agent-starter）

对照 agent-starter：分页参数做成类依赖给会话列表/评估记录共用；require_role('admin') 工厂给管理接口；数据库会话用 yield 依赖保证关闭。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

依赖进阶三板斧：带参数的依赖工厂、类依赖、yield 资源释放，外加全局/路由级挂载位置的选择。

- 依赖工厂忘了 return 内层函数
- 全局依赖里做重活，所有接口一起变慢

## 本章自检

- [ ] 能写带参数的依赖工厂
- [ ] 能把分页做成类依赖
- [ ] 知道依赖缓存默认行为
- [ ] 示例 `examples/stage2/10_advanced_dependencies.py` 能独立跑通并看懂每条断言
