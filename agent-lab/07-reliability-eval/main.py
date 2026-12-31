# 运行：python agent-lab/07-reliability-eval/main.py
"""阶段 3 Agent 开发 · 07：可靠性与评估（纯标准库）。

改编 weekly-lab/week10 + week06 评估部分：只重试暂时错误且有
上限/退避、副作用幂等声明至多执行一次、指标计数、固定评估集
分口径算通过率。对应项目：app/models/openai_compat.py 的重试、
app/approvals/service.py 的幂等执行、app/observability/ 的
metrics/tracing、app/evaluation/runner.py 的 run_evaluation 与
evaluation/tasks.json 固定集。
"""

import hashlib
import json


class TransientError(Exception):
    retryable = True


class PermanentError(Exception):
    retryable = False


def call_with_retry(fn, max_attempts: int = 3, backoff: float = 0.25):
    """返回 (结果, 尝试次数, 退避序列)；sleep 用记录代替便于测试。"""
    sleeps = []
    for attempt in range(1, max_attempts + 1):
        try:
            return fn(), attempt, sleeps
        except Exception as exc:
            if not getattr(exc, "retryable", False) or attempt == max_attempts:
                raise
            sleeps.append(backoff * 2 ** (attempt - 1))  # 指数退避
    raise AssertionError("unreachable")


class IdempotencyStore:
    """先原子声明、再执行：重复请求复用结果，副作用至多一次。

    真实项目声明落 SQLite（claim_tool_operation），重启不忘；
    这里用 dict 演示同一语义。
    """

    def __init__(self) -> None:
        self._records: dict[str, str] = {}

    @staticmethod
    def key(tool: str, arguments: dict) -> str:
        # 先规范化（键序无关）再哈希，同一操作算出同一键
        canonical = json.dumps(arguments, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(f"{tool}:{canonical}".encode()).hexdigest()

    def execute_once(self, tool: str, arguments: dict, fn) -> tuple[str, bool]:
        key = self.key(tool, arguments)
        if key in self._records:
            return self._records[key], False  # 复用，不重跑
        result = fn()
        self._records[key] = result
        return result, True


def evaluate(tasks: list[dict], run) -> dict:
    """分口径：工具准确率的分母只算期望调工具的任务。"""
    passed = tool_expected = tool_correct = 0
    for task in tasks:
        outcome = run(task["input"])
        ok = task["result_contains"] in outcome["result"]
        if task["tools"]:
            tool_expected += 1
            tool_correct += outcome["tools"] == task["tools"]
            ok = ok and outcome["tools"] == task["tools"]
        passed += ok
    return {
        "success_rate": passed / len(tasks),
        "tool_accuracy": (tool_correct / tool_expected
                          if tool_expected else None),
    }


def main() -> None:
    attempts = {"n": 0}

    def flaky():
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise TransientError("503")
        return "ok"

    result, tries, sleeps = call_with_retry(flaky)
    assert result == "ok" and tries == 3 and sleeps == [0.25, 0.5]
    try:
        call_with_retry(lambda: (_ for _ in ()).throw(
            PermanentError("401")))
    except PermanentError:
        pass
    else:
        raise AssertionError("必然错误不应重试")

    store = IdempotencyStore()
    executions = []
    first, ran = store.execute_once(
        "delete_record", {"id": "r1", "force": True},
        lambda: executions.append(1) or "deleted")
    second, ran_again = store.execute_once(
        "delete_record", {"force": True, "id": "r1"},  # 键序不同同操作
        lambda: executions.append(1) or "deleted-again")
    assert ran and not ran_again and first == second == "deleted"
    assert executions == [1]

    tasks = [
        {"input": "hello", "result_contains": "你好", "tools": []},
        {"input": "calc", "result_contains": "101", "tools": ["calculator"]},
        {"input": "calc2", "result_contains": "5", "tools": ["calculator"]},
    ]
    report = evaluate(tasks, lambda text: {
        "hello": {"result": "你好", "tools": []},
        "calc": {"result": "101", "tools": ["calculator"]},
        "calc2": {"result": "5", "tools": ["make_todo"]},  # 工具选错
    }[text])
    assert report["success_rate"] == 2 / 3
    assert report["tool_accuracy"] == 1 / 2  # 分母不含无工具任务
    print("断言通过：有限重试+退避、幂等至多一次、评估分口径")
    print("对照项目：python -m app.evaluation 与 GET /tasks/{id}/trace")


if __name__ == "__main__":
    main()
