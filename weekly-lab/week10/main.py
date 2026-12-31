# 运行：python weekly-lab/week10/main.py
"""阶段 2 / 第 10 周：可靠性与可观测性。

对应周记：docs/weekly/WEEK10.md
要点：失败重试要有上限与退避；健康检查分 liveness/readiness，
指标计数让问题可观察。
"""


def call_with_retry(fn, max_attempts: int = 3):
    """失败重试，全部失败才抛最后一次的异常。"""
    last = None
    for _ in range(max_attempts):
        try:
            return fn()
        except Exception as exc:  # 记录后重试
            last = exc
    raise last


class Metrics:
    def __init__(self):
        self.counters: dict[str, int] = {}

    def inc(self, name: str) -> None:
        self.counters[name] = self.counters.get(name, 0) + 1


def readiness(checks: dict[str, bool]) -> bool:
    """依赖全好才算就绪，任一坏掉返回 False。"""
    return all(checks.values())


def main() -> None:
    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise ConnectionError("暂时不可用")
        return "ok"

    assert call_with_retry(flaky) == "ok" and attempts["n"] == 3
    metrics = Metrics()
    metrics.inc("requests")
    metrics.inc("requests")
    assert metrics.counters["requests"] == 2
    assert readiness({"db": True, "model": True})
    assert not readiness({"db": True, "model": False})
    print("断言通过：第 10 周重试、指标与就绪检查")


if __name__ == "__main__":
    main()
