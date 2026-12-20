# Week 10: Reliability and observability

Period: 2026-12-19. Budget: 3–4 hours.
Goal: make retries, tool timeouts, duplicate side effects, cancellation, and
task traces predictable across both orchestration modes.

**Status: Complete.** All five tasks and six acceptance checks passed on
2026-12-19 with **226 offline tests**.

## Tasks

- [x] W10-T01（[Issue #147](https://github.com/code-chenxi/agent-starter/issues/147) /
  [PR #152](https://github.com/code-chenxi/agent-starter/pull/152)）Add bounded,
  configurable model retries with exponential backoff.
- [x] W10-T02（[Issue #148](https://github.com/code-chenxi/agent-starter/issues/148) /
  [PR #153](https://github.com/code-chenxi/agent-starter/pull/153)）Enforce tool
  timeouts and persist atomic idempotency claims for side-effect tools.
- [x] W10-T03（[Issue #149](https://github.com/code-chenxi/agent-starter/issues/149) /
  [PR #154](https://github.com/code-chenxi/agent-starter/pull/154)）Add
  restart-safe task traces, failure classes, and configurable cost estimates.
- [x] W10-T04（[Issue #150](https://github.com/code-chenxi/agent-starter/issues/150) /
  [PR #155](https://github.com/code-chenxi/agent-starter/pull/155)）Harden
  cancellation for manual and LangGraph execution.
- [x] W10-T05（[Issue #151](https://github.com/code-chenxi/agent-starter/issues/151) /
  [PR #156](https://github.com/code-chenxi/agent-starter/pull/156)）
  Rerun the fixed evaluation and document the Week 10 baseline.

## Acceptance

- [x] Model and tool calls have explicit timeouts; only transient model errors
  retry within a validated maximum.
- [x] Retry attempts are bounded, logged, and mapped to stable public errors.
- [x] Duplicate requests and repeated approval calls execute a persisted
  side-effect operation at most once.
- [x] Client disconnects cancel both orchestrators, persist
  `CLIENT_DISCONNECTED`, and leave no residual tasks.
- [x] `GET /tasks/{id}/trace` exposes lifecycle, model, and tool events,
  durations, usage, model calls, failure class, and estimated cost after
  restart.
- [x] The fixed evaluation has no behavioral regression against Week 6.

## Reliability Behavior

### Retries and Timeouts

`AGENT_MODEL_MAX_ATTEMPTS` limits retries to 1–5 attempts.
`AGENT_MODEL_RETRY_BACKOFF_SECONDS` controls exponential backoff. Only timeouts
and transient provider responses are retryable; authentication failures and
invalid model output fail immediately.

Every tool execution, including actions resumed after human approval, receives
`AGENT_TOOL_TIMEOUT_SECONDS`, which defaults to 10 seconds. Manual and LangGraph
runs share the same execution primitive, so a timeout becomes a failed
`TOOL_TIMEOUT` step and HTTP 504 without exposing raw exception text.

Post-plan hardening moved approval execution onto the same async registry path.
Approved synchronous and asynchronous handlers now honor the configured
timeout, and timeout failures persist both the approval and task as failed with
`TOOL_TIMEOUT`. Repeated requests for a timed-out side effect reuse the failed
idempotency record instead of invoking the handler again.

A timeout bounds how long the caller waits, not necessarily the work: a
synchronous handler runs in a worker thread that neither timeout nor
cancellation can terminate, so it may still land its side effect after the
timeout is reported (an async handler may also have acted before the
timeout). A timed-out side effect is therefore recorded as an unknown
outcome, not a known failure: approval, task, and idempotency claim fail
with `TOOL_OPERATION_OUTCOME_UNKNOWN` and a verify-before-retrying message,
the claim stays terminal so the effect is never re-executed, and an
identical retry replays the unknown outcome. Cancelling an approved
side-effect execution records the same unknown outcome on the operation
claim while the approval and task remain `CLIENT_DISCONNECTED`. The late
completion or failure of an abandoned synchronous handler is logged (tool
name and outcome only). Registering a `side_effect` tool without
`requires_approval` fails fast, since only the approval path claims an
idempotency record.

### Side-effect Idempotency

Side-effect tools receive an operation key derived from the tool name and
canonical arguments. SQLite atomically inserts the first `in_progress` claim.
Completed results are stored and reused by later approvals or duplicate
requests; a failed side effect is never silently executed again. The approval
claim and side-effect claim are separate persistence boundaries, but both are
atomic and survive process restarts.

### Cancellation

`stream_with_disconnect` cancels its producer when an SSE client goes away.
The cancellation crosses service, manual loop or LangGraph stream, model call,
tool call, and persistence cleanup. `AgentExecutionStore` records
`CLIENT_DISCONNECTED`; LangGraph closes its async stream in `finally`.

Post-plan hardening also settles an in-flight approved tool when its request is
cancelled. The approval, parent task, and side-effect idempotency claim move to
terminal failed states with `CLIENT_DISCONNECTED` in one transaction, so a
retry cannot remain stuck in `executing` or repeat the same side effect.

### Traces and Failure Classes

Traces are derived from persisted task rows rather than memory-only state, so
completed, failed, and awaiting-approval tasks remain inspectable after a
restart. Stable classes distinguish model timeout, provider failure, invalid
model output, tool timeout, tool failure, approval rejection, disconnect,
persistence, step limit, and internal errors.

Streamed domain failures retain their validated run result when they reach the
execution store, so failed tasks keep the model call count, token usage, and
steps that produced the error instead of collapsing to empty metrics.
The same continuity now applies when a later model call fails: the streamed
result preserves the successful earlier calls, accumulated usage, and completed
tool steps for persisted task traces in both orchestrators.

Cost is calculated from accumulated prompt and completion tokens using:

- `AGENT_PROMPT_COST_PER_MILLION` (default `0.50`);
- `AGENT_COMPLETION_COST_PER_MILLION` (default `1.50`).

These are configurable estimates, not provider billing records. Traces never
include API keys, raw upstream response bodies, or full tool arguments.

## Run and Verify

```bash
.venv/bin/python -m pytest -q
```

Run one task and inspect its trace:

```bash
.venv/bin/python -m uvicorn app:app --reload

curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 6*7"}'

curl -s http://127.0.0.1:8000/tasks/<task_id>/trace
```

Regenerate the fixed evaluation:

```bash
.venv/bin/python -m app.evaluation \
  --json-output /tmp/week10-evaluation.json \
  --markdown-output /tmp/week10-evaluation.md
```

Verification on 2026-12-19:

- `226 passed`, fully offline.
- Fixed evaluation: `25/25`, with no change to tool, argument, exception, token,
  or cost metrics relative to Week 6.
- Saved comparison:
  `docs/reports/week10-evaluation.md` and
  `docs/reports/week10-evaluation.json`.

## Current Limits

- Idempotency covers registered side-effect tools and their human-approval
  path; it is not a general HTTP request replay cache.
- A synchronous handler cannot be forcibly terminated by timeout or
  cancellation; after a side-effect timeout the effect may still land, so
  the recorded outcome is unknown and must be verified manually before any
  retry with different arguments.
- Concurrent identical side effects while the first claim is still
  `in_progress` fail explicitly instead of waiting for completion.
- Cost uses configured token prices and does not include provider-specific
  discounts, cached tokens, reasoning tokens, or transport charges.
- Trace model-call entries are reconstructed from the persisted call count;
  individual retry-attempt payloads remain in structured logs rather than the
  task row.
