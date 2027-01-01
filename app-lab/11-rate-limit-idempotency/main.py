# 运行：python app-lab/11-rate-limit-idempotency/main.py
"""阶段 2 应用开发 · 11：限流与幂等（纯标准库等价演示）。

真实项目里限流状态放 Redis（多实例共享），常用令牌桶/滑动窗口；
幂等键存数据库或 Redis，带唯一约束。这里用内存字典 + 假时钟演示：
- TokenBucket          ≈ Redis + Lua 脚本实现的令牌桶（原子扣减）
- RateLimiter 按 key 分桶 ≈ 按用户/IP/API Key 分别限流
- IdempotencyStore     ≈ 幂等键表：key 唯一约束 + 请求指纹 + 结果回放
对应 Java 世界：Sentinel/Resilience4j 的 RateLimiter、网关层限流；
幂等常见于支付下单接口（Idempotency-Key 请求头，Stripe 式做法）。
"""

import hashlib
import json


class TokenBucket:
    """令牌桶：容量决定突发上限，补充速率决定长期平均速率。

    惰性补充：不启定时器，每次取令牌时按流逝时间补齐——
    Redis 实现同理，把 (tokens, updated_at) 存下来在 Lua 里算。
    """

    def __init__(self, capacity: float, refill_per_second: float):
        self.capacity = capacity
        self.refill = refill_per_second
        self._tokens = capacity
        self._updated_at: float | None = None

    def allow(self, now: float, cost: float = 1.0) -> bool:
        if self._updated_at is None:
            self._updated_at = now
        elapsed = max(0.0, now - self._updated_at)
        self._tokens = min(self.capacity,
                           self._tokens + elapsed * self.refill)
        self._updated_at = now
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False

    def retry_after(self, now: float, cost: float = 1.0) -> float:
        """被限流时告诉客户端多久后重试（Retry-After 头的来源）。"""
        elapsed = max(0.0, now - (self._updated_at or now))
        tokens = min(self.capacity, self._tokens + elapsed * self.refill)
        if tokens >= cost:
            return 0.0
        return (cost - tokens) / self.refill


class RateLimiter:
    """按 key 分桶：一个用户打满不影响其他用户。"""

    def __init__(self, capacity: float, refill_per_second: float):
        self._capacity, self._refill = capacity, refill_per_second
        self._buckets: dict[str, TokenBucket] = {}

    def allow(self, key: str, now: float) -> tuple[bool, float]:
        bucket = self._buckets.setdefault(
            key, TokenBucket(self._capacity, self._refill))
        allowed = bucket.allow(now)
        return allowed, 0.0 if allowed else bucket.retry_after(now)


class IdempotencyConflict(Exception):
    """同一幂等键带了不同请求体：客户端 bug，必须明确拒绝。"""


class IdempotencyInProgress(Exception):
    """同一幂等键的首次请求还在执行：重试应等待或稍后再试。"""


def fingerprint(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


class IdempotencyStore:
    """幂等键存储：key -> (请求指纹, 状态, 结果, 过期时间)。

    真实实现靠数据库唯一约束防并发双写：先 INSERT 占位（processing），
    成功后再 UPDATE 结果；插入冲突说明有人先到，读它的状态决定
    回放结果还是返回「处理中」。
    """

    def __init__(self, ttl: float = 86400.0):
        self._ttl = ttl
        self._records: dict[str, dict] = {}

    def begin(self, key: str, payload: dict, now: float) -> dict | None:
        """返回 None 表示首次执行；返回 dict 表示回放已存结果。"""
        record = self._records.get(key)
        if record is not None and record["expires_at"] <= now:
            del self._records[key]             # 过期后键可复用
            record = None
        if record is None:
            self._records[key] = {
                "fingerprint": fingerprint(payload),
                "status": "processing", "result": None,
                "expires_at": now + self._ttl,
            }
            return None
        if record["fingerprint"] != fingerprint(payload):
            raise IdempotencyConflict("同一幂等键对应了不同请求体")
        if record["status"] == "processing":
            raise IdempotencyInProgress("首次请求尚未完成")
        return record["result"]

    def complete(self, key: str, result: dict) -> None:
        record = self._records[key]
        record["status"] = "completed"
        record["result"] = result

    def fail(self, key: str) -> None:
        """执行失败释放键，允许客户端用同键重试（业务失败另议）。"""
        self._records.pop(key, None)


def create_order(store: IdempotencyStore, key: str, payload: dict,
                 now: float, counter: list[int]) -> dict:
    """模拟下单接口：幂等键保证重试不重复下单。"""
    replayed = store.begin(key, payload, now)
    if replayed is not None:
        return replayed
    try:
        counter[0] += 1                        # 真正的业务副作用只发生一次
        result = {"order_id": f"ord-{counter[0]}", "amount": payload["amount"]}
    except Exception:
        store.fail(key)
        raise
    store.complete(key, result)
    return result


def main() -> None:
    # 令牌桶：容量 3、每秒补 1 个；突发 3 个后被限，1 秒后恢复 1 个
    limiter = RateLimiter(capacity=3, refill_per_second=1.0)
    results = [limiter.allow("user-a", now=100.0)[0] for _ in range(4)]
    assert results == [True, True, True, False]
    allowed, retry = limiter.allow("user-a", now=100.0)
    assert not allowed and retry == 1.0        # Retry-After: 1
    assert limiter.allow("user-b", now=100.0)[0]      # 按用户隔离
    assert limiter.allow("user-a", now=101.0)[0]      # 补了 1 个令牌
    assert not limiter.allow("user-a", now=101.0)[0]
    # 长时间空闲令牌最多攒到容量，不会无限累积出大突发
    burst = [limiter.allow("user-a", now=1000.0)[0] for _ in range(4)]
    assert burst == [True, True, True, False]

    # 幂等：同键同请求重试回放结果，业务只执行一次
    store = IdempotencyStore(ttl=3600)
    counter = [0]
    first = create_order(store, "key-1", {"amount": 99}, now=0.0,
                         counter=counter)
    retry_result = create_order(store, "key-1", {"amount": 99}, now=1.0,
                                counter=counter)
    assert first == retry_result == {"order_id": "ord-1", "amount": 99}
    assert counter[0] == 1                     # 没有重复下单

    # 同键不同请求体 = 客户端 bug，明确冲突而不是悄悄执行
    try:
        create_order(store, "key-1", {"amount": 100}, now=2.0,
                     counter=counter)
        raise AssertionError("同键异体应冲突")
    except IdempotencyConflict:
        pass

    # 首次还在处理中时重试：告知处理中，而不是并发再执行一遍
    store.begin("key-2", {"amount": 1}, now=0.0)
    try:
        store.begin("key-2", {"amount": 1}, now=0.5)
        raise AssertionError("处理中应抛 InProgress")
    except IdempotencyInProgress:
        pass

    # TTL 过期后键可复用（幂等保证有时间窗，文档里要写明）
    fresh = create_order(store, "key-1", {"amount": 99}, now=4000.0,
                         counter=counter)
    assert fresh["order_id"] == "ord-2" and counter[0] == 2

    print("断言通过：令牌桶突发/补充/隔离/Retry-After、"
          "幂等回放不重复执行、同键异体冲突、处理中拒绝、TTL 复用")
    print("对照项目：app/core/rate_limit.py 是进程内限流；"
          "多实例时状态迁 Redis，幂等键落 app/persistence/")


if __name__ == "__main__":
    main()
