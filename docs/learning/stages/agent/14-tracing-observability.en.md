# 14 Observability and Tracing

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/14-tracing-observability/main.py`, run: `python agent-lab/14-tracing-observability/main.py`. Project landing spots: `app/observability/tracing.py`, `app/observability/context.py`, `app/observability/logging.py`.

## Goals

- Split one agent run into a span tree: model calls, tool executions, and approval waits each get a span;
- trace_id runs through the whole execution, aligning logs, metrics, and traces;
- Latency and tokens aggregate per span, answering "which step was slow, which step spent the money";
- Error spans surface visibly: which step failed and with what error type, located at a glance;
- Sensitive attributes are redacted before entering traces; the tracing system never becomes a leak channel.

Where the through-line principles land in this chapter: the final form of **failures must be visible** — earlier chapters' rejections, circuit breaks, skips, and expiries are all guesswork after the fact without trace and log records; observability is the layer that makes every rule auditable and locatable.

## Necessary Concepts

### Why agents especially need tracing

For an ordinary slow API, one request log mostly suffices. One agent run contains multiple model rounds, multiple tools, possible parallelism (chapter 10), and possible pauses for approval (chapter 11), with total latency from seconds to minutes. When a user says "that answer was slow and wrong", without a trace you can only guess: was the model slow, a tool slow, compression triggered (chapter 08), degradation in effect (chapter 12), or did the model reroute the long way after a tool failure?

Tracing splits one run into a span tree with parent-child relationships and a timeline:

```text
agent.run (trace_id=abc, 3.2s)
├─ context.build (5ms, kept=12 summarized=8)
├─ model.call (1.1s, in=2400 out=180)
├─ tool.weather (300ms)        ┐ parallel
├─ tool.traffic (450ms)        ┘
├─ model.call (900ms, in=3100 out=240)
└─ tool.delete_record (awaiting_approval)
```

At a glance: total latency composition, slowest step, which round spent the tokens, whether it's stuck on approval or actually running. Java comparison: this is SkyWalking/Zipkin distributed tracing, with span granularity shifted from "service calls" to "model rounds and tool executions". The concepts are fully isomorphic: a trace is one complete request, a span is an operation with start and end, parent-child relationships express call nesting, attributes carry business fields.

### trace_id propagation: context passing without threading parameters everywhere

trace_id must appear in all logs, metrics, and error reports for the run, so one search gathers everything during debugging. Propagation uses context variables: Python's `contextvars`, Java's `ThreadLocal` + MDC (the logging framework's Mapped Diagnostic Context). Generate the trace_id at the entry point and write it into context; code at any layer then reads it on demand, without adding a parameter to every function signature; coroutine/thread switches isolate context automatically so it doesn't bleed into other requests. The companion code stores trace_id and current span_id in two `ContextVar`s and resets them when the run ends — the reset step is not optional; leftover context hangs the previous trace_id on the next request's logs and debugging gets more confused the deeper it goes.

Chapter 03's request_id and trace_id are two names for the same thing: the response carries request_id for users to report issues, and internal traces use the same value. Two id systems coexisting unaligned is the most common self-inflicted observability wound.

### Span design: granularity, attributes, status

Granularity rule: **one span per external call** — model calls, tool executions, retrieval, summary generation, approval waits. Pure in-memory computation gets no span (millisecond-level per-round work like context assembly may get a lightweight span carrying count attributes, as in the diagram above). Spans too fine and trace volume explodes with noise drowning signal; too coarse and problems can't be located.

Each span carries attributes; the standard fields for agent scenarios:

| Span | Key attributes |
|---|---|
| model.call | Model name, input/output tokens, this round's cost (chapter 12), whether degraded |
| tool.* | Tool name, terminal state (completed/failed/skipped), error code |
| context.build | Kept/summarized/dropped/truncated counts, total tokens (chapter 08 assembly report) |
| approval.wait | Approval id, wait duration, approver, outcome (chapter 11) |
| memory.recall | Per-layer hit counts, recalled fragment count (chapter 09) |

Status is ok/error plus error type. When a tool failure is contained and backfilled to the model (chapter 02), the span marks error while the run continues — the trace shows the full story of "this step failed, the model rerouted", not just the final successful result. Raw exception text never enters span attributes (it may contain sensitive information); only error type and stable error code, consistent with logging discipline.

### Aggregation and metrics: from single traces to global health

Single traces answer "why was this run slow/wrong"; metrics answer "is the whole system healthy":

- **Latency percentiles**: agent.run total, model.call, and tool latencies each at p50/p95; averages alone are fooled by the long tail;
- **Tokens and cost**: aggregated by model/user/day (the metrics face of chapter 12's ledger), with alerts on budget waterline and circuit-break counts;
- **Failure rates**: tool failure rate, approval rejection rate, injection-scan hit rate (chapter 13), degradation rate — sudden changes in these rates signal incidents or attacks;
- **Step-count distribution**: model-call rounds per run; a general rise in steps means prompt or tool design is regressing.

The companion code's `summary()` demonstrates the minimal version: span count, error count, total tokens, slowest step. Production exports spans to an OpenTelemetry-compatible backend (Jaeger/Tempo/cloud APM) and metrics to a Prometheus-style system; use standard protocols for export formats — don't invent a format that locks you in.

### Redaction and sampling: two safety rules for traces

- **Redaction**: span attributes pass a sensitive-key filter before entering traces (api_key, password, authorization, etc. replaced with a redacted marker); argument values don't enter attributes by default, only key names and counts. Tracing systems usually have looser permissions than production databases; raw arguments in traces copy data to a less-controlled place. The companion code filters uniformly at span creation, not relying on each call site's diligence.
- **Sampling**: full tracing is expensive at high traffic. Sampling policy: error traces always kept, slow traces always kept, normal traces sampled by ratio. Never discard indiscriminately down to losing errors too — the run you most need during debugging is the one that went wrong. Sampling rate and retention go in config, trading cost against debuggability explicitly.

<details class="fold-quote"><summary>Supplement: how logs, metrics, and traces divide the work</summary>

- **Logs**: discrete events, answering "what happened"; structured JSON carrying trace_id, span_id, event type, error code, no argument values.
- **Metrics**: aggregated numbers, answering "how is the whole system"; counters and histograms for alerting and trends.
- **Traces**: one run's tree-shaped timeline, answering "why was this run slow/wrong, and where did it get stuck".

The three align via trace_id: alert (metric anomaly) → find traces in the anomalous window → read spans to locate the step → search logs by trace_id for details. Missing any link breaks the debugging chain. This project's `app/observability/` modules — logging/context/metrics/tracing — map exactly onto this division.

</details>

## Hands-on Tasks

Implement step by step on `app/` (run the companion code first to see the shape, then land it in the project):

1. Run the example: `python agent-lab/14-tracing-observability/main.py`; inspect the exported JSON span tree and summary numbers, confirming redaction and error marking.
2. `app/observability/context.py`: trace_id/span_id context variables, generated at entry and reset at exit; align with chapter 03's request_id as the same value, written back to response headers.
3. `app/observability/tracing.py`: span context manager (automatic parent attachment, latency, exception marks error and re-raises, attribute redaction filter), exporting structured JSON.
4. `app/agent/loop.py`: spans for each model round, each tool execution, context assembly, and approval wait, with attributes per the table above (tokens, cost, terminal state, counts).
5. `app/observability/logging.py`: structured logs automatically carrying trace_id/span_id, with event and error-code conventions, no argument values.
6. `app/observability/metrics.py`: latency percentiles, token/cost aggregation, tool failure rate, degradation/circuit-break/injection-hit counters; alert thresholds on key metrics.
7. Sampling and export: error/slow traces always kept, normal traces sampled by ratio; export in OpenTelemetry-compatible format (or persist to file/database first, keeping the interface in standard shape).

## Code Example

Excerpted from the span core of `agent-lab/14-tracing-observability/main.py`:

```python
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
```

Aggregation (same file):

```python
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
```

Note the exception handling: after marking the span error it **re-raises** rather than swallowing; containment is the caller's job (chapter 02's failure containment), tracing only records. Redaction happens uniformly at the span-creation entry point, so even if a call site passes a sensitive key it never leaks into the trace.

## Acceptance Criteria

- [ ] All example assertions pass: `python agent-lab/14-tracing-observability/main.py` prints that assertions passed;
- [ ] One run's span tree has correct parent-child relationships: root span is agent.run, model/tool spans are its children, parent_ids align;
- [ ] trace_id is readable and consistent anywhere inside the run, and context is reset afterwards without bleeding into the next request;
- [ ] Summary numbers are correct: span count, error count, input/output token totals, and slowest step match the constructed scenario;
- [ ] A failed tool span marks error with error type while the run as a whole completes (containment and record-keeping coexist);
- [ ] Sensitive attributes (api_key, etc.) appear as redacted markers in exported JSON, originals absent;
- [ ] Exported JSON parses and contains trace_id plus the complete span tree (latency, status, attributes, children);
- [ ] Logs carry trace_id and align with traces for search; metrics include latency percentiles and failure rates;
- [ ] `.venv/bin/python -m pytest -q` is fully green.

## Common Pitfalls

- Logs only, no tracing: which step of a multi-round, multi-tool run was slow is pure guesswork;
- trace_id and request_id as two unaligned id systems, so the id users report finds no trace;
- Context not reset, trace_id bleeding into the next request and crossing log wires;
- Span granularity too fine (one per small function) exploding volume, or too coarse to locate problems;
- Contained tool failures not marking spans error, leaving the trace all-success;
- Raw exception text and argument values in span attributes, turning the tracing system into a leak channel;
- Sensitive-attribute redaction relying on call-site diligence; one miss leaks everything — filter uniformly at the entry point;
- Indiscriminate sampling discarding error traces too, so the incident run is exactly the one missing;
- Inventing an export format that locks you in instead of standard protocols like OpenTelemetry;
- Watching only average latency, not p95, letting long-tail slow requests hide behind the mean.
