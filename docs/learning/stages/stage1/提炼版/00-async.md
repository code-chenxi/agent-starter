# 异步入门 async/await（清单 阶段1 00-async） ⭐

官方链接：https://fastapi.tiangolo.com/tutorial/async/

FastAPI 路径操作可以写普通 `def`，也可以写 `async def`。选哪种不看潮流，看函数体里等待的是什么：等网络/数据库用 async，跑阻塞代码用 def。

## 核心要点

- **`async def` 定义协程函数**：调用它只得到协程对象，必须 `await`（或交给事件循环）才会真正执行。
- **`await` 只能出现在 `async def` 里**，且只能 await 协程、Task、Future 这类可等待对象，`await 123` 直接报错。
- **async 的收益是等待时让出执行权**：等 LLM 接口返回的几秒里，事件循环能去处理别的请求，而不是整进程干等。
- **普通 `def` 路径操作会被 FastAPI 放进线程池执行**，所以里面写阻塞的同步代码不会卡住事件循环。
- **最危险的写法是在 `async def` 里调阻塞函数**，如 `time.sleep()`、同步 `requests.get()`、同步文件大读写——它会霸占事件循环，所有请求一起卡。
- **并发多个异步调用用 `asyncio.gather()`**：同时等多个工具/接口，总耗时约等于最慢的那个，而不是逐个相加。
- **判断口诀**：要 `await` 别的库就 `async def`；只有同步阻塞调用就 `def`；两者都不沾（纯计算小逻辑）随便，`def` 更简单。
- **CPU 密集计算 async 帮不上忙**：事件循环是单线程协作式，算得久照样堵；这类活要放线程池/进程池或后台任务。

## 最小示例

```python
import asyncio

async def fake_llm(name: str, delay: float) -> str:
    await asyncio.sleep(delay)   # 模拟等网络，不阻塞事件循环
    return f"{name} done"

@app.get("/parallel")
async def parallel():
    a, b = await asyncio.gather(fake_llm("A", 0.2), fake_llm("B", 0.1))
    return {"results": [a, b]}
```

完整可运行示例：`examples/stage1/00_async.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- agent-starter 现在的 `/agent` 是普通 `def`，因为 mock_llm 和工具都是同步函数，这样写没问题。
- 第 2 周接真实 LLM 时，httpx 异步客户端的调用要 `await`，那时 `/agent` 必须改成 `async def`。
- 若某个工具是同步阻塞的（如本地计算器还好、同步读大文件不好），在 async 接口里要用 `run_in_threadpool` 包一层，别直接调。

## 自测题

1. `async def` 函数直接调用会立即执行函数体吗？
   <details><summary>看答案</summary>
   不会，只返回协程对象；不 await 就永远不跑，还会报 never awaited 警告。
   </details>
2. 在 `async def` 接口里写 `time.sleep(5)` 会怎样？
   <details><summary>看答案</summary>
   阻塞事件循环 5 秒，期间所有请求（包括 /health）都无响应；应改 `await asyncio.sleep(5)` 或把接口改普通 def。
   </details>
3. 接口里只有同步的数据库驱动调用，该用 def 还是 async def？
   <details><summary>看答案</summary>
   用普通 def，FastAPI 会把它放线程池，不堵事件循环。
   </details>
