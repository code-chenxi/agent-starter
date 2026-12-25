# 异步测试 ⭐

清单：[阶段2 26-async-tests](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/async-tests/（MIT 许可）

## 本节目标

- 能默写 AsyncClient+ASGITransport 骨架
- 知道 anyio 与 pytest-asyncio 二选一及本机现状
- 能设计本项目并发与取消两条异步用例

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 写法：`transport = httpx.ASGITransport(app=app)`，`AsyncClient(transport=..., base_url="http://test")`，请求全程 await。
- pytest 里跑 async 测试需要插件：官方推荐 anyio（`@pytest.mark.anyio` + anyio_backend fixture）或 pytest-asyncio；**本机两个都没装好对应配置，示例用 `asyncio.run` 包一层等价验证**。
- **AsyncClient 不自动触发 lifespan**，依赖启动资源的测试要手动包 `app.router.lifespan_context(app)` 或用 asgi-lifespan。
- 同步 TestClient 也能测 async 接口（它内部跑事件循环），但测不了并发行为；要测并发/取消/流式时序才必须异步测。
- 异步测试里别混同步阻塞调用，会把事件循环卡住、假装成超时。

</details>

您已经了解了如何使用 `TestClient` 测试 **FastAPI** 应用程序。但是到目前为止，您只了解了如何编写同步测试，而没有使用 `async` 异步函数。

在测试中能够使用异步函数可能会很有用，比如当您需要异步查询数据库的时候。想象一下，您想要测试向 FastAPI 应用程序发送请求，然后验证您的后端是否成功在数据库中写入了正确的数据，与此同时您使用了异步的数据库的库。

让我们看看如何才能实现这一点。

### pytest.mark.anyio { #pytest-mark-anyio }

如果我们想在测试中调用异步函数，那么我们的测试函数必须是异步的。 AnyIO 为此提供了一个简洁的插件，它允许我们指定一些测试函数要异步调用。

### HTTPX { #httpx }

即使您的 **FastAPI** 应用程序使用普通的 `def` 函数而不是 `async def` ，它本质上仍是一个 `async` 异步应用程序。

`TestClient` 在内部通过一些“魔法”操作，使得您可以在普通的 `def` 测试函数中调用异步的 FastAPI 应用程序，并使用标准的 pytest。但当我们在异步函数中使用它时，这种“魔法”就不再生效了。由于测试以异步方式运行，我们无法在测试函数中继续使用 `TestClient`。

`TestClient` 是基于 [HTTPX](https://www.python-httpx.org) 的。幸运的是，我们可以直接使用它来测试 API。

### 示例 { #example }

举个简单的例子，让我们来看一个与[更大的应用](https://fastapi.tiangolo.com/zh/.tutorial/bigger-applications/)和[测试](https://fastapi.tiangolo.com/zh/.tutorial/testing/)中描述的类似文件结构：

```
.
├── app
│   ├── __init__.py
│   ├── main.py
│   └── test_main.py
```

文件 `main.py` 将包含:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Tomato"}
```

文件 `test_main.py` 将包含针对 `main.py` 的测试，现在它可能看起来如下：

```python
import pytest
from httpx import ASGITransport, AsyncClient

from .main import app

@pytest.mark.anyio
async def test_root():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        response = await ac.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Tomato"}
```

### 运行测试 { #run-it }

您可以通过以下方式照常运行测试：

```console
$ uv run pytest

---> 100%
```

### 详细说明 { #in-detail }

这个标记 `@pytest.mark.anyio` 会告诉 pytest 该测试函数应该被异步调用：

```python
import pytest
from httpx import ASGITransport, AsyncClient

from .main import app

@pytest.mark.anyio
async def test_root():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        response = await ac.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Tomato"}
```

> **提示：提示**
>
>
> 请注意，测试函数现在用的是 `async def`，而不是像以前使用 `TestClient` 时那样只是 `def` 。
>

我们现在可以使用应用程序创建一个 `AsyncClient` ，并使用 `await` 向其发送异步请求。

```python
import pytest
from httpx import ASGITransport, AsyncClient

from .main import app

@pytest.mark.anyio
async def test_root():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        response = await ac.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Tomato"}
```

这相当于：

```Python
response = client.get("/")
```

...我们曾经通过它向 `TestClient` 发出请求。

> **提示：提示**
>
>
> 请注意，我们正在将 async/await 与新的 `AsyncClient` 一起使用——请求是异步的。
>

> **警告：警告**
>
>
> 如果您的应用程序需要执行启动和关闭逻辑，请在 `AsyncClient` 代码块外层使用 `async with LifespanManager(app) as manager`。将 `ASGITransport(app=manager.app)` 传给客户端，以便请求可以使用启动时创建的资源。请参阅 [asgi-lifespan 测试示例](https://github.com/florimondmanca/asgi-lifespan#sending-lifespan-events-for-testing)。
>

### 其他异步函数调用 { #other-asynchronous-function-calls }

由于测试函数现在是异步的，因此除了在测试中向 FastAPI 应用程序发送请求之外，您现在还可以调用（和使用 `await` 等待）其他 `async` 异步函数，就和您在代码中的其他任何地方调用它们的方法一样。

> **提示：提示**
>
>
> 如果您在测试程序中集成异步函数调用的时候遇到一个 `RuntimeError: Task attached to a different loop` 的报错（例如，使用 [MongoDB 的 MotorClient](https://stackoverflow.com/questions/41584243/runtimeerror-task-attached-to-a-different-loop) 时），请记住，要在异步函数中实例化需要事件循环的对象。对于跨请求共享的资源，请在异步的[生命周期依赖项](https://fastapi.tiangolo.com/zh/lifespan/#share-an-http-client-across-requests)中创建它。
>

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
transport = httpx.ASGITransport(app=app)<br>
async with httpx.<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">AsyncClient</span>(transport=transport, base_url=&quot;http://test&quot;) as client:<br>
&nbsp;&nbsp;&nbsp;&nbsp;r = await client.get(&quot;/slow&quot;)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">AsyncClient 不自动触发 lifespan</b>：，依赖启动资源的测试要手动包 `app.router.lifespan_context(app)` 或用 asgi-lifespan。</span></div>
</div>
</div>

## 一问一答

**问**：TestClient 能测 async 接口，为什么还要 AsyncClient？
2. ASGITransport 是干什么的？
3. 异步测试里 lifespan 谁触发？

<details><summary>看答案</summary>
1. TestClient 同步驱动，测不了并发、取消、流式时序等异步行为。
2. 把 httpx 请求直接转成 ASGI 调用打进应用，不走网络。
3. 不自动触发，要手动 lifespan_context 或 asgi-lifespan 库。
</details>

## 项目对照（agent-starter）

第 2 周 `/agent` 改 async 调模型后，普通用例继续用 TestClient 就够；但「并发 10 个请求不串话」「客户端断开后取消模型调用」这类只能异步测。示例演示了并发 gather 三个请求。装 anyio 后把示例函数改成 `@pytest.mark.anyio async def test_...` 即可进 pytest。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

**测 async 接口用 `httpx.AsyncClient + ASGITransport`，不开端口、不起服务器，在事件循环里直接打应用。**

- 忘了 base_url 会报错；ASGITransport 没有真域名，写 http://test 占位。
- 异步测试没触发 lifespan 时症状同裸 TestClient：app.state 没东西。

## 本章自检

- [ ] 能默写 AsyncClient+ASGITransport 骨架
- [ ] 知道 anyio 与 pytest-asyncio 二选一及本机现状
- [ ] 能设计本项目并发与取消两条异步用例
