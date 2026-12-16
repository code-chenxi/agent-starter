# Python 异步编程详解：从 async def root() 开始

- 整理日期：2026-12-07
- 适用环境：Windows、uv、ai-lab、Python 3.13、FastAPI
- 学习目标：理解 `async def`、`await`、协程与并发，知道在 FastAPI 中如何选择同步和异步写法。

## 一、为什么需要异步

调用模型 API、访问数据库、发送 HTTP 请求时，程序经常需要等待外部服务返回。异步允许程序在等待期间处理其他已经准备好的任务。

例如，两次互不依赖的请求各等待约 1 秒：顺序执行通常约 2 秒；并发等待通常约 1 秒加上调度开销。实际耗时由服务响应、资源限制和运行环境决定。

异步主要改善等待型任务的处理效率，不会自动加速大量纯 Python 计算。需要同时执行计算时，应另行考虑多进程或其他计算方案。

## 二、async def 定义了什么

项目 `02-code/ai-lab/main.py` 中的接口是：

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
async def root():
    return {"message": "Hello World"}
```

这里 `root` 是协程函数。调用 `root()` 得到协程对象，直接调用本身不会让函数体执行；需要等待它，或者交给事件循环调度。FastAPI 会负责调度请求对应的处理函数。

| 写法 | 含义 |
| --- | --- |
| `root` | 协程函数本身 |
| `root()` | 创建一个协程对象 |
| `await root()` | 在异步上下文中等待协程执行并取得结果 |

没有 `yield` 的 `async def` 函数属于这里讨论的协程函数；异步生成器是后续的另一个知识点。

## 三、await 怎么理解

`await` 等待一个可等待对象。等待尚未完成时，当前任务可以挂起，让事件循环运行其他任务；如果结果已经就绪，则不一定发生任务切换。

下面是可单独运行的完整示例：

```python
import asyncio


async def hello():
    print("开始等待")
    await asyncio.sleep(1)
    print("等待结束")
    return "Hello World"


async def main():
    result = await hello()
    print(result)


asyncio.run(main())
```

输出：

```text
开始等待
等待结束
Hello World
```

`asyncio.sleep(1)` 用来模拟异步等待。`await` 不会自动创建新线程，也不能随意用在字符串、整数或普通函数返回的非可等待对象前面。

把完整练习代码保存为项目中的 `async_demo.py`，在 `ai-lab` 目录执行：

```powershell
uv run python async_demo.py
```

本笔记提供练习代码，不会自动替换项目的 `main.py`。

## 四、协程、Task、事件循环有什么区别

| 名称 | 作用 |
| --- | --- |
| 协程函数 | 使用 `async def` 定义这里的异步执行流程 |
| 协程对象 | 调用协程函数后得到的对象，需要等待或调度 |
| Task | 包装并调度协程，跟踪结果、异常和取消状态 |
| 事件循环 | 在任务挂起、I/O 就绪等时机安排任务继续执行 |
| 并发 | 多个任务的执行过程在时间上交错推进 |
| 并行 | 多个任务在同一时刻实际执行，例如多个进程执行计算 |

在同一线程中的一个事件循环里，同一时刻只执行一个任务的 Python 代码。任务在可挂起的等待处让出执行机会，其他任务才能继续。

## 五、连续 await 与并发等待

先等待 A 完成，再等待 B，仍然是顺序执行。要重叠两个独立任务的等待时间，可以使用 `asyncio.gather()`。

下面是可单独运行的完整对比示例：

```python
import asyncio
from time import perf_counter


async def fetch(name):
    print(f"开始 {name}")
    await asyncio.sleep(1)
    print(f"完成 {name}")
    return name


async def main():
    start = perf_counter()
    first = await fetch("A")
    second = await fetch("B")
    print("顺序结果：", [first, second])
    print(f"顺序耗时：{perf_counter() - start:.2f} 秒")

    start = perf_counter()
    results = await asyncio.gather(fetch("A"), fetch("B"))
    print("并发结果：", results)
    print(f"并发耗时：{perf_counter() - start:.2f} 秒")


asyncio.run(main())
```

顺序部分先打印 A 的开始和完成，再打印 B 的开始和完成。并发部分会先看到两个任务都开始，然后陆续完成。两种方式的结果均为 `['A', 'B']`，并发的结果列表按传入参数的顺序排列，不按完成顺序排列。

示例通常显示顺序约 2 秒、并发约 1 秒。这是等待重叠的演示，不是所有异步任务的性能保证。只有相互独立的操作才适合直接这样并发。

## 六、create_task：先安排，再等待

下面片段沿用上一节的 `fetch` 函数，将它放进异步 `main` 中：

```python
async def main():
    task_a = asyncio.create_task(fetch("A"))
    task_b = asyncio.create_task(fetch("B"))
    print("两个任务已安排")
    results = await asyncio.gather(task_a, task_b)
    print(results)
```

`create_task()` 把协程安排为任务；当前任务让出执行机会后，事件循环可以运行它们。保存任务引用，并等待或处理它们的结果，避免忽略异常或取消。

Python 3.11 起还提供 `asyncio.TaskGroup`：退出任务组时会等待组内任务；某个任务发生非取消异常时，会取消其他未完成任务，并在清理后报告异常。它适合需要统一管理生命周期的一组任务。

`gather()` 默认遇到首个异常会把异常传给等待它的调用方，但不会因此自动取消其余任务。实际业务需要明确失败后是否继续、取消其他任务，或收集各任务的异常。

## 七、time.sleep 与 asyncio.sleep

| 写法 | 当前线程的行为 |
| --- | --- |
| `time.sleep(1)` | 阻塞线程约 1 秒 |
| `await asyncio.sleep(1)` | 挂起当前任务，让事件循环有机会运行其他任务 |

在 `async def` 里面写 `time.sleep()`，仍然会阻塞执行它的线程。同理，同步网络请求、同步数据库访问不会因为外面加了 `async def` 就自动变成异步操作。

调用异步库时，应使用库提供的异步 API 并按要求 `await`；调用同步库时，应选择合适的线程或同步接口安排方式。

## 八、已有阻塞 I/O 怎么办：to_thread

如果暂时必须使用一个同步阻塞 I/O 函数，可以通过 `asyncio.to_thread()` 将它交给线程执行，让事件循环继续处理其他任务。

下面是可单独运行的完整示例：

```python
import asyncio
import time


def blocking_read():
    time.sleep(1)
    return "读取完成"


async def main():
    result = await asyncio.to_thread(blocking_read)
    print(result)


asyncio.run(main())
```

输出为 `读取完成`。这里用睡眠模拟阻塞 I/O；函数本身仍然是同步函数。

`to_thread()` 通常适用于阻塞 I/O，不是一般纯 Python CPU 密集任务的加速方案。取消等待线程结果的协程，也不会自动立即终止线程中已经开始的函数。

## 九、FastAPI 中该写 def 还是 async def

| 接口内部的主要操作 | 常见选择 |
| --- | --- |
| 使用支持 `await` 的模型客户端、HTTP 客户端或数据库驱动 | `async def`，按库要求等待异步调用 |
| 使用只能同步调用的阻塞 I/O 库 | 普通 `def` 路径操作函数，或在异步接口中使用合适的线程安排方式 |
| 像当前 `root` 一样直接返回简单数据 | `def` 和 `async def` 都能实现；当前代码可继续使用 `async def` |
| 大量纯 Python 计算 | 另行设计计算执行方式，避免长时间占用事件循环 |

FastAPI 调用普通 `def` 路径操作函数时，会在线程池中运行它；异步路径操作函数在异步执行流程中运行。这条规则也适用于框架调用的同步依赖函数。

**普通辅助函数不会自动获得线程池处理。** 如果你在异步接口中直接调用一个同步阻塞辅助函数，它仍会阻塞当前线程；需要显式调整调用方式，例如使用 `await asyncio.to_thread(...)`。

当前 `root()` 没有 `await` 也合法，因为它只做少量计算并返回数据，不需要人为添加一次等待。

独立脚本可用 `asyncio.run(main())` 启动顶层异步流程。FastAPI 异步接口已经运行在事件循环里，调用另一个协程时应直接 `await`，不要再次调用 `asyncio.run()`。

## 十、超时和取消

外部服务可能长时间没有返回，需要设置合理的超时。Python 3.11 起可使用 `asyncio.timeout()`。下面是可单独运行的完整演示：

```python
import asyncio


async def main():
    try:
        async with asyncio.timeout(0.1):
            await asyncio.sleep(1)
    except TimeoutError:
        print("等待超时")


asyncio.run(main())
```

输出为 `等待超时`。实际调用模型或数据库时，根据业务要求选择超时时间，并配置对应客户端的超时。

超时通过取消机制中断异步等待，应使用 `try/finally` 或异步上下文管理器清理资源。捕获 `asyncio.CancelledError` 做必要清理后，通常应继续抛出，让上层知道任务已被取消。

超时机制依赖事件循环获得运行机会，不能可靠地及时打断事件循环线程中的同步阻塞函数或长时间计算，也不会自动停止已运行的线程函数。

## 十一、常见误解

| 误解 | 正确理解 |
| --- | --- |
| 加了 `async` 就会自动更快 | 等待能否重叠、库是否支持异步以及资源限制才是关键 |
| 每次 `await` 都新建线程 | `await` 表达等待关系，不自动创建线程 |
| 两次连续 `await` 就是同时运行 | 前一个完成后才开始下一个；需要明确调度并发 |
| `async def` 里面不能写普通代码 | 可以，但同步阻塞代码会阻塞当前线程 |
| 调用协程函数就能执行它 | 只得到协程对象，需要等待或调度 |
| 请求超时后线程一定停止 | 已开始的线程函数不一定停止，需要独立的停止机制 |
| FastAPI 里任何普通函数都自动在线程池运行 | 框架调用的同步路径操作和依赖有此安排，直接调用的辅助函数没有 |

## 十二、官方资料与关联笔记

以下为官方参考资料；本文为结合本机项目编写的学习说明，查阅日期为 2026-12-07。

- [Python 3.13 官方：协程与任务](https://docs.python.org/zh-cn/3.13/library/asyncio-task.html)
- [Python 3.13 官方：asyncio 运行器](https://docs.python.org/zh-cn/3.13/library/asyncio-runner.html)
- [FastAPI 官方：并发 async / await](https://fastapi.tiangolo.com/zh/async/)
- [本地：06-Python 装饰器详解](06-Python装饰器详解-20261207.md)
- [本地：04-FastAPI 应用入口配置详解](04-FastAPI入口配置-entrypoint详解-20261207.md)
- [本地：FastAPI 第一步与 ai-lab 本机实操](../01-guides/02-FastAPI官方教程-第一步-ai-lab实操版.md)
