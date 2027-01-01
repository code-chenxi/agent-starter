# 运行：python agent-lab/10-multi-tool-parallel/main.py
"""阶段 3 Agent 开发 · 10：多工具编排与并行调用（纯标准库）。

主题：无依赖工具并发执行、结果按原顺序回填、依赖工具串行等前置、
单工具失败不拖垮整批、依赖失败时下游跳过并显形、白名单先行。
对应项目：app/agent/loop.py 一轮多 tool_calls 的执行段、
app/tools/registry.py 的工具注册表。
"""

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    call_id: str
    name: str
    arguments: dict = field(default_factory=dict)
    depends_on: tuple[str, ...] = ()  # 依赖的 call_id


@dataclass
class ToolResult:
    call_id: str
    name: str
    status: str  # completed / failed / skipped
    content: str = ""


def topo_layers(calls: list[ToolCall]) -> list[list[ToolCall]]:
    """按依赖分层：同一层内无相互依赖，可并发；层间串行。

    依赖不存在或成环直接报错——模型给的编排图不可信，先校验再执行。
    """
    ids = {c.call_id for c in calls}
    for c in calls:
        unknown = set(c.depends_on) - ids
        if unknown:
            raise ValueError(f"UNKNOWN_DEPENDENCY: {sorted(unknown)}")
    layers, done, remaining = [], set(), list(calls)
    while remaining:
        layer = [c for c in remaining if set(c.depends_on) <= done]
        if not layer:
            raise ValueError("DEPENDENCY_CYCLE: 工具依赖成环")
        layers.append(layer)
        done.update(c.call_id for c in layer)
        remaining = [c for c in remaining if c not in layer]
    return layers


def run_batch(calls: list[ToolCall], tools: dict, allowed: set[str],
              max_workers: int = 4) -> list[ToolResult]:
    """执行一批工具调用，返回顺序与 calls 原顺序一致（保序回填）。

    纪律：白名单外执行前拒绝；单个失败收容为 failed；
    前置失败的下游标 skipped 不执行；并发只发生在无依赖层内。
    """
    results: dict[str, ToolResult] = {}
    for layer in topo_layers(calls):
        runnable = []
        for call in layer:
            if call.name not in allowed:
                results[call.call_id] = ToolResult(
                    call.call_id, call.name, "failed", "TOOL_NOT_ALLOWED")
            elif any(results[d].status != "completed"
                     for d in call.depends_on):
                results[call.call_id] = ToolResult(
                    call.call_id, call.name, "skipped",
                    "UPSTREAM_FAILED")
            else:
                runnable.append(call)

        def execute(call: ToolCall) -> ToolResult:
            try:
                # 依赖结果通过参数注入：下游拿到的是已校验的前置输出
                args = dict(call.arguments)
                for dep in call.depends_on:
                    args.setdefault(f"from_{dep}", results[dep].content)
                return ToolResult(call.call_id, call.name, "completed",
                                  str(tools[call.name](**args)))
            except Exception:
                return ToolResult(call.call_id, call.name, "failed",
                                  "TOOL_EXECUTION_FAILED")

        if runnable:
            with ThreadPoolExecutor(max_workers=max_workers) as pool:
                for result in pool.map(execute, runnable):
                    results[result.call_id] = result
    return [results[c.call_id] for c in calls]  # 保序：按原调用顺序


def main() -> None:
    executed: list[str] = []

    def slow(name: str, delay: float = 0.15):
        def handler(**kwargs):
            executed.append(name)
            time.sleep(delay)
            return f"{name}-ok"
        return handler

    tools = {"weather": slow("weather"), "traffic": slow("traffic"),
             "calendar": slow("calendar"),
             "summary": lambda **kw: executed.append("summary") or
             f"汇总:{kw.get('from_c1')}/{kw.get('from_c2')}",
             "boom": lambda **kw: (_ for _ in ()).throw(RuntimeError("x"))}
    allowed = {"weather", "traffic", "calendar", "summary", "boom"}

    calls = [ToolCall("c1", "weather"), ToolCall("c2", "traffic"),
             ToolCall("c3", "calendar"),
             ToolCall("c4", "summary", depends_on=("c1", "c2"))]
    start = time.perf_counter()
    results = run_batch(calls, tools, allowed)
    elapsed = time.perf_counter() - start
    assert [r.call_id for r in results] == ["c1", "c2", "c3", "c4"]
    assert all(r.status == "completed" for r in results)
    assert "weather-ok" in results[3].content
    # 三个 0.15s 无依赖工具并发：总耗时明显小于串行 0.45s+汇总
    assert elapsed < 0.35, f"未并发执行，耗时 {elapsed:.2f}s"
    assert executed.index("summary") > executed.index("weather")

    # 单失败不拖垮整批；依赖失败者跳过；白名单外不执行
    executed.clear()
    calls = [ToolCall("a", "boom"), ToolCall("b", "weather"),
             ToolCall("c", "summary", depends_on=("a",)),
             ToolCall("d", "shell")]
    results = run_batch(calls, tools, allowed)
    by_id = {r.call_id: r for r in results}
    assert by_id["a"].status == "failed"
    assert by_id["b"].status == "completed"
    assert by_id["c"].status == "skipped" and "summary" not in executed
    assert by_id["d"].content == "TOOL_NOT_ALLOWED"

    # 编排图不可信：成环/未知依赖执行前报错
    for bad in ([ToolCall("x", "weather", depends_on=("y",)),
                 ToolCall("y", "traffic", depends_on=("x",))],
                [ToolCall("x", "weather", depends_on=("ghost",))]):
        try:
            run_batch(bad, tools, allowed)
        except ValueError:
            pass
        else:
            raise AssertionError("非法依赖图应被拒绝")

    print(f"断言通过：无依赖并发（{elapsed:.2f}s）、保序回填、"
          "依赖串行、失败隔离与跳过")
    print("对照项目：app/agent/loop.py 多 tool_calls 执行段")


if __name__ == "__main__":
    main()
