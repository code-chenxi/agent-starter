# 运行：python python-lab/13-async/main.py
# 阶段0 Python 学习 · 13：async/await 与事件循环（清单 0.8）
# 内容：事件循环交错推进 / create_task / gather / wait_for 超时 / async for / async with
import asyncio
import time


async def fetch(name, delay):
    print(f"{name} 开始")
    await asyncio.sleep(delay)  # 等待时让出执行权
    print(f"{name} 完成")
    return name


async def flaky():
    await asyncio.sleep(0.05)
    raise ValueError("这个任务失败了")


# async with 预览：__aenter__/__aexit__ 本身可等待
class AsyncResource:
    async def __aenter__(self):
        await asyncio.sleep(0.01)  # 模拟异步建连
        print("资源已打开")
        return self

    async def __aexit__(self, *exc):
        await asyncio.sleep(0.01)
        print("资源已关闭")
        return False


# async 生成器：逐个异步产出
async def token_stream():
    for tok in ["你", "好", "！"]:
        await asyncio.sleep(0.02)
        yield tok


async def main():
    # gather 并发：三个各等 0.3s，总共约 0.3s 不是 0.9s
    start = time.time()
    results = await asyncio.gather(fetch("a", 0.3), fetch("b", 0.3), fetch("c", 0.3))
    elapsed = time.time() - start
    print(results, f"总耗时 {elapsed:.2f}s（并发约 0.3 不是 0.9）")
    assert results == ["a", "b", "c"]  # 按传入顺序，不是完成顺序
    assert elapsed < 0.6

    # create_task：先启动长任务，做别的事，再收结果
    task = asyncio.create_task(fetch("长任务", 0.2))
    short = await fetch("短任务", 0.05)  # 与长任务交错推进
    assert short == "短任务"
    assert await task == "长任务"  # 任务要留引用并 await 收尾

    # gather return_exceptions：异常当结果收集，全部跑完
    mixed = await asyncio.gather(fetch("ok", 0.05), flaky(), return_exceptions=True)
    assert mixed[0] == "ok" and isinstance(mixed[1], ValueError)
    print("gather 收集到异常结果:", repr(mixed[1]))

    # wait_for 超时：到点取消内部任务
    try:
        await asyncio.wait_for(fetch("slow", 1), timeout=0.1)
    except TimeoutError:  # 3.11+ asyncio.TimeoutError 即 TimeoutError
        print("超时已取消")

    # 取消清理：CancelledError 处 finally 必达，清理后重抛
    cleaned = []

    async def cancellable():
        try:
            await asyncio.sleep(10)
        finally:
            cleaned.append(True)

    t = asyncio.create_task(cancellable())
    await asyncio.sleep(0.05)
    t.cancel()
    try:
        await t
    except asyncio.CancelledError:
        print("任务已取消")
    assert cleaned == [True]

    # async with / async for
    async with AsyncResource():
        print("使用资源中")

    tokens = []
    async for tok in token_stream():
        tokens.append(tok)
    assert tokens == ["你", "好", "！"]
    print("async for 收到:", "".join(tokens))


asyncio.run(main())
print("13 跑完")
