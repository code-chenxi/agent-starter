# 10 Multi-Tool Orchestration and Parallel Calls

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/10-multi-tool-parallel/main.py`, run: `python agent-lab/10-multi-tool-parallel/main.py`. Project landing spots: `app/agent/loop.py`, `app/tools/registry.py`.

## Goals

- When one round contains multiple tool calls, distinguish which can run concurrently and which must wait for prerequisites;
- Independent tools execute concurrently; results are backfilled in the original call order, paired one-to-one by `tool_call_id`;
- Dependent tools run serially after their prerequisites, with validated prerequisite results injected into downstream arguments;
- A single tool failure doesn't sink the whole batch; when a prerequisite fails, downstream calls are skipped visibly instead of running on empty input;
- The orchestration graph the model proposes (dependencies) is validated first: unknown dependencies and cycles are rejected before execution.

Where the through-line principles land in this chapter: **the orchestration graph is also model output — untrusted** — dependencies, allowlist, and arguments are all reviewed before execution; **failures must be visible** — every call reaches an explicit terminal state (completed/failed/skipped), with no "unknown whether it ran" limbo.

## Necessary Concepts

### Why parallel: latency adds up serially

Chapter 02's loop calls one tool per round: weather 300ms, traffic 300ms, calendar 300ms — serially that's 900ms before counting the model itself. A real agent often names three to five mutually independent tools in one round; running them all serially makes users wonder if it hung. Mainstream model APIs support returning multiple tool_calls in one round precisely for this: the model lists everything it needs at once, and the execution layer runs them concurrently and backfills together.

But parallel doesn't mean blindly concurrent. Two constraints shape execution:

1. **Dependency constraints**: the summary tool needs the weather and traffic results, so it must wait for them;
2. **Side-effect constraints**: two write operations concurrently modifying the same data produce unpredictable results; dangerous tools also wait for approval (chapter 11) and must not sneak through inside a concurrent batch.

So the execution layer's job is: given a batch of calls plus dependencies, compute "which groups can run concurrently, with groups serial between each other" — topological layering.

Java comparison: this is the classic `CompletableFuture` playbook — independent tasks via `supplyAsync`, `thenCombine` waiting on multiple prerequisites, `allOf` joining. The difference: in Java the dependency graph is hard-coded by the programmer; in an agent the model improvises it each round, so there's an extra step of "validate the graph, then execute". Thread pool sizing, timeouts, and exception containment are all the same old problems, covered below.

### Topological layering: concurrent within a layer, serial between layers

The algorithm is simple: repeatedly pick the calls whose dependencies are all done to form a layer, run the layer concurrently, then pick the next layer. The companion code's `topo_layers` is exactly this. Validation happens during layering:

- A dependency points at a nonexistent call_id → `UNKNOWN_DEPENDENCY`, reject the whole batch before execution;
- None of the remaining calls has its dependencies satisfied → dependency cycle `DEPENDENCY_CYCLE`, reject the whole batch.

Why reject the whole batch instead of just the offending call? The orchestration graph is the model's overall plan for the task; a broken graph means this round's plan is untrustworthy, and cherry-picking the runnable parts may produce side effects unrelated to the intent. Rejecting and backfilling the error for the model to re-plan (chapter 02's failure backfill) is safer than muddling through. Note the distinction: an **illegal graph** rejects the whole batch, while a **single tool's execution failure** is contained to that call — the former is an untrustworthy plan, the latter an execution-time accident, and they get different granularity.

### Order-preserving backfill: completion order ≠ backfill order

Concurrent execution completes in scrambled order (fast ones first), but messages backfilled to the model must follow the original call order, each result carrying its own `tool_call_id`. Two reasons: the provider protocol requires tool results to pair with calls, and scrambled order causes errors at best and crossed wires in the model's reading at worst; stable order is also what makes log reconciliation possible. The companion code collects results in a dict keyed by call_id and finally emits them in the original call list's order. In Java, `join`-ing in submission order after `CompletableFuture.allOf` is the same discipline: execution is concurrent, result organization is not.

### Injecting dependency results: where downstream arguments come from

Downstream tool arguments have two sources: values the model wrote when naming the call (e.g. a city name), and values depending on prerequisite results (e.g. using a looked-up order number to query shipping). The model cannot write the second kind — it doesn't know the prerequisite result when naming the call. So the execution layer injects prerequisite results into downstream arguments. The companion code demonstrates injection with `from_<call_id>` keys; in `app/`, inject per the fields declared in the tool's parameter model (schema), and injected values pass the same argument validation — a prerequisite tool's output is also untrusted data (it may contain injection phrasing or malformed content, chapter 13) and gets no exemption for being "our own tool's return value".

### Failure isolation and skip propagation

One failure in a batch doesn't stop the independent others — that's the basic promise of parallelism; otherwise parallelism just amplifies failure. Downstream calls depending on the failure are marked `skipped` with `UPSTREAM_FAILED` and not executed: running downstream without its prerequisite result means inventing arguments, and invented calls can produce real side effects. Skipped is a visible terminal state; backfilled to the model, it can reroute (switch tools, degrade the answer, tell the user which piece is missing) instead of pretending the whole batch succeeded.

Timeouts matter too: one hung tool must not stall the batch forever. Each tool gets an execution timeout (already in chapter 02); a timeout records failed and triggers downstream skipped; the whole batch gets a total timeout as backstop. The thread pool must be bounded: size `max_workers` by tool type (network-bound can be larger, CPU-bound is limited by cores); an unbounded pool is self-destruction when the model names dozens of tools in one round. The number of tools the model may name also needs a cap (chapter 02's per-round tool call limit) — parallel does not mean unlimited calls.

### Where allowlist and approval sit under parallelism

Review order is unchanged: allowlist → argument validation → approval check → execution. A non-allowlisted tool inside a parallel batch fails alone (`TOOL_NOT_ALLOWED`) while legal calls in the same batch run normally — an allowlist rejection is a single-call problem, not a batch-wide one. Dangerous tools (requiring approval) must not enter the concurrent batch and execute directly: when a batch contains an approval-required call, either run the independent safe part first and park the dangerous call for approval (chapter 11's state serialization), or pause the whole round — pick one strategy and fix it in code, not sometimes one sometimes the other. The key point: the approval check happens before execution and cannot be bypassed by concurrency — "everything ran together and the dangerous one ran along" is an incident.

### Parallelism with streaming and cancellation

Under chapter 03's streaming responses, how do a parallel batch's events push? The rule: events push in occurrence order, results backfill in call order — two separate things:

- Each tool starting pushes `tool_started` (with call_id), finishing pushes `tool_finished` (with terminal state); the frontend updates each status row by call_id, so scrambled completion order doesn't affect display;
- Only after the whole batch completes and results backfill to the model in order does the next model round and text streaming begin;
- When the user cancels mid-way (chapter 03's disconnect cancellation), running tools receive a cancellation signal: read-only tools simply abandon results; write tools must not assume "cancelled means not executed" — a sent write request may already have taken effect, so post-cancellation state is recorded as unknown and made visible, confirmed via idempotency keys (chapter 11) and after-the-fact reconciliation, never pretending it rolled back.

Java comparison: `CompletableFuture.cancel(true)` likewise only signals interruption to a running task; whether the task responds and whether side effects already happened are for the business layer to confirm. Agent tools are mostly network calls; cancellation means "stop waiting for the result", not "undo what happened" — say this clearly in APIs and copy.

### Concurrency safety: tool implementations must tolerate concurrent calls

Parallel execution pushes tool implementations into a concurrent environment; three old problems, one by one:

1. **Shared state**: counters, caches, and connection pools inside tools must be thread-safe; in Python, note the GIL only protects bytecode-level operations — compound operations (read-modify-write) still race; lock where needed;
2. **Connections and rate limits**: when concurrent tools share an HTTP connection pool, pool size must match concurrency; too small a pool degrades parallelism into queueing and mutual timeouts;
3. **Context propagation**: trace_id (chapter 14), user identity, and budget counters (chapter 12) must travel with concurrent tasks via `contextvars` context copying or explicit parameters; don't expect threads to inherit automatically — context is empty in a new thread, which is exactly how logs lose trace_id and permission checks lose user identity.

Acceptance should include a dedicated concurrency stress test: 10 tools in one batch running concurrently, checking results don't cross-contaminate, log trace_ids are complete, and counts are exact. Green unit tests don't imply concurrency safety; races only surface under real concurrency.

<details class="fold-quote"><summary>Supplement: how parallelism interacts with cost and rate limits</summary>

Parallelism saves latency, not money: the number of tool calls is unchanged, though model rounds may drop (naming everything in one round vs. one per round), so token cost usually falls. Watch three things:

- **Downstream rate limits**: concurrent hits on the same third-party API can trigger their rate limiting (429), where serial calls would be fine. Cap concurrency per target separately, or schedule by each tool's declared concurrency.
- **Result volume**: backfilling several tool results in one round spikes context usage; coordinate with chapter 08's budget — truncate tool results before backfill.
- **Observability**: parent-child relationships and latency accounting for concurrent spans are chapter 14's topic; without tracing, who was slow and who hung in a parallel batch is guesswork.

</details>

### When not to parallelize

Parallel is not the default optimum; serial is more correct in these cases:

- Implicit dependencies between tools: the model declared no depends_on, but two write operations modify the same data;
- Downstream is a paid or strictly rate-limited API, where retrying after concurrency-triggered rate limiting costs more than serial waiting;
- Results are huge: concurrently backfilling several large results instantly eats the context budget (chapter 08); serial with per-result truncation is steadier;
- Debugging phase: parallelism interleaves logs and makes reproduction hard; get semantics right serially first, then enable parallelism for latency;
- Dangerous tools in the batch: until the approval strategy is fixed, pausing the whole batch serially is safer than concurrent sneak-through (chapter 11).

One-sentence criterion: is the latency parallelism saves worth the concurrency complexity and risk it introduces? For latency-insensitive background tasks, simple reliable serial is optimal.

## Hands-on Tasks

Implement step by step on `app/` (run the companion code first to see the shape, then land it in the project):

1. Run the example: `python agent-lab/10-multi-tool-parallel/main.py`; increase the three slow tools' delays and compare concurrent total time against the serial estimate; turn the summary tool's dependencies into a cycle and confirm the whole batch is rejected.
2. `app/agent/loop.py`: when one round has multiple tool_calls, take the batch execution path — validate the orchestration graph first (unknown dependency / cycle rejects the whole batch and backfills), then topological layering, concurrent within layers, serial between.
3. Concurrent executor: bounded thread pool (or asyncio task group, per existing code style), with per-tool timeout and whole-batch total timeout both configurable; collect results by call_id and backfill in original order.
4. Dependency injection: inject prerequisite results into downstream arguments per the tool schema's declared fields, with injected values passing the same argument validation; prerequisite failure marks downstream skipped and backfills.
5. Failure isolation: single-tool exceptions/timeouts/non-allowlisted tools are contained as that call's failed step, other calls in the batch unaffected; error codes consistent with chapter 02.
6. Approval integration: when a batch contains an approval-required tool, follow the fixed strategy (safe part first + dangerous parked, or whole round paused); after approval, resume the remainder (chapter 11).
7. Logging and metrics: per batch, record call count, layer count, concurrency, and each call's latency and terminal state into structured logs (chapter 14 spans).

## Code Example

Excerpted from the layering and batch execution in `agent-lab/10-multi-tool-parallel/main.py`:

```python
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
```

```python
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
        # ……同层 runnable 进线程池并发执行，失败收容为 failed……
    return [results[c.call_id] for c in calls]  # 保序：按原调用顺序
```

Note that review happens per call after layering and before execution: non-allowlisted calls fail alone, dependency-failed calls skip alone, and only the rest enter the thread pool. The final order-preserving return is where the backfill discipline lands.

## Acceptance Criteria

- [ ] All example assertions pass: `python agent-lab/10-multi-tool-parallel/main.py` prints that assertions passed;
- [ ] Three independent slow tools' concurrent total time is clearly less than the serial sum (in the example, < 0.35s vs. 0.45s+ serial);
- [ ] Result order matches call order, call_ids pair one-to-one with results, regardless of completion order;
- [ ] Dependent tools execute only after prerequisites complete, and receive the injected prerequisite results;
- [ ] When a single tool fails, independent tools in the batch still complete, and the failed one ends in failed state with a stable error code;
- [ ] Downstream of a failed prerequisite ends in skipped state and was not executed (proven by execution records);
- [ ] A non-allowlisted tool is rejected alone with its handler never called, legal tools in the batch unaffected;
- [ ] Cyclic dependencies / unknown dependencies reject the whole batch before execution, with no tool executed;
- [ ] Approval-required tools in a batch are not bypassed by concurrency and do not execute unapproved;
- [ ] `.venv/bin/python -m pytest -q` is fully green.

## Common Pitfalls

- Blind full concurrency: dependent calls run together too, downstream executing on empty arguments;
- Backfilling in completion order, scrambling call_id pairing and crossing the model's wires;
- Not validating the orchestration graph: cycles deadlock, unknown dependencies penetrate as a 500 via KeyError;
- One tool's failure sinking the whole batch, or conversely downstream running on empty results and causing side effects;
- Unbounded thread pool / no timeouts: one hung tool stalls the batch forever, dozens of named tools self-destruct;
- Injecting prerequisite results into downstream arguments without validation, untrusted data reaching tool arguments directly;
- Dangerous tools mixed into a concurrent batch executing along the way, approval bypassed by parallelism;
- Concurrent hits on the same third-party API triggering rate limits, mistaken for the other side being unstable;
- Backfilling several large results in one round without truncation, instantly eating the context budget (chapter 08).
