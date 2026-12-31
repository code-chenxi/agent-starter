# 运行：python agent-lab/02-tool-loop/main.py
"""阶段 3 Agent 开发 · 02：工具调用与 Agent 循环（纯标准库）。

改编 weekly-lab/week03 + week06：有界循环、白名单执行前审查、
tool_call_id 配对回填、工具失败收容、高风险工具暂停等审批且
批准只执行一次。对应项目：app/agent/loop.py 的 AgentLoop、
app/tools/registry.py 的 ToolRegistry、app/approvals/service.py
的 ApprovalService。
"""

from dataclasses import dataclass, field

DANGEROUS = {"delete_record"}


@dataclass
class Step:
    call_id: str
    tool: str
    status: str  # completed / failed / awaiting_approval
    result: str = ""


@dataclass
class Run:
    steps: list[Step] = field(default_factory=list)
    final: str | None = None
    pending: tuple[str, str, dict] | None = None  # (call_id, tool, args)


def run_loop(decide, tools: dict, allowed: set[str],
             max_steps: int = 6, approved: bool = False) -> Run:
    """decide(messages) 返回 ("tool", call_id, 名称, 参数) 或 ("final", 文本)。

    步数上限数的是模型调用轮次，最终回答也占一轮。
    """
    messages: list[dict] = []
    run = Run()
    for _ in range(max_steps):
        action = decide(messages)
        if action[0] == "final":
            run.final = action[1]
            return run
        _, call_id, name, arguments = action
        # 先追加 assistant 调用，再追加 tool 结果，顺序不能反
        messages.append({"role": "assistant", "tool_call_id": call_id,
                         "tool": name})
        if name not in allowed:  # 白名单：执行前拒绝，处理器不被调用
            step = Step(call_id, name, "failed", "TOOL_NOT_ALLOWED")
        elif name in DANGEROUS and not approved:
            # 高风险：暂停等外部审批，模型自己说「已批准」不算数
            run.pending = (call_id, name, arguments)
            run.steps.append(Step(call_id, name, "awaiting_approval"))
            return run
        else:
            try:
                step = Step(call_id, name, "completed",
                            str(tools[name](**arguments)))
            except Exception:
                # 失败收容为步骤并回填模型，让它有机会改道，不崩服务
                step = Step(call_id, name, "failed", "TOOL_EXECUTION_FAILED")
        run.steps.append(step)
        messages.append({"role": "tool", "tool_call_id": call_id,
                         "content": step.result})
    raise RuntimeError("AGENT_MAX_STEPS_EXCEEDED")


def main() -> None:
    executed: list[str] = []
    tools = {
        "calculator": lambda expr: executed.append(expr) or "101",
        "make_todo": lambda text: f"todo: {text}",
        "delete_record": lambda record_id: executed.append(record_id)
        or "deleted",
    }
    allowed = {"calculator", "make_todo", "delete_record"}

    def decide(messages):
        tool_results = [m for m in messages if m["role"] == "tool"]
        if not tool_results:
            return ("tool", "call-1", "calculator", {"expr": "12*8+5"})
        if len(tool_results) == 1:
            return ("tool", "call-2", "make_todo",
                    {"text": f"结果 {tool_results[0]['content']}"})
        return ("final", "完成")

    run = run_loop(decide, tools, allowed)
    assert run.final == "完成" and len(run.steps) == 2
    assert [s.call_id for s in run.steps] == ["call-1", "call-2"]

    # 白名单外工具：拒绝且不执行
    run = run_loop(
        lambda m: ("tool", "c9", "shell", {}) if not m else ("final", "x"),
        tools, allowed)
    assert run.steps[0].status == "failed" and executed == ["12*8+5"]

    # 高风险工具：未批准先暂停；批准后用存下的参数执行一次
    def delete_decide(messages):
        if not messages:
            return ("tool", "c-del", "delete_record", {"record_id": "r1"})
        return ("final", "已删除")

    paused = run_loop(delete_decide, tools, allowed)
    assert paused.pending is not None and "r1" not in executed
    resumed = run_loop(delete_decide, tools, allowed, approved=True)
    assert resumed.final == "已删除" and executed.count("r1") == 1

    # 步数上限：无限调工具被拦住
    try:
        run_loop(lambda m: ("tool", "cx", "calculator", {"expr": "1"}),
                 tools, allowed, max_steps=3)
    except RuntimeError:
        pass
    else:
        raise AssertionError("无限循环应被步数上限拦住")
    print("断言通过：两步工具链、白名单、审批暂停/恢复、步数上限")
    print("对照项目：app/agent/loop.py 的 AgentLoop.stream 与审批服务")


if __name__ == "__main__":
    main()
