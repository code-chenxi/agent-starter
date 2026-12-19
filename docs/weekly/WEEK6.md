# Week 6: Tool expansion, approvals, and evaluation

Period: 2026-12-19. Budget: 4–5 hours.
Goal: expand the safe tool surface, require persisted human approval for a
high-risk action, and make Agent quality measurable with a fixed offline suite.

**Status: Complete.** All five tasks and six acceptance checks passed on
2026-12-19 with **124 offline tests**.

## Tasks

- [x] W06-T01（[Issue #107](https://github.com/code-chenxi/agent-starter/issues/107) /
  [PR #112](https://github.com/code-chenxi/agent-starter/pull/112)）Add safe
  `word_count` and `convert_units` tools with typed argument validation.
- [x] W06-T02（[Issue #108](https://github.com/code-chenxi/agent-starter/issues/108) /
  [PR #113](https://github.com/code-chenxi/agent-starter/pull/113)）Add a
  high-risk `delete_record` tool, persisted approval workflow, approve/reject
  endpoints, idempotency, and migration of existing databases.
- [x] W06-T03（[Issue #109](https://github.com/code-chenxi/agent-starter/issues/109) /
  [PR #114](https://github.com/code-chenxi/agent-starter/pull/114)）Create and
  validate a fixed 25-task evaluation dataset.
- [x] W06-T04（[Issue #110](https://github.com/code-chenxi/agent-starter/issues/110) /
  [PR #115](https://github.com/code-chenxi/agent-starter/pull/115)）Build the
  deterministic evaluation runner, report writers, and Week 6 baseline.
- [x] W06-T05（[Issue #111](https://github.com/code-chenxi/agent-starter/issues/111) /
  [PR #116](https://github.com/code-chenxi/agent-starter/pull/116)）Verify the
  complete suite offline and document tools, approvals, evaluation, and
  verification.

## Acceptance

- [x] At least 20 fixed evaluation tasks exist; the dataset contains 25 tasks.
- [x] Every task defines an explicit pass standard for status, result, tools,
  arguments, and expected errors where applicable.
- [x] `python -m app.evaluation` runs the complete dataset automatically.
- [x] Reports record task success, tool selection, argument accuracy, exception
  handling, latency, token usage, and configurable token cost.
- [x] High-risk tools pause before execution and require human approval stored in
  SQLite; the model cannot self-approve.
- [x] The Week 6 baseline is saved in `docs/reports/week6-baseline.json` and
  `docs/reports/week6-baseline.md`.

## Tool Surface

`build_default_registry()` registers five typed tools:

- `calculator`: finite arithmetic over `+`, `-`, `*`, and `/`.
- `make_todo`: create a pending todo item.
- `word_count`: count English words and Chinese characters.
- `convert_units`: convert compatible length, mass, and temperature units.
- `delete_record`: simulated side effect gated by human approval.

Every tool has a Pydantic arguments model. Unknown tools, disallowed tools,
invalid arguments, and execution failures become stable step error codes rather
than raw exceptions.

## Approval Workflow

The Agent Loop never executes a tool whose registry entry has
`requires_approval=True`. Instead it records a `pending_approval` step, marks the
task `awaiting_approval`, and creates a persisted `tool_approvals` record.

```bash
.venv/bin/python -m uvicorn app:app --reload

curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"delete record-42"}'
# Copy approval_id from the response.

curl -s http://127.0.0.1:8000/approvals/<approval_id>
curl -s -X POST http://127.0.0.1:8000/approvals/<approval_id>/approve
# Or reject it with: POST /approvals/<approval_id>/reject
```

Approval claims are atomic. Repeating approve or reject on an already decided
record is idempotent and does not execute the side effect twice. Rejection marks
the approval and task as rejected.

Post-plan hardening ties approval execution to task state. A pending approval
is claimed only while its task is still `awaiting_approval`; a stale approval
becomes `failed` with `TOOL_APPROVAL_STALE` and never invokes the tool.

## Evaluation Design

`evaluation/tasks.json` is versioned and validated at load time. Its 25 tasks
cover six categories:

| Category | Tasks | Purpose |
| --- | ---: | --- |
| `simple` | 3 | Plain conversational responses |
| `tool_selection` | 8 | Correct tool and arguments |
| `multi_step` | 3 | Tool result forwarded into a later call |
| `approval` | 1 | High-risk action pauses safely |
| `anomalous` | 6 | Bad arguments and unsafe calculations |
| `failure` | 4 | Unknown tool, timeout, provider outage, invalid model output |

Normal scenarios use `MockModelClient`. Failure scenarios use a deterministic
scenario client that injects unknown-tool calls, `ModelTimeoutError`,
`ModelTransientError`, and invalid model output. Each result is checked against
its expected status, error code, ordered tool calls, normalized arguments, and
final text.

The runner reports all-task success and narrower tool, argument, and exception
denominators so tasks without tool calls do not inflate tool accuracy. Cost is:

```text
(prompt_tokens * prompt_usd_per_million
 + completion_tokens * completion_usd_per_million) / 1_000_000
```

The baseline uses illustrative rates of `$0.50` per million prompt tokens and
`$1.50` per million completion tokens. Both rates are configurable.

## Run and Verify

Run the full offline test suite:

```bash
.venv/bin/python -m pytest -q
```

Run the fixed evaluation and regenerate reports:

```bash
.venv/bin/python -m app.evaluation \
  --json-output docs/reports/week6-baseline.json \
  --markdown-output docs/reports/week6-baseline.md
```

Override token prices when comparing providers:

```bash
.venv/bin/python -m app.evaluation \
  --prompt-cost-per-million 0.15 \
  --completion-cost-per-million 0.60 \
  --json-output /tmp/evaluation.json \
  --markdown-output /tmp/evaluation.md
```

Verification on 2026-12-19:

- `124 passed`, with only the existing Starlette/httpx deprecation warning.
- All 25 evaluation tasks passed.
- Tool selection `19/19`, argument accuracy `19/19`, exception handling `10/10`.
- The runner exits non-zero if any fixed task misses its expected outcome.
