# 阶段0 Python 学习 · 13：async/await 与事件循环（清单 0.8）

参考：《流畅的 Python》asyncio 对应主题的脉络。配套代码：`python-lab/13-async/main.py`。讲解与例子均为原创表述，不照抄原书。

## 本节目标

- 用事件循环模型解释 async 为什么能单线程并发等待。
- 分清协程对象、任务（Task）、`await` 三者的关系。
- 会用 `create_task`、`gather` 并发，用 `wait_for` 设超时。
- 识别阻塞调用这个最大坑，知道替换方案。
- 认识 `async for` / `async with` 的用途（预览）。

## 问题：等待浪费

调模型 API 一次等 2 秒，同步写法这 2 秒程序什么都不干。十个请求排队就是 20 秒。async 的思路：**等待时让出执行权**，单线程里轮流推进多个任务，总时间接近最慢的那个。前提是任务大部分时间在等（网络、磁盘），不是在算。

## 事件循环模型

把事件循环想成一个单线程调度员，手里有一张任务清单，循环做三件事：挑一个「可以往前跑」的任务跑一段；任务跑到 `await` 且要等的东西还没好，就把它挂起、记下「等什么」；等的东西就绪了（网络数据到了、定时器到期），把任务放回可运行队列。所有任务轮流推进，但**同一时刻只有一个在真正执行代码**——并发是交错推进，不是并行计算。

这个模型推出两条重要结论：

- 任务之间只在 `await` 点切换，所以 await 之间的代码是原子的，不用担心被别的任务插进来改数据——但跨 await 的状态就可能被改，检查后 await、回来再用要小心。
- 任何一段代码长时间不 await（死循环、重计算、同步阻塞），调度员就被独占，其他任务全部饿死。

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

`async def` 定义协程函数，**调用只得到协程对象不执行**（和生成器函数一个脾气）。`await` 等协程完成，等待期间事件循环去跑其他任务。`asyncio.run` 创建事件循环、跑完主协程、关闭循环，是入口，只在最外层调用一次。`gather` 并发跑多个并按**传入顺序**收集结果（不是完成顺序），两个各等 1 秒总共约 1 秒。

## 任务：create_task 与 gather

协程对象本身不会自己跑，要么被 await（当前任务等它），要么包装成**任务（Task）**交给事件循环调度：

```python
async def main():
    task = asyncio.create_task(fetch("长任务", 2))  # 立刻排进循环后台跑
    await fetch("短任务", 0.5)                       # 与长任务并发推进
    result = await task                              # 再收长任务结果
```

`create_task` 适合「先启动、做别的事、再收结果」。注意：任务的异常要等你 await 它时才抛出；造了任务却不 await，异常可能被吞到只剩一条警告，任务对象被垃圾回收还可能中途取消——**任务要留引用、要收尾**。

`gather` 是批量版：把多个协程一起并发、一起收结果。默认任一任务抛异常，gather 立刻把异常抛给调用方（其余任务仍在后台跑）；传 `return_exceptions=True` 则把异常也当结果收集，适合「全部跑完、逐个看成败」的批处理。Python 3.11+ 还有 `asyncio.TaskGroup`，结构化地管理一组任务、任一失败自动取消其余，先认识名字即可。

## 超时与取消

`asyncio.wait_for(coro, timeout)` 给等待设超时，调外部 API 必备：

```python
try:
    result = await asyncio.wait_for(fetch("slow", 5), timeout=1)
except TimeoutError:      # 3.11+ 起 asyncio.TimeoutError 就是它
    print("超时了")
```

超时本质是取消：wait_for 到点后取消内部任务并抛 TimeoutError。任务可以 `task.cancel()` 主动取消，被取消处抛 `CancelledError`；要清理就在协程里 try/finally（或 except CancelledError 清理后**重新抛出**，不要吞掉，否则取消语义被破坏）。3.11+ 也可用 `async with asyncio.timeout(1):` 包一段代码设超时，效果相同。

## 最大的坑：阻塞调用

```python
async def bad():
    time.sleep(2)        # 阻塞整个事件循环，所有任务卡 2 秒
```

async 代码里混入同步阻塞（time.sleep、同步 requests、大文件同步读、重计算），事件循环被独占，并发全废。对应替换：`asyncio.sleep`、httpx AsyncClient、aiofiles；实在躲不开的同步代码用 `asyncio.to_thread()` 扔到线程里跑，等待期间循环照常调度。CPU 密集任务 async 无效，用多进程。

## async for / async with 预览

协议都有异步版：`async with` 对应 `__aenter__`/`__aexit__`，进入退出本身可能要等待（如异步 HTTP 客户端建连）；`async for` 对应异步迭代器，每取一个元素都可能 await（如流式响应逐块到达）：

```python
async def token_stream():
    for tok in ["你", "好", "！"]:
        await asyncio.sleep(0.1)   # 模拟逐个到达
        yield tok                  # async 生成器

async for tok in token_stream():
    print(tok, end="")
```

记住形态即可，写流式接口时就会用到。

## 和线程的区别

线程是操作系统调度、真并行但有切换成本和锁问题；async 是单线程协作式，在 await 点主动让出，没有竞态但一个阻塞全完蛋。IO 密集选 async，CPU 密集选多进程，这是分工。

## 动手练习

打开 `python-lab/13-async/main.py`，先跑一遍，再改：

1. 把 gather 改成逐个顺序 await 三个 fetch，打印总耗时对比（约 0.9s vs 0.3s）。
2. 在 gather 里让一个任务抛异常，分别在默认与 `return_exceptions=True` 下看结果列表长什么样。
3. 把某个 `asyncio.sleep` 换成 `time.sleep`，观察其他任务的「开始」打印是不是被推迟了。
4. 用 create_task 启动长任务、同时跑短任务，调整 await task 的位置，观察打印交错顺序。

## 常见坑

- **协程没 await**：只造了协程对象没跑，程序结束报 `coroutine was never awaited` 警告。看到这条警告就找漏掉的 await。
- **阻塞事件循环**：time.sleep、同步 HTTP、重计算混进 async，全场卡住（见上）。
- **create_task 不留引用不收尾**：异常被吞、任务可能被回收取消。存好引用并 await。
- **在已有事件循环里再 asyncio.run**：如在 Jupyter 或 FastAPI 路由里调用会报错；循环已在跑就直接 await。
- **跨 await 的状态假设**：await 前检查的条件，回来时可能已被别的任务改变，关键状态 await 后重新确认。
- **吞 CancelledError**：清理后必须重抛，否则超时/取消机制失效。

## 项目对照

FastAPI 路由写 `async def`，里面 await 模型 API，等待期间服务其他请求。流式输出用 async 生成器逐 token yield。后面接真实模型时超时（wait_for）、重试、并发限流都在这层。

## 小结

事件循环是单线程调度员：任务跑到 await 就挂起让出，就绪再继续，所以 IO 等待能交错并发、阻塞代码会饿死全场。协程对象要 await 或 create_task 才跑；gather 批量并发按序收结果；wait_for 超时靠取消实现；同步阻塞用异步替换或 to_thread。async for/with 是迭代与上下文协议的异步版。

## 本章自检

1. 协程对象不 await 会怎样？
2. gather 和顺序 await 三个任务时间差在哪？gather 结果顺序按什么？
3. async 里调同步 requests 有什么后果？怎么改？
4. 什么任务 async 帮不上忙？
5. create_task 造的任务为什么要留引用并 await？

<details><summary>答案</summary>

1. 不执行，还会报警告。
2. gather 并发等待约等于最慢一个，顺序 await 是三者相加；结果按传入顺序。
3. 阻塞事件循环全卡住；换异步客户端或 to_thread。
4. CPU 密集计算，要多进程。
5. 不收尾异常会被吞，任务对象被回收还可能中途取消。

</details>
