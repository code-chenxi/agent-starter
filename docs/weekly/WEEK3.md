# Week 3: Build an Agent Loop from scratch

Period: 2026-12-19. Budget: 3–4 hours.
Goal: execute multi-step tool tasks without an Agent framework, with clear limits,
correlation, and inspectable logs.

**Status: Complete.** All five tasks and six acceptance checks passed on 2026-12-19.

## Tasks

- [x] W03-T01（[Issue #77](https://github.com/code-chenxi/agent-starter/issues/77) /
  [PR #82](https://github.com/code-chenxi/agent-starter/pull/82)）Define serializable
  run, step, stop-reason, and model-output contracts.
- [x] W03-T02（[Issue #78](https://github.com/code-chenxi/agent-starter/issues/78) /
  [PR #83](https://github.com/code-chenxi/agent-starter/pull/83)）Implement the
  framework-free bounded loop, tool allow-list, and call/result correlation.
- [x] W03-T03（[Issue #79](https://github.com/code-chenxi/agent-starter/issues/79) /
  [PR #84](https://github.com/code-chenxi/agent-starter/pull/84)）Integrate the loop
  into `POST /agent` and expose step results.
- [x] W03-T04（[Issue #80](https://github.com/code-chenxi/agent-starter/issues/80) /
  [PR #85](https://github.com/code-chenxi/agent-starter/pull/85)）Contain tool
  failures, enforce the step limit, and emit structured execution logs.
- [x] W03-T05（[Issue #81](https://github.com/code-chenxi/agent-starter/issues/81) /
  [PR #86](https://github.com/code-chenxi/agent-starter/pull/86)）Complete Week 3
  verification and documentation.

## Acceptance

- [x] The Agent completes sequential calculator → todo tasks (two tool calls).
- [x] Assistant `tool_calls` and `tool` messages are paired by `tool_call_id`.
- [x] Unknown or non-allow-listed tools are rejected before execution.
- [x] Reaching `max_agent_steps` stops the loop and returns
  `AGENT_MAX_STEPS_EXCEEDED`.
- [x] Tool exceptions and invalid arguments become recorded failed steps rather
  than crashing the service or leaking raw exception text.
- [x] Structured JSON logs contain `request_id`, step, call ID, tool, argument keys,
  status, duration, and stop reason.

## Implementation Notes

- `app/agent/loop.py` owns only the turn loop: call the model, validate its result,
  execute allowed tools, append correlated tool messages, and repeat.
- `app/agent/models.py` is the serializable boundary between the loop and API.
  Completed, rejected, and failed steps have explicit invariants.
- `app/agent/service.py` translates a completed run into the public response and
  turns recorded failures or an exhausted step budget into stable errors.
- Model calls and tool executions remain separate dependencies, so the complete
  flow runs with `MockModelClient` and deterministic tests.
- The response keeps legacy `tool`, `args`, and `result` fields and adds
  `request_id`, `steps`, `model_calls`, and accumulated `usage`.

## Run and Verify

```bash
.venv/bin/python -m uvicorn app:app --reload
```

Try each path:

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 12*8+5"}'

curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> plan review"}'
```

The second request executes `calculator`, passes `92` to `make_todo`, and returns
three correlated entries: two tool steps plus the final model answer.

```bash
.venv/bin/python -m pytest -q
```

Verification on 2026-12-19: **70 passed**, fully offline. Logs can be inspected
with standard pytest `caplog` tests in `tests/test_agent_loop.py`.
