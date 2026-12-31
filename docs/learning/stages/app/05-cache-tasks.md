# 05 缓存与后台任务

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套参考：`app-lab/05-cache-tasks/main.py`（纯标准库 dict+TTL 与 queue，`python app-lab/05-cache-tasks/main.py`）。动手对象：`app/rag/service.py` 的索引缓存、`app/api/streaming.py` 的队列、`app/core/rate_limit.py` 的进程内限流，以及你选的一个读接口。

> 本篇是任务单，不讲概念：后台任务已在阶段 1 学完（回链见下）。项目现状是没有引入 Redis/Celery，缓存与限流都在进程内；本篇的任务是给自己的项目加一处真实缓存和一处真实后台任务，并把多 worker 边界写清楚。

## 目标

- 给一个真实读接口加上 cache-aside 缓存：读先查缓存、写后删键、过期回源；
- 把一处慢活移出请求路径做成后台任务，失败可见、可重试、幂等；
- 摸清项目现有进程内状态各属于哪类，多 worker 时哪些会出问题，并写明边界。

## 动手任务

在 `app/` 自己的项目上做，按顺序执行：

1. **跑参考示例**：`python app-lab/05-cache-tasks/main.py`；把 TTL 改短、用假时钟验证过期回源，再模拟「写后忘删缓存」看陈旧窗口有多大。
2. **选缓存对象并定策略**：挑一个读多写少、能容忍短暂陈旧的接口（如会话列表、知识库索引状态）；写明陈旧容忍度，据此定 TTL 或签名失效，缓存键包含所有影响结果的维度（含用户/租户维度，防串数据），并设容量上限与淘汰。
3. **实现 cache-aside**：参照代码示例 `TtlCache` 的形状接进所选接口：读路径先查缓存、未命中回源并回填；写路径先写库、再删缓存键（不直接更新缓存值）；给命中/未命中留可观察的日志或计数，能证明缓存真的在工作。
4. **选一处慢活做后台任务**：如导出、索引重建、过期数据清理；接口只受理并返回任务标识，活在后台执行（进程内用 `BackgroundTasks`/asyncio 队列，参照代码示例 `BackgroundWorker`）；任务状态可查，单任务失败不拖垮队列。
5. **失败、重试与幂等**：给后台任务加失败记录与有限重试（区分可重试与不可重试的失败），任务函数做成幂等——重复投递或重试不产生重复副作用；关停时排空或明确放弃在途任务（接 lifespan）。
6. **盘点进程内状态**：列一张表：索引缓存、限流计数、审批、幂等声明各属于哪类、哪些已落库、开多 worker 时哪些会翻倍或不一致；把结论写进部署说明（单进程部署，或写明升级 Redis/外部队列的触发条件）。
7. **补测试**：缓存命中不回源、写后读到新值、过期回源、后台任务失败可见且可重试、重复投递不重复执行。

## 回链原文（阶段 1 为主）

卡住时回看原文，不在本篇重复讲：

- [后台任务：响应先走，杂活随后](../stage1/45-background-tasks.md)——`BackgroundTasks` 的框架接法；
- [生命周期事件 lifespan](../stage2/21-lifespan.md)——后台任务的启停与排空放在哪；
- [带 yield 的依赖](../stage1/33-dependencies-dependencies-with-yield.md)——请求级资源的获取与释放。

## 代码示例（任务参考）

以下代码块保留自原文配套示例/项目代码，动手时对照着改。

配套示例 `app-lab/05-cache-tasks/main.py` 节选：

```python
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
```

配套示例 `app-lab/05-cache-tasks/main.py` 节选：

```python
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
```

项目代码 `app/api/streaming.py` 节选：

```python
    producer = asyncio.create_task(produce())
    try:
        while True:
            if await request.is_disconnected():
                producer.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await producer
                log_event(
                    logger,
                    logging.INFO,
                    "agent.stream.disconnected",
                    request_id=request_id,
                )
                return

            try:
                event = await asyncio.wait_for(
                    queue.get(),
                    timeout=poll_interval,
                )
            except TimeoutError:
                continue
            if event is None:
                return
            yield format_sse(event)
    finally:
        if not producer.done():
            producer.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await producer
```

## 验收标准

- [ ] 所选接口缓存上线：命中/未命中可观察，写后读到新值，过期自动回源，均有测试；
- [ ] 缓存键含用户/租户等全部结果维度，容量有界，TTL 与陈旧容忍度写明理由；
- [ ] 一处慢活移出请求路径：接口快速受理、状态可查、失败可见、重试有限、重复投递幂等；
- [ ] 进程内状态盘点表完成，多 worker 边界与升级触发条件写进部署说明；
- [ ] 新增测试全绿；参考示例断言全过。

## 进阶任务

- 缓存一致性：数据更新时主动失效缓存，写测试验证更新后读到的是新值。
- 缓存穿透防护：查不存在的数据也缓存空结果（短 TTL），或先做参数校验。
- 后台任务重试：失败自动重试并记录次数，超过上限进死信并能人工重跑。

验收：改数据后接口立刻返回新值；重复查不存在的 id 不打爆数据库；任务失败能重试、能查记录。

## 常见坑

- 缓存强一致数据：读到旧余额/旧库存，事故比慢更贵。
- 写后更新缓存而非删除：并发下旧值写回；先写库、再删键。
- TTL 一把梭设很长：陈旧窗口大到业务不可接受；按容忍度定。
- 缓存键不含租户/用户维度：A 的数据缓存给 B 看，越权泄露。
- 无界缓存/无界队列：内存随输入无限增长；设容量、淘汰与背压。
- 后台任务失败静默：发出去就不管，丢了没人知道；记录、指标、可查状态。
- 后台任务不幂等：重试或重复投递造成重复副作用。
- 多 worker 还用进程内限流/缓存且不自知：限额翻倍、失效不一致；要么单进程部署，要么上 Redis 并写明边界。
