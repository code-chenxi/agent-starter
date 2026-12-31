# 运行：python python-lab/13-async/main.py
# 阶段0 Python 学习 · 13：async/await 与事件循环（清单 0.8）
import asyncio
import time


async def fetch(name, delay):
    print(f"{name} 开始")
    await asyncio.sleep(delay)
    print(f"{name} 完成")
    return name


async def main():
    start = time.time()
    results = await asyncio.gather(fetch("a", 0.3), fetch("b", 0.3), fetch("c", 0.3))
    print(results, f"总耗时 {time.time() - start:.2f}s（并发约 0.3 不是 0.9）")
    try:
        await asyncio.wait_for(fetch("slow", 1), timeout=0.1)
    except asyncio.TimeoutError:
        print("超时已取消")


asyncio.run(main())
print("13 跑完")
