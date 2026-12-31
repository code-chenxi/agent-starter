# Python Async Programming in Detail: Starting from async def root()

- Date compiled: 2026-12-07
- Applicable environment: Windows, uv, ai-lab, Python 3.13, FastAPI
- Learning objectives: Understand `async def`, `await`, coroutines, and concurrency, and know how to choose between synchronous and asynchronous styles in FastAPI.

## 1. Why Async Is Needed

When calling model APIs, accessing databases, or sending HTTP requests, programs often need to wait for external services to return. Async allows the program to handle other ready tasks while waiting.

For example, two independent requests each wait about 1 second: sequential execution usually takes about 2 seconds; concurrent waiting usually takes about 1 second plus scheduling overhead. Actual time is determined by service response, resource limits, and the runtime environment.

Async mainly improves the processing efficiency of waiting-type tasks; it does not automatically speed up large amounts of pure Python computation. When computation needs to run simultaneously, multiprocessing or other compute approaches should be considered separately.

## 2. What async def Defines

The endpoint in the project's `02-code/ai-lab/main.py` is:

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
async def root():
    return {"message": "Hello World"}
```

Here `root` is a coroutine function. Calling `root()` gives a coroutine object; the call itself does not make the function body execute; it needs to be awaited, or handed to the event loop for scheduling. FastAPI is responsible for scheduling the handler function corresponding to a request.

| Form | Meaning |
| --- | --- |
| `root` | The coroutine function itself |
| `root()` | Creates a coroutine object |
| `await root()` | In an async context, waits for the coroutine to execute and obtains the result |

An `async def` function without `yield` is the coroutine function discussed here; async generators are another topic for later.

## 3. How to Understand await

`await` waits for an awaitable object. While the wait has not completed, the current task can suspend, letting the event loop run other tasks; if the result is already ready, a task switch does not necessarily happen.

The following is a complete example that can be run on its own:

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

Output:

```text
开始等待
等待结束
Hello World
```

`asyncio.sleep(1)` is used to simulate an async wait. `await` does not automatically create a new thread, and it cannot be placed arbitrarily in front of a string, an integer, or a non-awaitable object returned by an ordinary function.

Save the complete practice code as `async_demo.py` in the project, and run it in the `ai-lab` directory:

```powershell
uv run python async_demo.py
```

These notes provide practice code and will not automatically replace the project's `main.py`.

## 4. The Differences Between Coroutines, Tasks, and the Event Loop

| Name | Role |
| --- | --- |
| Coroutine function | Defines the async execution flow discussed here using `async def` |
| Coroutine object | The object obtained after calling a coroutine function; needs to be awaited or scheduled |
| Task | Wraps and schedules a coroutine, tracking its result, exceptions, and cancellation state |
| Event loop | Arranges for tasks to continue executing at moments such as task suspension and I/O readiness |
| Concurrency | The execution processes of multiple tasks advance interleaved in time |
| Parallelism | Multiple tasks actually execute at the same moment, e.g. multiple processes executing computation |

In one event loop in the same thread, only one task's Python code executes at any given moment. Tasks yield the execution opportunity at suspendable wait points, allowing other tasks to continue.

## 5. Consecutive await vs. Concurrent Waiting

Waiting for A to complete first, then waiting for B, is still sequential execution. To overlap the waiting time of two independent tasks, you can use `asyncio.gather()`.

The following is a complete comparison example that can be run on its own:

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

The sequential part first prints A's start and completion, then B's start and completion. In the concurrent part you will first see both tasks start, then complete one after another. The results of both approaches are `['A', 'B']`, and the concurrent result list is ordered by the order of the passed-in arguments, not by completion order.

The example usually shows sequential taking about 2 seconds and concurrent about 1 second. This is a demonstration of waiting overlap, not a performance guarantee for all async tasks. Only mutually independent operations are suitable for direct concurrency like this.

## 6. create_task: Schedule First, Then Wait

The following snippet reuses the `fetch` function from the previous section, placing it in an async `main`:

```python
async def main():
    task_a = asyncio.create_task(fetch("A"))
    task_b = asyncio.create_task(fetch("B"))
    print("两个任务已安排")
    results = await asyncio.gather(task_a, task_b)
    print(results)
```

`create_task()` schedules a coroutine as a task; after the current task yields the execution opportunity, the event loop can run them. Keep references to the tasks and wait for or handle their results, to avoid ignoring exceptions or cancellation.

Since Python 3.11, `asyncio.TaskGroup` is also provided: when exiting the task group it waits for the tasks in the group; when a task raises a non-cancellation exception, it cancels the other unfinished tasks and reports the exception after cleanup. It suits a group of tasks whose lifecycle needs unified management.

By default, `gather()` propagates the first exception it encounters to the caller awaiting it, but does not automatically cancel the remaining tasks because of it. In real business logic, you need to make clear whether to continue after a failure, cancel other tasks, or collect each task's exception.

## 7. time.sleep vs. asyncio.sleep

| Form | Behavior of the current thread |
| --- | --- |
| `time.sleep(1)` | Blocks the thread for about 1 second |
| `await asyncio.sleep(1)` | Suspends the current task, giving the event loop a chance to run other tasks |

Writing `time.sleep()` inside `async def` still blocks the thread executing it. Likewise, synchronous network requests and synchronous database access do not automatically become async operations just because `async def` is wrapped around them.

When calling an async library, use the async API the library provides and `await` as required; when calling a synchronous library, choose an appropriate thread or synchronous-interface arrangement.

## 8. What to Do with Existing Blocking I/O: to_thread

If you temporarily must use a synchronous blocking I/O function, you can hand it to a thread via `asyncio.to_thread()`, letting the event loop continue handling other tasks.

The following is a complete example that can be run on its own:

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

The output is `读取完成`. Here sleep simulates blocking I/O; the function itself is still a synchronous function.

`to_thread()` is generally suitable for blocking I/O; it is not a speedup solution for ordinary pure-Python CPU-intensive tasks. Cancelling the coroutine waiting for a thread result also does not automatically immediately terminate a function that has already started in the thread.

## 9. In FastAPI, Write def or async def?

| Main operation inside the endpoint | Common choice |
| --- | --- |
| Using a model client, HTTP client, or database driver that supports `await` | `async def`, awaiting async calls as the library requires |
| Using a blocking I/O library that can only be called synchronously | An ordinary `def` path operation function, or an appropriate thread arrangement in an async endpoint |
| Directly returning simple data like the current `root` | Both `def` and `async def` work; the current code can keep using `async def` |
| Large amounts of pure Python computation | Design the compute execution approach separately, avoiding occupying the event loop for a long time |

When FastAPI calls an ordinary `def` path operation function, it runs it in a thread pool; async path operation functions run in the async execution flow. This rule also applies to synchronous dependency functions called by the framework.

**Ordinary helper functions do not automatically get thread-pool treatment.** If you directly call a synchronous blocking helper function in an async endpoint, it still blocks the current thread; you need to explicitly adjust the calling approach, e.g. using `await asyncio.to_thread(...)`.

The current `root()` having no `await` is also legal, because it only does a small amount of computation and returns data, with no need to artificially add a wait.

A standalone script can use `asyncio.run(main())` to start the top-level async flow. FastAPI async endpoints already run inside an event loop; when calling another coroutine you should `await` directly and not call `asyncio.run()` again.

## 10. Timeouts and Cancellation

External services may not return for a long time, so reasonable timeouts need to be set. Since Python 3.11, `asyncio.timeout()` can be used. The following is a complete demonstration that can be run on its own:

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

The output is `等待超时`. When actually calling a model or database, choose the timeout duration according to business requirements and configure the corresponding client's timeout.

Timeouts interrupt async waits through the cancellation mechanism; use `try/finally` or async context managers to clean up resources. After catching `asyncio.CancelledError` and doing necessary cleanup, you should usually re-raise it so the upper layer knows the task has been cancelled.

The timeout mechanism depends on the event loop getting a chance to run; it cannot reliably and promptly interrupt a synchronous blocking function or long computation in the event loop thread, nor does it automatically stop a thread function that is already running.

## 11. Common Misconceptions

| Misconception | Correct understanding |
| --- | --- |
| Adding `async` automatically makes it faster | Whether waits can overlap, whether the library supports async, and resource limits are the key |
| Every `await` creates a new thread | `await` expresses a waiting relationship; it does not automatically create threads |
| Two consecutive `await`s run simultaneously | The next one starts only after the previous completes; concurrency must be explicitly scheduled |
| Ordinary code cannot be written inside `async def` | It can, but synchronous blocking code blocks the current thread |
| Calling a coroutine function executes it | You only get a coroutine object; it needs to be awaited or scheduled |
| After a request times out, the thread definitely stops | A thread function that has started does not necessarily stop; an independent stopping mechanism is needed |
| In FastAPI, any ordinary function automatically runs in a thread pool | Synchronous path operations and dependencies called by the framework have this arrangement; directly called helper functions do not |

## 12. Official Materials and Related Notes

The following are official references; this document is a study explanation written in combination with the local project, consulted on 2026-12-07.

- [Python 3.13 official: Coroutines and Tasks](https://docs.python.org/zh-cn/3.13/library/asyncio-task.html)
- [Python 3.13 official: asyncio runner](https://docs.python.org/zh-cn/3.13/library/asyncio-runner.html)
- [FastAPI official: Concurrency async / await](https://fastapi.tiangolo.com/zh/async/)
- [Local: 06-Python Decorators in Detail](06-Python装饰器详解.en.md)
- [Local: 04-FastAPI Application Entrypoint Configuration in Detail](04-FastAPI应用入口配置-entrypoint详解.en.md)
- [Local: FastAPI First Steps and ai-lab Local Hands-On](10-FastAPI官方教程练习截图.en.md)
