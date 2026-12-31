# 02 Tool Calling and the Agent Loop

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/02-tool-loop/main.py`. Project landing spots: `app/agent/`, `app/tools/`, `app/approvals/`.

## Goals

- Hand-implement a multi-step tool loop without a framework, with a step limit;
- Tool calls and results correspond one-to-one via `tool_call_id`;
- Tools outside the allowlist / unknown tools are rejected before execution; tool failures are contained as failed steps;
- High-risk tools pause and wait for external approval; the model cannot approve itself, and approval is idempotent.

## Necessary Concepts

### What One Round Does

Conversation + tool list go to the model → the model gives a final answer or names a tool to call → check eligibility, execute, backfill the result → ask the model again, until it answers or the limit is exceeded. The project implementation is `AgentLoop.stream()` in `app/agent/loop.py` (`run()` collects the events); the contracts are in `app/agent/models.py`: `AgentEvent`, `ToolExecutionStep`, `AgentRunResult`. Acceptance looks at the `steps` details and the model call count, not at whether the final answer looks right — making up a plausible-sounding answer to bluff through is exactly what must be prevented.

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

### Step Limit and Backfill Rules

`max_steps` (`AGENT_AGENT_MAX_STEPS`, 1–20) counts **model call rounds**, and the final answer also takes a round; exceeding the limit returns `AGENT_MAX_STEPS_EXCEEDED`. There are also limits on the number of tool calls per round and on argument/result character counts (`app/agent/runtime.py`), preventing a single round from running away and the context from exploding. The backfill order is a hard rule: first the assistant's tool_calls, then append the tool results one by one with the same `tool_call_id`; usage must be accumulated each round (`add_usage()`), otherwise the cost only has the last round left.

### Allowlist and Argument Validation

`allowed_tools` is set when the loop is constructed; if a tool the model names does not exist or is not on the allowlist, it is rejected before execution, recorded as a failed step, and the handler is not called. Only filtering the schema shown to the model is not enough; it must be checked again before execution. Arguments are validated by the registry's parameter model (`extra="forbid"`); unknown tools / invalid arguments / execution failures each have stable error codes. `calculator` evaluates with an `ast` allowlist of nodes, never `eval`.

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

### Failure Containment

When a tool throws an exception or its arguments are invalid: record a failed step and backfill the error to the model so it can change course, without penetrating through as a 500; the raw exception text does not leak out. Logs record only argument keys, not values. The response's old fields (`tool`/`args`/`result`) are kept, and new fields are only added.

### Approval: High-Risk Actions Pause First

Side-effecting tools such as `delete_record` pause before execution: the task becomes `awaiting_approval`, the approval record is persisted to SQLite, and it waits for `POST /approvals/{id}/approve|reject`. Four rules: the model cannot approve itself; execution uses the tool name and arguments saved at pause time; atomic claiming, so repeated approvals take effect only once; approvals have a TTL (`AGENT_APPROVAL_TTL_SECONDS`), and an expired approval / an already-finished task returns `TOOL_APPROVAL_STALE` without running it belatedly.

## Hands-on Tasks

Implement on `app/` (when a reference implementation already exists, write it yourself first, then compare):

1. Run the example: `python agent-lab/02-tool-loop/main.py`; change decide into a three-step tool chain and confirm the steps pair with call_ids; then make it call tools infinitely and watch the step limit stop it.
2. `app/tools/registry.py` + `builtin.py`: `ToolRegistry` registers five tools with typed parameter models — `calculator`, `make_todo`, `word_count`, `convert_units`, `delete_record` (marked `requires_approval`).
3. `app/agent/loop.py` + `runtime.py`: implement the bounded loop — call the model → validate → allowlist → argument validation → execute (with timeout) → backfill by `tool_call_id` → accumulate usage; exceeding the limit stops and errors.
4. Failure containment: unknown / outside-allowlist / invalid arguments / execution exceptions all become failed steps backfilled to the model, with error codes `TOOL_NOT_FOUND` / `TOOL_NOT_ALLOWED` / the argument error code / `TOOL_EXECUTION_FAILED` respectively.
5. `app/approvals/service.py`: approvals persisted to the database, atomic claiming, idempotency, TTL expiry invalidation; wire up `POST /approvals/{id}/approve|reject`.
6. Wire into `POST /agent` to expose steps and the model call count; structured logs carry request_id, step, tool, status, latency, and stop reason.

## Acceptance Criteria

- [ ] All assertions in the example pass;
- [ ] For `curl -s -X POST http://127.0.0.1:8000/agent -H "content-type: application/json" -d '{"text":"multi 23*4 -> review plan"}'`, the steps are in order calculator (92) → make_todo, with call_ids pairing with the tool results;
- [ ] A tool outside the allowlist is rejected and its handler is not called (proven with a counter/log); reaching the step limit returns `AGENT_MAX_STEPS_EXCEEDED`;
- [ ] Tool exceptions and invalid arguments become failed steps; the service does not crash, and the response contains no raw exception text;
- [ ] After sending `delete 1`, the task stops at `awaiting_approval` and has not executed; approving twice in a row executes only once; approving after expiry returns `TOOL_APPROVAL_STALE`;
- [ ] `.venv/bin/python -m pytest -q` is fully green.

## Advanced Tasks

- Multi-tool orchestration: a task needs to chain 3 or more tools (with dependencies), and the Agent can arrange the order itself.
- Approval flow: dangerous tools (write, delete, send) pause before execution to wait for human approval; if rejected, skip and explain.
- Loop limits and circuit breaking: if steps, total time, or total tokens exceed any limit, stop and return the completed portion.

Acceptance: a complex task runs through in one round; dangerous operations do not execute without approval; deliberately making the Agent spin in circles gets circuit-broken.

## Common Pitfalls

- A loop with no limit; understanding the limit as the number of tools rather than model call rounds.
- Backfilling results without `tool_call_id`, or putting tool before assistant.
- Executing first and checking legality later; the allowlist only filtering the schema without checking execution; using `eval` for the calculator.
- Tool exceptions penetrating through as 500s or leaking the original text; logs recording argument values; changing the response by deleting old fields.
- Letting the model approve itself; approvals stored only in memory; reassembling arguments at approval time; executing anyway after expiry; non-idempotent approval.
