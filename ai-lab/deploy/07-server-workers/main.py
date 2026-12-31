# 运行：python ai-lab/deploy/07-server-workers/main.py
"""部署 07-server-workers：本地多进程模拟 Worker 并行处理 CPU 任务。"""

import os
import time
from concurrent.futures import ProcessPoolExecutor


def cpu_task(n: int) -> int:
    """纯 CPU 计算：累加平方，模拟 CPU 密集请求处理。"""
    return sum(i * i for i in range(n))


def main() -> None:
    cores = os.cpu_count() or 1
    print(f"本机 CPU 核数: {cores}")
    print("经验值: CPU密集 Worker≈核数，IO密集 1~2 个靠异步扛并发")

    tasks = [2_000_000] * 4

    start = time.perf_counter()
    single = [cpu_task(n) for n in tasks]
    t_single = time.perf_counter() - start

    workers = min(4, cores)
    start = time.perf_counter()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        multi = list(pool.map(cpu_task, tasks))
    t_multi = time.perf_counter() - start

    print(f"单进程串行: {t_single:.2f}s")
    print(f"{workers} 个 Worker 并行: {t_multi:.2f}s")
    assert single == multi, "并行结果应与串行一致"
    print("断言通过：多进程结果与串行一致（耗时对比仅供参考）")


if __name__ == "__main__":
    main()
