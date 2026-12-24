# 异步入门 async/await ⭐

清单：[阶段1 00-async](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/async/

FastAPI 路径操作可以写普通 `def`，也可以写 `async def`。选哪种不看潮流，看函数体里等待的是什么：等网络/数据库用 async，跑阻塞代码用 def。

## 本节目标

- 能解释协程为什么调用了却不执行
- 能说清 def 路径操作在线程池、async def 在事件循环
- 能在 async 接口里正确并发两个调用并处理失败
- 看到阻塞调用能判断该改 def、换异步库还是 run_in_threadpool

## 核心要点速览

- **`async def` 定义协程函数**：调用它只得到协程对象，必须 `await`（或交给事件循环）才会真正执行。
- **`await` 只能出现在 `async def` 里**，且只能 await 协程、Task、Future 这类可等待对象，`await 123` 直接报错。
- **async 的收益是等待时让出执行权**：等 LLM 接口返回的几秒里，事件循环能去处理别的请求，而不是整进程干等。
- **普通 `def` 路径操作会被 FastAPI 放进线程池执行**，所以里面写阻塞的同步代码不会卡住事件循环。
- **最危险的写法是在 `async def` 里调阻塞函数**，如 `time.sleep()`、同步 `requests.get()`、同步文件大读写——它会霸占事件循环，所有请求一起卡。
- **并发多个异步调用用 `asyncio.gather()`**：同时等多个工具/接口，总耗时约等于最慢的那个，而不是逐个相加。
- **判断口诀**：要 `await` 别的库就 `async def`；只有同步阻塞调用就 `def`；两者都不沾（纯计算小逻辑）随便，`def` 更简单。
- **CPU 密集计算 async 帮不上忙**：事件循环是单线程协作式，算得久照样堵；这类活要放线程池/进程池或后台任务。

## 1. 协程：调用了却不执行

协程是「能暂停的函数」。调用 `async def` 函数只拿到一张任务单（协程对象），函数体还没跑。

`await` 这张任务单，它才真正执行；执行到下一个 `await` 且对方没好时，它挂起，把执行权交还事件循环。

忘记 await 是新手第一坑：代码不报错（只有警告），结果还是个协程对象，返回给前端会序列化失败。

**问**：`async def` 函数直接调用会立即执行函数体吗？

<details><summary>看答案</summary>
不会，只返回协程对象；不 await 就永远不跑，还会报 never awaited 警告。
</details>

## 2. 事件循环：一条车道

事件循环是单线程调度器，同一时刻只跑一段 Python 代码。并发来自「等待时切换」，不是并行计算。

所以 async 适合 I/O 密集（网络、数据库、文件），不适合 CPU 密集——算得久照样堵。

<div class="code-annot" style="margin:0 0 18px"><div style="display:flex;align-items:center;gap:8px;margin:5px 0"><div style="width:92px;flex:none;font-size:13.5px;color:var(--muted);text-align:right">await 等待</div><div style="flex:1;display:flex;gap:3px"><div style="flex:2;background:#2563eb;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">请求A 处理</div><div style="flex:3;background:#16a34a;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">A 等数据库 → 先处理请求B</div><div style="flex:2;background:#2563eb;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">A 继续</div></div></div>
<div style="display:flex;align-items:center;gap:8px;margin:5px 0"><div style="width:92px;flex:none;font-size:13.5px;color:var(--muted);text-align:right">time.sleep</div><div style="flex:1;display:flex;gap:3px"><div style="flex:7;background:#dc2626;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">请求A sleep 5 秒，霸占事件循环</div></div></div>
<div style="display:flex;align-items:center;gap:8px;margin:5px 0"><div style="width:92px;flex:none;font-size:13.5px;color:var(--muted);text-align:right">请求B</div><div style="flex:1;display:flex;gap:3px"><div style="flex:7;background:#71717a;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">排队等…进不来</div></div></div></div>

**问**：在 `async def` 接口里写 `time.sleep(5)` 会怎样？

<details><summary>看答案</summary>
阻塞事件循环 5 秒，期间所有请求（包括 /health）都无响应；应改 `await asyncio.sleep(5)` 或把接口改普通 def。
</details>

## 3. def 与 async def 跑在哪

路径操作写 `async def`：FastAPI 直接在事件循环里 await 它，你负责保证里面不阻塞。

写普通 `def`：FastAPI（底层 Starlette）用线程池跑它，阻塞多久只占一个线程。依赖函数同理：async 依赖在事件循环跑，同步依赖进线程池。

Spring 对照：Spring MVC 默认一请求一线程（类似 def 进线程池）；WebFlux 是事件循环模型（类似 async def），阻塞调用同样是禁忌。

<div class="code-annot" style="margin:0 0 18px"><div style="display:flex;align-items:center;gap:8px;margin:5px 0"><div style="width:92px;flex:none;font-size:13.5px;color:var(--muted);text-align:right">async def</div><div style="flex:1;display:flex;gap:3px"><div style="flex:7;background:#2563eb;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">事件循环里跑，等待时让出</div></div></div>
<div style="display:flex;align-items:center;gap:8px;margin:5px 0"><div style="width:92px;flex:none;font-size:13.5px;color:var(--muted);text-align:right">普通 def</div><div style="flex:1;display:flex;gap:3px"><div style="flex:7;background:#9333ea;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">线程池里跑，阻塞只占一个线程</div></div></div>
<div style="display:flex;align-items:center;gap:8px;margin:5px 0"><div style="width:92px;flex:none;font-size:13.5px;color:var(--muted);text-align:right">事件循环</div><div style="flex:1;display:flex;gap:3px"><div style="flex:7;background:#71717a;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">不被普通 def 堵住，继续接请求</div></div></div></div>

**问**：接口里只有同步的数据库驱动调用，该用 def 还是 async def？

<details><summary>看答案</summary>
用普通 def，FastAPI 会把它放线程池，不堵事件循环。
</details>

## 4. gather：多个调用同时等

Agent 场景常要同时查多个工具或同时问多个模型：串行 await 三次各 1 秒就是 3 秒，gather 并发约 1 秒。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">async def</span> fake_llm(name: str, delay: float) -&gt; str:<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">await asyncio.sleep(delay)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;return f"{name} done"<br>
<br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">@app.get("/parallel")</span><br>
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">async def</span> parallel():<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #ec4899;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(236,72,153,.16);color:#ec4899">a, b</span> = <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">await</span> <span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">asyncio.gather(fake_llm("A", 0.2), fake_llm("B", 0.1))</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;return {"results": [a, b]}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">async def</b>：协程函数。调用只拿到任务单，不 await 不执行。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">await</b>：在这里等。等的时候让出事件循环，去处理别的请求。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">@app.get("/parallel")</b>：路由装饰器，约等于 Spring 的 @GetMapping("/parallel")。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">asyncio.gather(...)</b>：A、B 两个任务单同时交给事件循环，同时等。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #ec4899;border-radius:5px;margin-top:4px;background:rgba(236,72,153,.25)"></span><span><b style="color:#ec4899">a, b</b>：两个都完成才一起赋值。B 先好也要等 A，总耗时 0.2 秒。</span></div>
</div>
</div>

gather 里一个失败，默认立即抛异常、其余继续跑但结果被丢弃。想收集全部成败用 `return_exceptions=True`，再逐个判断是不是 Exception 实例。

并发不是越多越好：同时打 100 个外部接口可能触发对方限流，也可能耗尽连接池；生产里常用信号量 `asyncio.Semaphore` 限并发。

**问**：两个工具各等 1 秒，串行 await 和 gather 分别要多久？gather 里一个失败会怎样？

<details><summary>看答案</summary>
串行约 2 秒，gather 约 1 秒（取最慢的）。一个失败默认立即抛异常、其余结果被丢弃；要收集全部成败用 return_exceptions=True。
</details>

## 5. 阻塞代码混进 async 的补救

手头只有同步库时，用 `run_in_threadpool` 把同步函数丢进线程池再 await，事件循环不被堵。

```python
from fastapi.concurrency import run_in_threadpool
result = await run_in_threadpool(sync_tool, arg)  # 同步工具进线程池
```

反过来，在普通 def 里想调异步函数很别扭（要自己起事件循环），所以接口签名一旦涉及异步库，整条调用链最好都 async 化。

同步 httpx 客户端 `httpx.get` 是阻塞的；异步版是 `httpx.AsyncClient` + `await client.get(...)`，接 LLM 时认准后者。

**问**：async 接口里必须调一个同步工具函数，怎么办？

<details><summary>看答案</summary>
用 run_in_threadpool 把它丢进线程池再 await，别直接调，否则霸占事件循环。
</details>

## 6. 完整示例与项目对照

运行 `examples/stage1/00_async.py`，它用 TestClient 自测并打印结果，核心片段就是上面第 4 段的图。

`asyncio.create_task(coro)` 把协程包装成 Task 交给事件循环后台跑；`await task` 取结果。`gather` 本质是批量建 Task 并等全部完成。

项目对照：

- agent-starter 现在的 `/agent` 是普通 `def`，因为 mock_llm 和工具都是同步函数，这样写没问题。
- 第 2 周接真实 LLM 时，httpx 异步客户端的调用要 `await`，那时 `/agent` 必须改成 `async def`。
- 若某个工具是同步阻塞的（如本地计算器还好、同步读大文件不好），在 async 接口里要用 `run_in_threadpool` 包一层，别直接调。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

**问**：agent-starter 现在的 /agent 为什么写普通 def 没问题？什么时候必须改 async def？

<details><summary>看答案</summary>
因为 mock_llm 和工具都是同步函数，普通 def 进线程池不堵事件循环；接真实 LLM 用 httpx 异步客户端、需要 await 时必须改 async def。
</details>

## 7. 常见坑

- 在 async def 里用 time.sleep / requests / 同步 open 读大文件，堵死事件循环。
- 调用协程函数忘记 await，拿到协程对象还以为是结果。
- 以为 async 能加速 CPU 计算——单线程协作式，算多久堵多久。
- gather 里一个失败就全盘抛异常，没处理部分成功场景。
- 为了「显得高级」把纯同步逻辑全改 async，反而引入阻塞混用风险。

## 总结

一句话：**async 解决「等」，不解决「算」**。

- 要 await 别的库 → `async def`，等待时让出事件循环。
- 只有同步阻塞调用 → 普通 `def`，进线程池。
- async 里混同步库 → `run_in_threadpool` 包一层。
- 多个异步调用同时等 → `gather`，总耗时取最慢的。

## 本章自检

- [ ] 能解释协程为什么调用了却不执行
- [ ] 能说清 def 路径操作在线程池、async def 在事件循环
- [ ] 能在 async 接口里正确并发两个调用并处理失败
- [ ] 看到阻塞调用能判断该改 def、换异步库还是 run_in_threadpool
