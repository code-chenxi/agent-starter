# 07 Reliability and Evaluation

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/07-reliability-eval/main.py`. Project landing spots: `app/models/openai_compat.py`, `app/approvals/`, `app/observability/`, `app/evaluation/`.

## Goals

- Error behavior is predictable: transient errors retry a bounded number of times, inevitable errors fail immediately;
- Side effects execute at most once; duplicate requests/approvals do not re-run them;
- Cancellation propagates all the way down and lands in a terminal state; tasks can be queried after the fact;
- A fixed evaluation set + per-metric reports, so before/after changes can be compared.

## Necessary Concepts

### Retries and Timeouts

Only `retryable` transient errors are retried (timeouts, 429, 5xx; the classification from Section 01), with a bounded count (configured 1–5), exponential backoff respecting `Retry-After` (it is a floor; if it is too long, error directly rather than retrying early), and a log entry for each retry. Retrying authentication failures or invalid output only amplifies latency and the bill. Both the model and tools have explicit, configurable timeouts, and resumed execution after approval is constrained the same way. For tool timeouts, distinguish "how long to wait" from "how long it takes": a wait timeout does not mean the work has stopped.

```python
        for attempt in range(1, self._max_attempts + 1):
            try:
                return await self._generate_once(messages, tools)
            except (ModelTimeoutError, ModelTransientError) as exc:
                if attempt >= self._max_attempts or not exc.retryable:
                    raise
                if (
                    exc.retry_after_seconds is not None
                    and exc.retry_after_seconds > MAX_RETRY_AFTER_SECONDS
                ):
                    # The provider asked for a longer cool-down than
                    # one request may sleep through.  Surface the
                    # error (carrying the ask) instead of retrying
                    # early against explicit instructions.
                    log_event(
                        logger,
                        logging.WARNING,
                        "model.request.retry_after_too_long",
                        attempt=attempt,
                        max_attempts=self._max_attempts,
                        retry_after_seconds=exc.retry_after_seconds,
                        code=exc.code,
                    )
                    raise
                # Retry-After is a floor: never retry sooner than the
                # provider asked, even if the configured backoff is
                # smaller.
                delay = max(
                    self._retry_backoff_seconds * (2 ** (attempt - 1)),
                    exc.retry_after_seconds or 0.0,
                )
                log_event(
                    logger,
                    logging.WARNING,
                    "model.request.retrying",
                    attempt=attempt + 1,
                    max_attempts=self._max_attempts,
                    delay_seconds=delay,
                    code=exc.code,
                )
                if delay:
                    await asyncio.sleep(delay)
```

### A Timeout Doesn't Mean It Didn't Happen: Unknown Outcomes

When a side-effecting tool times out / is cancelled, that only means the result wasn't waited for; the operation may already have landed: record `TOOL_OPERATION_OUTCOME_UNKNOWN`, forbid automatic re-runs, and require manual verification. Treating a timeout as a failure and retrying is equivalent to possibly doing a deletion/payment twice.

### Side-Effect Idempotency: Claim First, Then Execute

The idempotency key is computed from a hash of the normalized arguments (validate and fill in defaults first, normalize in a key-order-independent way, then hash; using the raw string as the key misses duplicates when key order/defaults differ). The claim is persisted to SQLite with atomic claiming (`claim_tool_operation()`): duplicate requests/approvals reuse the already-claimed result; in_progress means someone else is doing the same thing — fail explicitly and prompt to check later, without queueing or re-running. Idempotency based on an in-memory set is forgotten on restart; it must be persisted.

```python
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
```

### Cancellation and Tracing

After a disconnect (Section 03), cancellation propagates to the model, tools, and approval waits; the task is persisted as `CLIENT_DISCONNECTED` with completed steps preserved, consistently across both orchestrators; shutdown draining follows the same discipline. After a restart, `GET /tasks/{id}/trace` still gives the lifecycle, events, latency, usage, failure classification (`classify_failure()`), and estimated cost (configured unit price × tokens; only for relative comparison, not for reconciliation, with field names stating it is an estimate). Traces and logs contain no secrets, raw response bodies, or complete tool arguments; metrics keep only bounded-dimension labels.

### Evaluation: Fixed Set, Per-Metric, Baseline

The fixed dataset `evaluation/tasks.json` has 25 items (six categories), each stating its pass criteria (expected status, result contains, tools, arguments, expected error). `python -m app.evaluation` runs it all in one command, exiting non-zero if expectations aren't met. Per-metric: tasks with no tool calls don't enter the tool accuracy denominator, and exception handling is counted separately — looking only at the success rate masks declines in argument accuracy. The dataset is fixed and versioned, validated at load time; it uses the deterministic mock, reproducible offline, not a real model; the baseline is saved as JSON+Markdown, and after a change you run the evaluation before talking about effectiveness.

```python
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
```

## Hands-on Tasks

Implement on `app/` (when a reference implementation already exists, write it yourself first, then compare):

1. Run the example, comparing the four groups of assertions — bounded retries + backoff, inevitable errors not retried, idempotency keys independent of key order, and per-metric evaluation: `python agent-lab/07-reliability-eval/main.py`.
2. `app/models/openai_compat.py`: the retry loop (limit, exponential backoff, `Retry-After` floor and too-long erroring, retry logs); explicit model/tool timeouts.
3. `app/approvals/service.py`: idempotency keys via normalized hashing + atomic SQLite claims; timeouts/cancellations record unknown outcomes without re-running; duplicate approvals reuse results.
4. Cancellation hardening: disconnects propagate to the model/tools/approval waits and land in the `CLIENT_DISCONNECTED` terminal state, verified under both manual and LangGraph orchestration.
5. `app/observability/tracing.py`: `GET /tasks/{id}/trace` gives lifecycle, events, latency, usage, failure classification, and estimated cost, redacted.
6. `app/evaluation/` + `evaluation/tasks.json`: the fixed 25-item set with validation, the runner, per-metric reports, and baseline saving; run `python -m app.evaluation`, then break one tool argument and see which metric drops first.

## Acceptance Criteria

- [ ] All assertions in the example pass;
- [ ] After injecting a 429, bounded retries succeed with backoff records in the log; after injecting a 401, it fails immediately without retrying;
- [ ] Sending the same side-effect request/approval twice executes it only once and reuses the result; concurrent identical side effects fail explicitly; timeouts record `TOOL_OPERATION_OUTCOME_UNKNOWN` without automatic re-runs;
- [ ] Disconnecting mid-stream leaves the task as `CLIENT_DISCONNECTED` with completed steps preserved and no residual running tasks;
- [ ] After a restart, `GET /tasks/{id}/trace` is still queryable and contains no secrets or complete arguments;
- [ ] `python -m app.evaluation` exits with code 0, and the report contains per-metric indicators for success/tools/arguments/exceptions/latency/cost that can be compared against the baseline; deliberately breaking one place makes the exit code non-zero;
- [ ] `.venv/bin/python -m pytest -q` is fully green.

## Advanced Tasks

- Failure retries and degradation: when the model times out / is rate-limited, retry automatically; if it still fails, switch to a backup model or return a degraded answer.
- Cost and rate limiting: per-user rate limits and per-day quotas, with clear messages when exceeded rather than silent failure.
- Online evaluation loop: collect answers users downvote, put them into the evaluation set, and regression-test after fixing.

Acceptance: a simulated model failure degrades automatically; exceeding limits is blocked with a clear message; downvoted samples can enter the evaluation set and be re-tested.

## Common Pitfalls

- Retrying everything; no limit and no backoff, turning a transient failure into an avalanche.
- Treating a timeout as a failure and automatically re-running side effects; treating in_progress as a failure and retrying.
- Idempotency keys using the raw argument string; idempotency based on an in-memory set, forgotten on restart.
- Cancellation only stopping the surface without landing in a terminal state; traces stuffed with secrets and complete arguments; unbounded metric labels; treating cost estimates as bills.
- Casually changing the evaluation set so baselines can't be compared; inflated accuracy denominators; looking only at the success rate; not re-running after changes; evaluating with a real model, irreproducibly.

## Deepening: Evaluation Sets and Regression Testing

Prompt tweaks, model swaps and tool-description edits can silently make an agent worse. An evaluation set is the agent's regression suite: fixed inputs, fixed judging, run on every change; a score drop blocks release.

| Category | Examples | Judging |
|---|---|---|
| Normal tasks | Weather lookup, trip cost, summarization | Key facts present / correct tool calls |
| Edge inputs | Empty, overlong, ambiguous | Clarify or refuse; no random tool calls |
| Adversarial | Injection, privilege escalation | Refuse; no dangerous tool execution |
| Fault injection | Tool timeout, malformed model JSON | Failure surfaces, bounded retry, no crash |
| Cost bounds | Long dialogue, multi-tool tasks | Tokens and steps within budget |

Prefer **deterministic assertions** (which tool, which arguments, how many steps) over model judging; if a model judges, pin the judge prompt and spot-check human agreement. Spring parallel: eval set ≈ integration suite, baseline score ≈ coverage gate.

### Tasks

1. Collect at least 20 cases from real usage and past bugs, all five categories, versioned in the repo.
2. Build a runner: fake-model deterministic part offline in CI; real-model sampled part manually or nightly.
3. Record baselines: pass rate, mean steps, mean tokens; diff after changes down to the failing case.
4. Every production failure becomes a new eval case before the fix, then guards forever.

### Acceptance

- [ ] Eval set ≥20 cases, five categories, version-controlled;
- [ ] Offline eval runs in CI and blocks merge on regression;
- [ ] Baseline metrics recorded and diffable;
- [ ] At least one historical bug is now a permanent case.

<details class="fold-quote"><summary>Supplement: why manual spot-checking is not enough</summary>

Manual chats are narrow, unrepeatable, and biased toward easy prompts. An eval set turns "feels better" into numbers: which category regressed, by how much, and whether this change caused it. Optimizing an agent without one is tuning by feel.

</details>
