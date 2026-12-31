# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/00-async/main.py
"""阶段 1 / 00-async：async 与 await 的最小可运行对照。

本节文档里的 Python 多是片段（假想的第三方库、汉堡函数），
这里把片段补全成能真正跑的函数，并挂到路由上方便对照：
- 库支持 await 时，路径操作用 async def，等待期间事件循环能去处理别的请求；
- 库只有同步阻塞调用时，路径操作用普通 def，FastAPI 会把它放到线程池里跑，
  不会堵住事件循环；
- 两者可以在同一个应用里混用，各选合适的写法即可。
"""

import asyncio
import time

from fastapi import FastAPI

app = FastAPI()


# --- 假想的第三方库：一个异步版、一个同步版，模拟“等外部结果”的耗时 ---
async def some_library() -> dict:
    # asyncio.sleep 是非阻塞等待：挂起当前协程，事件循环可转去做别的任务。
    await asyncio.sleep(0.05)
    return {"source": "async-library"}


def some_sync_library() -> dict:
    # time.sleep 是阻塞等待：占着当前线程干等，所以只能放在 def 路由里
    # （由线程池执行），不能直接写进 async def 堵住事件循环。
    time.sleep(0.05)
    return {"source": "sync-library"}


# --- 写法一：库能 await，路径操作就用 async def ---
@app.get("/async-results")
async def read_results():
    # await 只能出现在 async def 内部；等结果时当前请求先让出执行权。
    results = await some_library()
    return results


# --- 写法二：库不支持 await，用普通 def，框架自动丢进线程池 ---
@app.get("/sync-results")
def results():
    # 这里没有 await，就是普通同步调用；阻塞发生在工作线程而非事件循环。
    sync_results = some_sync_library()
    return sync_results


# --- 写法三：函数里根本没有要等的东西，也可以用 async def ---
@app.get("/plain-async")
async def plain_async():
    # 没有 await 也合法，适合纯计算/直接返回的小接口。
    return {"message": "no waiting here"}


# --- 汉堡例子：async def 定义的函数，调用时必须 await ---
async def get_burgers(number: int) -> list[str]:
    # 模拟异步制作：等一小会儿再交货，等待期间不占线程。
    await asyncio.sleep(0.01)
    return [f"burger-{i + 1}" for i in range(number)]


def get_sequential_burgers(number: int) -> list[str]:
    # 普通 def 版本：调用即同步执行到底，没有“暂停让出”的能力。
    return [f"burger-{i + 1}" for i in range(number)]


@app.get("/burgers")
async def read_burgers():
    # 正确姿势：await 协程拿到真正的返回值。
    # 若写成 burgers = get_burgers(2)（不加 await），拿到的只是一个
    # 尚未执行的协程对象，函数体根本没跑，还会报 never awaited 警告。
    burgers = await get_burgers(2)
    return {"burgers": burgers}


@app.get("/burgers-sequential")
def read_sequential_burgers():
    # 同步版直接调用即可，不需要也不能 await。
    return {"burgers": get_sequential_burgers(2)}


# --- 脱离 FastAPI 时，第一个协程要靠 asyncio.run 来启动 ---
async def _demo() -> list[str]:
    # 在 async 函数内部，await 的用法和路由里完全一样。
    return await get_burgers(2)


if __name__ == "__main__":
    # 没有框架帮忙时，用 asyncio.run 当“入口”驱动协程跑完。
    print(asyncio.run(_demo()))
