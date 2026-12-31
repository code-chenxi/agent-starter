# 05 Caching and Background Tasks

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/05-cache-tasks/main.py` (pure standard library dict+TTL and queue, `python app-lab/05-cache-tasks/main.py`). Hands-on targets: the index cache in `app/rag/service.py`, the queue in `app/api/streaming.py`, the in-process rate limiting in `app/core/rate_limit.py`, and a read API of your choice.

> This article is a task sheet, not a concept lesson: background tasks were already covered in Stage 1 (see links back below). The project's current state is that Redis/Celery have not been introduced; caching and rate limiting are both in-process; this article's task is to add one real cache and one real background task to your own project, and to write the multi-worker boundary clearly.

## Goals

- Add a cache-aside cache to a real read API: reads check the cache first, writes delete the key afterwards, expiry goes back to the source;
- Move one piece of slow work out of the request path into a background task, with visible failures, retryability, and idempotency;
- Get clear on which category each piece of the project's existing in-process state belongs to, which ones will break with multiple workers, and write down the boundary.

## Hands-on Tasks

Do these on your own project in `app/`, in order:

1. **Run the reference example**: `python app-lab/05-cache-tasks/main.py`; shorten the TTL and use a fake clock to verify expiry going back to the source, then simulate "forgetting to delete the cache after a write" to see how large the stale window is.
2. **Choose the cache target and set the policy**: Pick an API that is read-heavy and write-light and can tolerate brief staleness (for example, the conversation list, knowledge base index status); write down the staleness tolerance, and based on it set the TTL or signature-based invalidation; the cache key includes every dimension that affects the result (including the user/tenant dimension, to prevent data bleeding across users), and set a capacity limit and eviction.
3. **Implement cache-aside**: Following the `TtlCache` shape in the code example, wire it into the chosen API: the read path checks the cache first, and on a miss goes back to the source and backfills; the write path writes to the database first, then deletes the cache key (do not update the cached value directly); leave observable logs or counters for hits/misses, so you can prove the cache is really working.
4. **Pick one piece of slow work as a background task**: For example, export, index rebuilding, expired data cleanup; the API only accepts the request and returns a task identifier, and the work executes in the background (in-process, use `BackgroundTasks` / an asyncio queue, refer to `BackgroundWorker` in the code example); task status is queryable, and a single task failing does not bring down the queue.
5. **Failures, retries, and idempotency**: Add failure records and bounded retries to the background task (distinguishing retryable from non-retryable failures), and make the task function idempotent — duplicate delivery or retries produce no duplicate side effects; on shutdown, drain or explicitly abandon in-flight tasks (wire into lifespan).
6. **Inventory in-process state**: Make a table: which category do the index cache, rate-limit counters, approvals, and idempotency claims each belong to, which ones are already persisted to the database, and which ones will double or become inconsistent when multiple workers are enabled; write the conclusion into the deployment notes (single-process deployment, or write down the trigger conditions for upgrading to Redis / an external queue).
7. **Add tests**: a cache hit does not go back to the source, after a write you read the new value, expiry goes back to the source, a background task failure is visible and retryable, and duplicate delivery does not execute twice.

## Links Back to the Original Text (Mainly Stage 1)

When stuck, review the original text; it is not repeated here:

- [Background Tasks: Response First, Chores After](../stage1/45-background-tasks.en.md) — the framework wiring for `BackgroundTasks`;
- [Lifespan Events](../stage2/21-lifespan.en.md) — where background task startup/shutdown and draining go;
- [Dependencies with yield](../stage1/33-dependencies-dependencies-with-yield.en.md) — acquiring and releasing request-level resources.

## Code Examples (Task Reference)

The following code blocks are kept from the original companion examples / project code; refer to them while making your changes.

Excerpt from the companion example `app-lab/05-cache-tasks/main.py`:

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

Excerpt from the companion example `app-lab/05-cache-tasks/main.py`:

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

Excerpt from the project code `app/api/streaming.py`:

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

## Acceptance Criteria

- [ ] The cache for the chosen API is live: hits/misses are observable, after a write you read the new value, and expiry automatically goes back to the source, all with tests;
- [ ] The cache key includes all result dimensions such as user/tenant, capacity is bounded, and the TTL and staleness tolerance have stated reasons;
- [ ] One piece of slow work has moved out of the request path: the API accepts quickly, status is queryable, failures are visible, retries are bounded, and duplicate delivery is idempotent;
- [ ] The in-process state inventory table is complete, and the multi-worker boundary and upgrade trigger conditions are written into the deployment notes;
- [ ] The new tests are all green; all assertions in the reference example pass.

## Advanced Tasks

- Cache consistency: actively invalidate the cache when data is updated, and write a test verifying that after an update you read the new value.
- Cache penetration protection: also cache empty results for queries of nonexistent data (short TTL), or validate parameters first.
- Background task retries: failures retry automatically with the count recorded; beyond the limit they go to a dead-letter queue and can be manually re-run.

Acceptance: after changing data, the API immediately returns the new value; repeatedly querying a nonexistent id does not hammer the database; task failures can be retried and their records queried.

## Common Pitfalls

- Caching strongly-consistent data: reading an old balance / old inventory — the incident costs more than slowness.
- Updating the cache after a write instead of deleting it: under concurrency, an old value gets written back; write to the database first, then delete the key.
- Setting one long TTL for everything: the stale window becomes larger than the business can accept; set it according to tolerance.
- A cache key without the tenant/user dimension: A's data gets cached for B to see — an unauthorized leak.
- Unbounded caches / unbounded queues: memory grows without limit with input; set capacity, eviction, and backpressure.
- Silent background task failures: fire and forget, and nobody knows when something is lost; records, metrics, queryable status.
- Non-idempotent background tasks: retries or duplicate delivery cause duplicate side effects.
- Using in-process rate limiting / caching with multiple workers without realizing it: limits double and invalidation becomes inconsistent; either deploy single-process, or adopt Redis and write down the boundary.
