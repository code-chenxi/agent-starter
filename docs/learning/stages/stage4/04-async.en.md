# 04 async/await and the Event Loop

Reference: the outline of the corresponding asyncio topic in *Fluent Python*. Companion code: `companion-lab/04-async/main.py`. The explanation and examples are originally worded, not copied from the book.

## Lesson goals

- Use the event loop model to explain why async can wait concurrently on a single thread.
- Distinguish coroutine objects, tasks (Task), and `await`.
- Use `create_task` and `gather` for concurrency, and `wait_for` for timeouts.
- Recognize blocking calls as the biggest pitfall and know the replacements.
- Know what `async for` / `async with` are for (preview).

## The problem: wasted waiting

One model API call waits 2 seconds, and with synchronous code the program does nothing during those 2 seconds. Ten queued requests make 20 seconds. The async idea: **yield control while waiting**, advancing multiple tasks in turn on a single thread so total time approaches that of the slowest one. The premise is that tasks spend most of their time waiting (network, disk), not computing.

## The event loop model

Picture the event loop as a single-threaded dispatcher holding a task list, looping over three things: pick a task that "can move forward" and run it for a stretch; when a task reaches an `await` and what it waits for is not ready, suspend it and note "waiting for what"; when the awaited thing becomes ready (network data arrived, a timer expired), put the task back in the runnable queue. All tasks advance in turn, but **only one is truly executing code at any moment** — concurrency is interleaved progress, not parallel computation.

This model yields two important conclusions:

- Tasks switch only at `await` points, so code between awaits is atomic — no need to worry about another task cutting in and changing data — but state across an await may change, so be careful when you check, await, then use.
- Any stretch of code that goes long without awaiting (infinite loop, heavy computation, synchronous blocking) monopolizes the dispatcher and starves every other task.

## Basic form

```python
import asyncio

async def fetch(name, delay):
    print(f"{name} 开始")
    await asyncio.sleep(delay)     # simulate waiting; yield control
    print(f"{name} 完成")
    return name

async def main():
    results = await asyncio.gather(fetch("a", 1), fetch("b", 1))
    print(results)

asyncio.run(main())
```

`async def` defines a coroutine function; **calling it only produces a coroutine object and does not execute** (same temperament as generator functions). `await` waits for a coroutine to finish, and while waiting the event loop runs other tasks. `asyncio.run` creates the event loop, runs the main coroutine to completion, and closes the loop; it is the entry point, called once at the outermost level. `gather` runs several concurrently and collects results in **the order passed in** (not completion order); two 1-second waits take about 1 second total.

## Tasks: create_task and gather

A coroutine object does not run by itself; either it is awaited (the current task waits for it) or wrapped into a **Task** handed to the event loop for scheduling:

```python
async def main():
    task = asyncio.create_task(fetch("长任务", 2))  # queued into the loop immediately, runs in background
    await fetch("短任务", 0.5)                       # advances concurrently with the long task
    result = await task                              # then collect the long task's result
```

`create_task` suits "start it first, do other things, collect the result later". Note: a task's exception is raised only when you await it; create a task without awaiting it and the exception may be swallowed down to a mere warning, and garbage collection of the task object may even cancel it midway — **keep a reference to tasks and see them through**.

`gather` is the batch version: run several coroutines concurrently and collect results together. By default, if any task raises, gather immediately raises to the caller (the remaining tasks keep running in the background); pass `return_exceptions=True` to collect exceptions as results too, suited to "run everything, then inspect success/failure one by one" batch processing. Python 3.11+ also has `asyncio.TaskGroup`, which manages a group of tasks structurally and auto-cancels the rest if any fails; just recognize the name for now.

## Timeouts and cancellation

`asyncio.wait_for(coro, timeout)` puts a timeout on waiting — essential when calling external APIs:

```python
try:
    result = await asyncio.wait_for(fetch("slow", 5), timeout=1)
except TimeoutError:      # from 3.11+, asyncio.TimeoutError is this
    print("超时了")
```

A timeout is essentially cancellation: when time is up, wait_for cancels the inner task and raises TimeoutError. A task can be cancelled actively with `task.cancel()`, raising `CancelledError` at the cancellation point; to clean up, use try/finally in the coroutine (or except CancelledError, clean up, then **re-raise** — do not swallow it, or cancellation semantics break). On 3.11+ you can also wrap a stretch of code with `async with asyncio.timeout(1):` for the same effect.

## The biggest pitfall: blocking calls

```python
async def bad():
    time.sleep(2)        # blocks the whole event loop; every task stalls for 2 seconds
```

Mixing synchronous blocking into async code (time.sleep, synchronous requests, synchronous reads of big files, heavy computation) monopolizes the event loop and ruins all concurrency. The corresponding replacements: `asyncio.sleep`, httpx AsyncClient, aiofiles; for synchronous code you truly cannot avoid, throw it into a thread with `asyncio.to_thread()` so the loop keeps scheduling while waiting. Async does nothing for CPU-bound tasks; use multiprocessing.

## async for / async with preview

The protocols have async versions: `async with` corresponds to `__aenter__`/`__aexit__`, where entering and exiting may themselves need to wait (an async HTTP client establishing a connection, say); `async for` corresponds to async iterators, where fetching each element may await (streaming responses arriving chunk by chunk, say):

```python
async def token_stream():
    for tok in ["你", "好", "！"]:
        await asyncio.sleep(0.1)   # simulate arriving one by one
        yield tok                  # async generator

async for tok in token_stream():
    print(tok, end="")
```

Just remember the shapes; you will use them when writing streaming endpoints.

## Difference from threads

Threads are OS-scheduled, truly parallel but with switching costs and locking problems; async is single-threaded and cooperative, yielding voluntarily at await points, with no races but one blockage ruins everything. IO-bound chooses async, CPU-bound chooses multiprocessing — that is the division of labor.

## Hands-on exercises

Open `companion-lab/04-async/main.py`, run it once, then modify:

1. Change gather to sequentially awaiting three fetches one by one, and compare total time (about 0.9s vs 0.3s).
2. Make one task in gather raise, and see what the result list looks like under the default and under `return_exceptions=True`.
3. Replace one `asyncio.sleep` with `time.sleep` and observe whether other tasks' "开始" prints get delayed.
4. Use create_task to start a long task while running a short one; move the await task around and observe the interleaved print order.

## Common pitfalls

- **Coroutine never awaited**: only a coroutine object was created and never ran; at program end you get a `coroutine was never awaited` warning. When you see it, hunt for the missing await.
- **Blocking the event loop**: time.sleep, synchronous HTTP, heavy computation mixed into async stalls everything (see above).
- **create_task without keeping a reference or seeing it through**: exceptions get swallowed and the task may be collected and cancelled. Keep the reference and await it.
- **Calling asyncio.run inside an existing event loop**: in Jupyter or a FastAPI route this errors; if a loop is already running, just await.
- **State assumptions across await**: a condition checked before await may have been changed by another task by the time you return; re-confirm key state after await.
- **Swallowing CancelledError**: after cleanup you must re-raise, or timeout/cancellation mechanisms stop working.

## Project cross-reference

FastAPI routes written as `async def` await the model API inside, serving other requests while waiting. Streaming output uses an async generator yielding token by token. When connecting a real model later, timeouts (wait_for), retries, and concurrency limits all live at this layer.

## Summary

The event loop is a single-threaded dispatcher: a task suspends and yields when it hits await, and resumes when ready, so IO waiting interleaves concurrently while blocking code starves everything. Coroutine objects run only when awaited or wrapped with create_task; gather runs batches concurrently and collects results in order; wait_for timeouts work via cancellation; replace synchronous blocking with async versions or to_thread. async for/with are the async versions of the iteration and context protocols.

## Chapter self-check

1. What happens to a coroutine object that is never awaited?
2. Where does the time difference between gather and sequentially awaiting three tasks come from? In what order are gather's results?
3. What happens when you call synchronous requests inside async? How do you fix it?
4. What kind of task can async not help with?
5. Why must a task created with create_task be kept referenced and awaited?

<details><summary>Answers</summary>

1. It never executes, and a warning is reported.
2. Gather waits concurrently, roughly the slowest one; sequential await sums all three. Results are in the order passed in.
3. It blocks the event loop and stalls everything; switch to an async client or to_thread.
4. CPU-bound computation, which needs multiprocessing.
5. Without seeing it through, exceptions are swallowed, and garbage collection of the task object may cancel it midway.

</details>
