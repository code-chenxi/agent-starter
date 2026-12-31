# 运行：python app-lab/05-cache-tasks/main.py
"""阶段 2 应用开发 · 05：缓存与后台任务（纯标准库等价演示）。

- dict + TTL 缓存 ≈ Redis 的 GET/SETEX；cache-aside 读穿透写法相同，
  区别是 Redis 跨进程共享、能持久化，dict 只活在本进程。
- queue.Queue + 工作线程 ≈ FastAPI BackgroundTasks（进程内）；
  需要跨进程/重试/持久化时换 Celery / ARQ + Redis 作 broker。
本项目现状：app/rag/service.py 的 RagService 用签名失效的进程内
索引缓存；app/api/streaming.py 用 asyncio.Queue 解耦生产/消费。
"""

import queue
import threading
import time
from typing import Callable


class TtlCache:
    """带过期时间的进程内缓存；clock 可注入，测试不用真等。"""

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._store: dict[str, tuple[float, object]] = {}
        self.hits = self.misses = 0

    def get(self, key: str):
        item = self._store.get(key)
        if item is None or item[0] <= self._clock():
            self._store.pop(key, None)  # 过期即删，不返回陈旧值
            self.misses += 1
            return None
        self.hits += 1
        return item[1]

    def set(self, key: str, value, ttl: float) -> None:
        self._store[key] = (self._clock() + ttl, value)

    def invalidate(self, key: str) -> None:
        self._store.pop(key, None)  # 写后失效：先写库，再删缓存


def get_or_load(cache: TtlCache, key: str, loader, ttl: float):
    """cache-aside：先查缓存，未命中才回源并回填。"""
    value = cache.get(key)
    if value is None:
        value = loader()
        cache.set(key, value, ttl)
    return value


class BackgroundWorker:
    """队列 + 单工作线程：请求先返回，慢活在后台做；失败记录不崩溃。"""

    def __init__(self) -> None:
        self._queue: queue.Queue = queue.Queue()
        self.done: list[str] = []
        self.failed: list[str] = []
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def submit(self, name: str, job: Callable[[], None]) -> None:
        self._queue.put((name, job))

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            if item is None:
                return
            name, job = item
            try:
                job()
                self.done.append(name)
            except Exception:
                self.failed.append(name)  # 后台失败要可见，不能静默吞
            finally:
                self._queue.task_done()

    def join(self) -> None:
        self._queue.join()
        self._queue.put(None)
        self._thread.join(timeout=2)


def main() -> None:
    now = [1000.0]
    cache = TtlCache(clock=lambda: now[0])
    loads = []
    loader = lambda: loads.append(1) or "expensive-result"  # noqa: E731
    assert get_or_load(cache, "k", loader, ttl=60) == "expensive-result"
    assert get_or_load(cache, "k", loader, ttl=60) == "expensive-result"
    assert len(loads) == 1 and cache.hits == 1  # 第二次命中，不回源
    now[0] += 61  # TTL 过期后必须回源
    assert get_or_load(cache, "k", loader, ttl=60) == "expensive-result"
    assert len(loads) == 2
    cache.invalidate("k")  # 写后主动失效
    assert cache.get("k") is None

    worker = BackgroundWorker()
    results: list[int] = []
    worker.submit("send-mail", lambda: results.append(1))
    worker.submit("boom", lambda: (_ for _ in ()).throw(RuntimeError()))
    worker.submit("make-report", lambda: results.append(2))
    worker.join()
    assert results == [1, 2]  # 一个任务失败不拖垮后面的任务
    assert worker.done == ["send-mail", "make-report"]
    assert worker.failed == ["boom"]
    print("断言通过：TTL 过期、cache-aside、写后失效、后台任务隔离失败")
    print("对照项目：RagService 索引缓存 / stream_with_disconnect 的队列")


if __name__ == "__main__":
    main()
