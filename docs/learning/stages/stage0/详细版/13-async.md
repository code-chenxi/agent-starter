# 阶段 0-13 01-学习版：async/await 与事件循环（清单 0.8）

02-复习版见 `../提炼版/13-async.md`。配套代码：`examples/stage0/13_async.py`。讲解与例子均为自写。

## 问题：等待浪费

调模型 API 一次等 2 秒，同步写法这 2 秒程序什么都不干。十个请求排队就是 20 秒。async 的思路：**等待时让出执行权**，单线程里轮流推进多个任务，总时间接近最慢的那个。前提是任务大部分时间在等（网络、磁盘），不是在算。

## 基本写法

```python
import asyncio

async def fetch(name, delay):
    print(f"{name} 开始")
    await asyncio.sleep(delay)     # 模拟等待，让出执行权
    print(f"{name} 完成")
    return name

async def main():
    results = await asyncio.gather(fetch("a", 1), fetch("b", 1))
    print(results)

asyncio.run(main())
```

`async def` 定义协程函数，**调用只得到协程对象不执行**。`await` 等协程完成，等待期间事件循环去跑其他任务。`asyncio.run` 启动事件循环，是入口，只在最外层调用一次。`gather` 并发跑多个并按顺序收集结果，两个各等 1 秒总共约 1 秒。

## 任务与取消

`asyncio.create_task(coro)` 把协程排进事件循环后台跑，之后再 await 拿结果，适合先启动长任务、做别的事、再收结果。任务可以 `task.cancel()` 取消，被取消处抛 CancelledError，要清理就 try/finally。`asyncio.wait_for(coro, timeout)` 给等待设超时，调外部 API 必备。

## 最大的坑：阻塞调用

```python
async def bad():
    time.sleep(2)        # 阻塞整个事件循环，所有任务卡 2 秒
```

async 代码里混入同步阻塞（time.sleep、同步 requests、大文件同步读、重计算），事件循环被独占，并发全废。对应替换：`asyncio.sleep`、httpx AsyncClient、aiofiles；实在躲不开的同步代码用 `asyncio.to_thread()` 扔到线程里跑。CPU 密集任务 async 无效，用多进程。

## 和线程的区别

线程是操作系统调度、真并行但有切换成本和锁问题；async 是单线程协作式，在 await 点主动让出，没有竞态但一个阻塞全完蛋。IO 密集选 async，CPU 密集选多进程，这是分工。

## 项目对照

FastAPI 路由写 `async def`，里面 await 模型 API，等待期间服务其他请求。流式输出用 async 生成器逐 token yield。后面接真实模型时超时、重试、并发限流都在这层。

## 本章自检

1. 协程对象不 await 会怎样？
2. gather 和顺序 await 三个任务时间差在哪？
3. async 里调同步 requests 有什么后果？怎么改？
4. 什么任务 async 帮不上忙？

<details><summary>答案</summary>

1. 不执行，还会报警告。
2. gather 并发等待约等于最慢一个，顺序 await 是三者相加。
3. 阻塞事件循环全卡住；换异步客户端或 to_thread。
4. CPU 密集计算，要多进程。

</details>
