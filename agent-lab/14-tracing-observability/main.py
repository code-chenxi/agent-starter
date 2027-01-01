# 运行：python agent-lab/14-tracing-observability/main.py
"""阶段 3 Agent 开发 · 14：可观测性 tracing（纯标准库）。

主题：span 树（父子嵌套）、trace_id 贯穿一次运行、耗时与 token
汇总、错误 span 显形、敏感属性脱敏、导出为结构化 JSON。
对应项目：app/observability/tracing.py、context.py（request_id
贯穿）、logging.py（结构化日志）；真实项目可对接 OpenTelemetry。
"""

import contextvars
import json
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field

# contextvars 相当于 Java 的 ThreadLocal/MDC：协程与线程间自动隔离，
# 同一请求内随处可取当前 trace/span，不用层层传参。
_current_trace: contextvars.ContextVar[str] = contextvars.ContextVar(
    "trace_id", default="")
_current_span: contextvars.ContextVar[str] = contextvars.ContextVar(
    "span_id", default="")

SENSITIVE_KEYS = {"api_key", "password", "token_value", "authorization"}


@dataclass
class Span:
    span_id: str
    parent_id: str
    name: str
    started_at: float
    duration_ms: float = 0.0
    status: str = "ok"  # ok / error
    attributes: dict = field(default_factory=dict)
    children: list["Span"] = field(default_factory=list)


@dataclass
class Tracer:
    trace_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    roots: list[Span] = field(default_factory=list)
    _stack: list[Span] = field(default_factory=list)

    @contextmanager
    def span(self, name: str, **attributes):
        """开一个 span：自动挂到当前父 span 下，异常时标 error 并上抛。

        失败显形：异常不吞，span 记 status=error 与错误类型，
        调用方该处理还处理，事后能从 trace 树定位是哪一步挂的。
        """
        safe_attrs = {k: ("[已脱敏]" if k in SENSITIVE_KEYS else v)
                      for k, v in attributes.items()}
        current = Span(span_id=uuid.uuid4().hex[:8],
                       parent_id=self._stack[-1].span_id if self._stack else "",
                       name=name, started_at=time.perf_counter(),
                       attributes=safe_attrs)
        if self._stack:
            self._stack[-1].children.append(current)
        else:
            self.roots.append(current)
        trace_token = _current_trace.set(self.trace_id)
        span_token = _current_span.set(current.span_id)
        self._stack.append(current)
        try:
            yield current
        except Exception as exc:
            current.status = "error"
            current.attributes["error_type"] = type(exc).__name__
            raise
        finally:
            current.duration_ms = round(
                (time.perf_counter() - current.started_at) * 1000, 3)
            self._stack.pop()
            _current_trace.reset(trace_token)
            _current_span.reset(span_token)

    def summary(self) -> dict:
        """汇总整棵树：span 数、错误数、token 总量、最慢一步。"""
        flat: list[Span] = []

        def walk(span: Span) -> None:
            flat.append(span)
            for child in span.children:
                walk(child)

        for root in self.roots:
            walk(root)
        slowest = max(flat, key=lambda s: s.duration_ms) if flat else None
        return {
            "trace_id": self.trace_id,
            "spans": len(flat),
            "errors": sum(1 for s in flat if s.status == "error"),
            "input_tokens": sum(s.attributes.get("input_tokens", 0)
                                for s in flat),
            "output_tokens": sum(s.attributes.get("output_tokens", 0)
                                 for s in flat),
            "slowest": slowest.name if slowest else None,
        }

    def export_json(self) -> str:
        def to_dict(span: Span) -> dict:
            return {"span_id": span.span_id, "parent_id": span.parent_id,
                    "name": span.name, "duration_ms": span.duration_ms,
                    "status": span.status, "attributes": span.attributes,
                    "children": [to_dict(c) for c in span.children]}

        return json.dumps({"trace_id": self.trace_id,
                           "roots": [to_dict(r) for r in self.roots]},
                          ensure_ascii=False, indent=2)


def fake_agent_run(tracer: Tracer) -> str:
    """假 Agent 一轮：模型调用 → 工具执行 → 模型收尾，中间一步失败。"""
    with tracer.span("agent.run", user_id="u1"):
        assert _current_trace.get() == tracer.trace_id
        with tracer.span("model.call", model="mock",
                         input_tokens=120, output_tokens=30,
                         api_key="sk-should-not-leak"):
            time.sleep(0.01)
        try:
            with tracer.span("tool.calculator"):
                raise RuntimeError("工具内部错误原文不该进响应")
        except RuntimeError:
            pass  # 失败收容：记 failed 步骤回填模型（02 篇），trace 留痕
        with tracer.span("model.call", model="mock",
                         input_tokens=80, output_tokens=20):
            time.sleep(0.005)
    return "完成"


def main() -> None:
    tracer = Tracer()
    assert fake_agent_run(tracer) == "完成"

    summary = tracer.summary()
    assert summary["spans"] == 4 and summary["errors"] == 1
    assert summary["input_tokens"] == 200
    assert summary["output_tokens"] == 50
    assert summary["slowest"] == "agent.run"

    root = tracer.roots[0]
    assert root.name == "agent.run" and root.parent_id == ""
    assert [c.name for c in root.children] == [
        "model.call", "tool.calculator", "model.call"]
    assert all(c.parent_id == root.span_id for c in root.children)
    failed = root.children[1]
    assert failed.status == "error"
    assert failed.attributes["error_type"] == "RuntimeError"
    assert root.duration_ms >= sum(c.duration_ms for c in root.children) - 1

    exported = tracer.export_json()
    assert "sk-should-not-leak" not in exported
    assert "[已脱敏]" in exported
    parsed = json.loads(exported)
    assert parsed["trace_id"] == tracer.trace_id
    # 运行结束 context 已还原，不串到下一个请求
    assert _current_trace.get() == ""

    print(f"断言通过：span 树、trace_id 贯穿、耗时/token 汇总、"
          f"错误显形与脱敏 {summary}")
    print("对照项目：app/observability/tracing.py、context.py、logging.py")


if __name__ == "__main__":
    main()
