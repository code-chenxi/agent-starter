# 02 工具调用与 Agent 循环

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`agent-lab/02-tool-loop/main.py`。项目落点：`app/agent/`、`app/tools/`、`app/approvals/`。

## 目标

- 不用框架手工实现多步工具循环，有步数上限；
- 工具调用与结果用 `tool_call_id` 一一对应；
- 白名单外/未知工具执行前拒绝；工具失败收容为失败步骤；
- 高风险工具暂停等外部审批，模型不能自批，审批幂等。

## 必要概念

### 一圈在做什么

对话+工具清单给模型 → 模型给最终回答或点名调工具 → 审资格、执行、回填结果 → 再问模型，直到回答或超限。项目本体是 `app/agent/loop.py` 的 `AgentLoop.stream()`（`run()` 收齐事件）；契约在 `app/agent/models.py`：`AgentEvent`、`ToolExecutionStep`、`AgentRunResult`。验收看 `steps` 明细与模型调用计数，不看最终回答像不像——编一句像样的回答蒙混过关正是要防的。

```python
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
```

### 步数上限与回填规则

`max_steps`（`AGENT_AGENT_MAX_STEPS`，1–20）数的是**模型调用轮次**，最终回答也占一轮；超限返回 `AGENT_MAX_STEPS_EXCEEDED`。另有每轮工具调用数、参数/结果字符数上限（`app/agent/runtime.py`），防单轮失控与上下文爆炸。回填顺序是硬规则：先 assistant 的 tool_calls，再逐个追加带相同 `tool_call_id` 的 tool 结果；每轮用量要累计（`add_usage()`），否则成本只剩最后一轮。

### 白名单与参数校验

循环构造时定 `allowed_tools`；模型点名的工具不存在或不在白名单，执行前拒绝、记失败步骤、处理器不被调用。只过滤给模型看的 schema 不够，执行前必须再查。参数经注册表参数模型校验（`extra="forbid"`）；未知工具/非法参数/执行失败各有稳定错误码。`calculator` 用 `ast` 白名单节点求值，绝不用 `eval`。

```python
    try:
        if call.name not in registry.names():
            error_code = "TOOL_NOT_FOUND"
            error_message = "tool is not registered"
        elif call.name not in allowed_tools:
            error_code = "TOOL_NOT_ALLOWED"
            error_message = "tool is not allowed for this agent"
        else:
            spec = registry.get(call.name)
            if spec.requires_approval:
                # Validate before parking: an approval for missing,
                # invalid, or extra arguments could only fail after a
                # human reviewed it.  Raising here yields a failed
                # step fed back to the model, with no approval created.
                # Keep the validated return value rather than the raw
                # model arguments: validators, coercion, and defaults
                # must be applied before human review, not again on
                # the way out after approval.
                recorded_source = spec.validated_values(call.arguments)
```

### 失败收容

工具抛异常或参数非法：记失败步骤、把错误回填模型让它改道，不穿透成 500；原始异常文本不外泄。日志只记参数键不记值。响应旧字段（`tool`/`args`/`result`）保留，新字段只增补。

### 审批：高风险动作先暂停

`delete_record` 等有副作用工具执行前暂停：任务变 `awaiting_approval`，审批记录落 SQLite，等 `POST /approvals/{id}/approve|reject`。四条纪律：模型不能自批；执行用暂停时存下的工具名与参数；原子认领、重复批准只生效一次；审批有 TTL（`AGENT_APPROVAL_TTL_SECONDS`），过期/任务已结束返回 `TOOL_APPROVAL_STALE` 不补跑。

## 动手任务

在 `app/` 上实现（已有参考实现时先自己写再对照）：

1. 跑示例：`python agent-lab/02-tool-loop/main.py`；把 decide 改成三步工具链，确认 steps 与 call_id 配对；再让它无限调工具，看步数上限停机。
2. `app/tools/registry.py` + `builtin.py`：`ToolRegistry` 注册五个带类型参数模型的工具——`calculator`、`make_todo`、`word_count`、`convert_units`、`delete_record`（标 `requires_approval`）。
3. `app/agent/loop.py` + `runtime.py`：实现有界循环——调模型→校验→白名单→参数校验→执行（带超时）→按 `tool_call_id` 回填→累计用量；超限停机报错。
4. 失败收容：未知/白名单外/非法参数/执行异常都变失败步骤回填模型，错误码分别为 `TOOL_NOT_FOUND` / `TOOL_NOT_ALLOWED` / 参数错误码 / `TOOL_EXECUTION_FAILED`。
5. `app/approvals/service.py`：审批落库、原子认领、幂等、TTL 过期作废；接 `POST /approvals/{id}/approve|reject`。
6. 接入 `POST /agent` 暴露 steps 与模型调用计数；结构化日志带 request_id、步骤、工具、状态、耗时、停止原因。

## 验收标准

- [ ] 示例断言全过；
- [ ] `curl -s -X POST http://127.0.0.1:8000/agent -H "content-type: application/json" -d '{"text":"multi 23*4 -> review plan"}'` 的 steps 依次是 calculator（92）→ make_todo，call_id 与 tool 结果配对；
- [ ] 白名单外工具被拒绝且处理器未被调用（用计数/日志证明）；步数到上限返回 `AGENT_MAX_STEPS_EXCEEDED`；
- [ ] 工具异常与非法参数变成失败步骤，服务不崩、响应无原始异常文本；
- [ ] 发 `delete 1` 后任务停在 `awaiting_approval` 且未执行；连续批准两次只执行一次；过期后批准返回 `TOOL_APPROVAL_STALE`；
- [ ] `.venv/bin/python -m pytest -q` 全绿。

## 进阶任务

- 多工具编排：一个任务需要串联 3 个以上工具（含依赖关系），Agent 能自己排顺序。
- 审批流：危险工具（写、删、发）执行前暂停等人工批准，拒绝则跳过并说明。
- 循环上限与熔断：步数、总耗时、总 token 任一超限就停，并返回已完成部分。

验收：复杂任务一轮跑通；危险操作未批准不执行；故意让 Agent 打转能被熔断。

## 常见坑

- 循环无上限；把上限理解成工具个数而非模型调用轮次。
- 结果不带 `tool_call_id` 回填，或先 tool 后 assistant。
- 先执行再判合法；白名单只过滤 schema 不查执行；用 `eval` 做计算器。
- 工具异常穿透成 500 或泄露原文；日志记参数值；改响应删旧字段。
- 让模型自批；审批只存内存；批准时重拼参数；过期照样执行；审批不幂等。
