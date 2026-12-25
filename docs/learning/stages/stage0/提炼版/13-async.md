# 阶段 0-13：async/await 与事件循环（清单 0.8）

02-复习版。01-学习版见 `../详细版/13-async.md`。配套代码：`examples/stage0/13_async.py`。

- **async 解决等待**：网络、文件、模型调用大部分时间在等，等待时让出执行权去做别的，单线程并发。
- `async def` 定义协程函数，调用得到协程对象不执行；`await` 等它完成，等待期间事件循环跑其他任务。
- `asyncio.run(main())` 启动事件循环跑主协程，是程序入口。
- `asyncio.gather(a(), b())` 并发跑多个协程，总时间约等于最慢的那个。
- `asyncio.create_task()` 把协程变成后台任务，先启动后 await。
- **async 里别用阻塞调用**：`time.sleep`、同步 requests 会卡住整个事件循环，要用 `asyncio.sleep` 和异步库（httpx AsyncClient）。
- CPU 密集任务 async 帮不上忙，要多进程。
- 项目对照：FastAPI 路由 `async def`，调模型 API 时 await，等待期间服务其他请求。

## 自测题

1. 调用 async 函数会执行吗？
2. gather 三个各等 1 秒的任务总共多久？
3. async 里为什么不能 time.sleep？

<details><summary>答案</summary>

1. 不会，返回协程对象，要 await 或交给事件循环。
2. 约 1 秒，并发等待。
3. 阻塞整个事件循环，其他任务全卡住。

</details>
