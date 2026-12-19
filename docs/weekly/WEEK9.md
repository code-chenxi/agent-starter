# Week 9: Optional LangGraph orchestration

Period: 2026-12-19. Budget: 3–4 hours.
Goal: choose one Agent framework after building the manual loop, integrate it
behind a configurable boundary, and prove observable parity.

**Status: Complete.** All five tasks and five acceptance checks passed on
2026-12-19 with **195 offline tests**.

## Tasks

- [x] W09-T01（[Issue #137](https://github.com/code-chenxi/agent-starter/issues/137) /
  [PR #142](https://github.com/code-chenxi/agent-starter/pull/142)）Select
  LangGraph in an ADR and constrain the dependency to the supported 0.2 series.
- [x] W09-T02（[Issue #138](https://github.com/code-chenxi/agent-starter/issues/138) /
  [PR #143](https://github.com/code-chenxi/agent-starter/pull/143)）Implement the
  LangGraph model, tools, and finalize nodes with the existing typed contracts.
- [x] W09-T03（[Issue #139](https://github.com/code-chenxi/agent-starter/issues/139) /
  [PR #144](https://github.com/code-chenxi/agent-starter/pull/144)）Add validated
  `AGENT_ORCHESTRATOR` selection and expose the active choice in `/health`.
- [x] W09-T04（[Issue #140](https://github.com/code-chenxi/agent-starter/issues/140) /
  [PR #145](https://github.com/code-chenxi/agent-starter/pull/145)）Add six
  deterministic parity scenarios and an offline benchmark report command.
- [x] W09-T05（[Issue #141](https://github.com/code-chenxi/agent-starter/issues/141) /
  [PR #146](https://github.com/code-chenxi/agent-starter/pull/146)）Document the
  framework integration, decisions, verification, and limitations.

## Acceptance

- [x] LangGraph is the selected framework, with the rationale recorded in
  `docs/adr/0001-agent-framework.md`.
- [x] A LangGraph `StateGraph` executes at least one multi-step tool task.
- [x] The comparison explains which concerns LangGraph owns and which remain
  application responsibilities.
- [x] Manual and LangGraph execution agree on content, tools, arguments, step
  statuses, public errors, approvals, and step limits.
- [x] The manual loop remains the default and the full offline test suite passes.

## Design Rationale

The project already owns a tested framework-free loop, typed model and tool
contracts, persistence, approvals, and public error mapping. LangGraph is used
as an optional orchestration adapter rather than as a replacement platform.

LangGraph supplies explicit state, named nodes, conditional routing, and graph
execution. The graph contains three nodes:

1. `model`: calls the existing `ModelClient`, validates `ModelResponse`, and
   records usage.
2. `tools`: validates and executes allow-listed tool calls through the shared
   runtime primitive, preserving `tool_call_id` correlation and approval pauses.
3. `finalize`: builds terminal events and the same `AgentRunResult` used by the
   manual loop.

The application still owns:

- provider selection and credentials;
- tool registration, allow-listing, schema validation, and execution timeout;
- high-risk approval decisions, persistence, and side-effect idempotency;
- SQLite conversation and task records;
- SSE framing and disconnect cancellation;
- public HTTP status codes, stable error codes, and secret redaction.

No LangGraph checkpoint store, LangGraph Server, LangSmith, or hosted tracer is
used. The adapter is confined to `app/frameworks/`, while shared execution
primitives live in `app/agent/runtime.py`.

### Why LangGraph over OpenAI Agents SDK

The roadmap required one framework, not both. LangGraph maps directly to the
existing `model → tools → model` control flow and can call the project's own
provider-neutral `ModelClient` and `ToolRegistry`. It keeps the offline path
small and does not add an OpenAI-specific runtime dependency. OpenAI Agents SDK
would be preferable if the next product requirement were agent handoffs and
hosted guardrails, but that is outside this milestone.

## Run and Verify

Run the complete offline suite:

```bash
.venv/bin/python -m pytest -q
```

Verification on 2026-12-19: **195 passed**, with only the LangGraph
serializer deprecation warning.

Start with the default manual loop:

```bash
.venv/bin/python -m uvicorn app:app --reload
curl -s http://127.0.0.1:8000/health
```

Start with LangGraph enabled:

```bash
AGENT_ORCHESTRATOR=langgraph \
.venv/bin/python -m uvicorn app:app --reload

curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> graph review"}'

curl -N -X POST http://127.0.0.1:8000/agent/stream \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> graph stream"}'
```

Run the parity and latency benchmark:

```bash
.venv/bin/python -m app.frameworks.benchmark \
  --iterations 15 \
  --json-output docs/reports/week9-framework-comparison.json \
  --markdown-output docs/reports/week9-framework-comparison.md
```

The benchmark reports **6/6 scenarios matched** and records approximate code
surface plus local latency. Current results are in
`docs/reports/week9-framework-comparison.md`.

## Current Limits

- The framework can emit events at node boundaries; provider-native token
  streaming still flows through the existing model interface and finalize path.
- LangGraph is optional and manual remains the default. There is no checkpointed
  resume because persistence and approvals already belong to the application.
- The benchmark compares line counts and local latency, not long-term
  maintainability. Timings depend on the host and include runner construction.
- Only the core `StateGraph` API is integrated; durable graph execution and
  hosted observability require a separate design decision.
