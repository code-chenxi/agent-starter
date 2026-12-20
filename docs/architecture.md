# Architecture

Agent Starter is a single-process FastAPI service with SQLite persistence and a
provider-neutral Agent runtime. The manual loop and the optional LangGraph
orchestrator (the dependency is installed with the package; only the choice of
orchestrator is optional) share the same model, tool, approval, persistence,
and public-error boundaries.

## Request Flow

```mermaid
flowchart TB
    Client[HTTP or SSE client] --> Metrics[MetricsMiddleware]
    Metrics --> Auth[Optional API token auth]
    Auth --> Rate[Optional rate limiter]
    Rate --> Context[RequestContextMiddleware: request id + 64 KiB body bound]
    Context --> API[FastAPI routes]
    API --> Probes[GET /health, /ready, /metrics]
    API --> Conversations[Conversations, tasks, approvals]
    API --> Execution[AgentExecutionStore]
    Execution --> Persistence[(SQLite)]
    Execution --> Service[AgentService]
    Service --> Manual[Manual AgentLoop]
    Service --> Graph[Optional LangGraph adapter]
    Manual --> Model[ModelClient]
    Graph --> Model
    Manual --> Runtime[Shared tool runtime]
    Graph --> Runtime
    Runtime --> Registry[Typed ToolRegistry]
    Registry --> Approval[Human approval gate]
    Approval --> Idempotency[(Persistent idempotency claim)]
    Registry --> Tools[Safe and side-effect tools]
    Model --> Provider[Mock or OpenAI-compatible provider]
    API --> RAG[Markdown BM25 RAG]
    RAG --> Model
    API --> Trace[Task trace and cost estimate]
    Trace --> Persistence
    Context --> Logs[Structured JSON logs]
```

Middleware runs outermost-first in the order shown: metrics count every
response (including `401`/`429`/`413` rejections and `/health`), then the
optional shared-token gate, then the optional per-client rate limiter, then
request-context/body bounding. Authentication and rate limiting are off
unless `AGENT_API_TOKEN` / `AGENT_RATE_LIMIT_PER_MINUTE` are configured; when
auth is on, `/health` is the only public path and every other route —
including `/ready`, `/metrics`, and the OpenAPI docs — requires the Bearer
token.

## Request Lifecycle

1. `MetricsMiddleware` times and counts the response; the optional
   `ApiTokenAuthMiddleware` rejects unauthenticated requests before the body
   is read, and the optional `RateLimitMiddleware` rejects over-limit
   clients before body buffering. `RequestContextMiddleware` validates or
   creates `X-Request-ID`, bounds the request body at 64 KiB, and attaches
   the id to response headers and structured logs. Agent run/model/tool
   and approval logs additionally carry the persisted `task_id`, bound
   for the turn or decision, so one task's whole chain correlates.
2. FastAPI validates input and creates or reuses a conversation plus a
   pending task in SQLite. Turns on the same conversation are serialized
   (per-conversation lock, plus a database guard against a second process
   preparing a turn while one is active); different conversations run in
   parallel.
3. `AgentService` selects the manual loop or `AGENT_ORCHESTRATOR=langgraph`.
4. Both orchestrators call the same provider-neutral `ModelClient`, validate
   the response with Pydantic, and stop on a final answer, approval pause,
   step limit (`AGENT_AGENT_MAX_STEPS`), or the per-turn tool-call cap
   (`AGENT_MAX_TOOL_CALLS_PER_TURN`). Tool results and model content are
   size-bounded before they are recorded or fed back to the model.
5. Tool calls pass registry lookup, allow-list validation, argument
   validation, a timeout, and an approval gate when required. Side-effect
   tools also use a persistent operation key so duplicate approvals cannot
   repeat the effect; pending approvals expire after
   `AGENT_APPROVAL_TTL_SECONDS` (lazily on read and by startup sweep), and
   terminal idempotency records are swept after
   `AGENT_IDEMPOTENCY_RETENTION_SECONDS`, which is therefore the dedup
   window. Terminal tasks/approvals and idle-conversation messages are
   kept forever unless the operator opts into retention pruning
   (`AGENT_RETENTION_DAYS` startup sweep or the `prune` CLI, disabled by
   default; active/pending work, conversations, and idempotency records
   are never pruned).
6. Successful output, failed status, steps, usage, and request correlation
   are persisted. `GET /tasks/{id}/trace` reconstructs a restart-safe
   execution trail and cost estimate; `GET /tasks` and `GET /approvals`
   list cross-conversation summaries with exact status filters, and
   `GET /conversations/{id}/export` returns a redacted JSON archive
   (outcome summaries only — raw tool arguments/results and `decided_by`
   are never exported).
7. SSE execution sends typed frames (`status`, `tool_call`, `tool_result`,
   `token`, `error`, `done`) and cancels the active manual or LangGraph
   work when the client disconnects.
8. Shutdown is graceful and ordered: lifespan shutdown refuses new
   agent work (`503 SERVICE_SHUTTING_DOWN`), waits the configured grace
   period (`AGENT_SHUTDOWN_TIMEOUT_SECONDS`, default 30s) for in-flight
   turns/streams/approval executions/knowledge queries, cancels and
   terminalizes whatever remains (`SERVICE_SHUTTING_DOWN`, distinct from
   client disconnect), then closes the tool registry's shutdown hooks
   (MCP subprocess connections), the model client's connection pool, and
   the internally owned repository — each close failure-isolated and
   logged by type only. An injected repository stays caller-owned; the
   model client and registry closeables passed to `create_app` are
   shutdown-owned, so an app instance is single-lifecycle.
9. Probes are split by purpose: `GET /health` is liveness only (open, no
   dependency checks, used by the container health check), `GET /ready`
   reports database writability, model-mode sanity, knowledge-base
   state, and shutdown state (not ready once graceful shutdown begins,
   while liveness stays up) with `503 NOT_READY` on any failure, and `GET /metrics` returns
   in-process request/run/model/tool/approval counters.

## Module Ownership

| Area | Module | Responsibility |
| --- | --- | --- |
| API | `app/main.py`, `app/api/` | Validation, routes, SSE framing and disconnect handling |
| Core | `app/core/` | Configuration, optional token auth, rate limiting, CORS, graceful-shutdown tracking, stable HTTP errors, bounded JSON |
| Agent | `app/agent/` | Manual loop, shared runtime, task lifecycle, response shaping |
| Framework adapter | `app/frameworks/` | Optional LangGraph graph and parity benchmark |
| Models | `app/models/` | Mock/provider contract, structured output, retries |
| Tools | `app/tools/` | Typed schemas, validation, timeouts, registered handlers |
| Approvals | `app/approvals/` | Human decision and at-most-once side-effect claims |
| Persistence | `app/persistence/` | SQLite schema, migrations, repository, records, backup/restore/prune CLI |
| RAG | `app/rag/` | Markdown loading, chunking, BM25, citations, abstention, retrieval evaluation |
| MCP | `app/mcp/` | stdio server/client, schema conversion, registry bridge |
| Evaluation | `app/evaluation/`, `evaluation/` | Fixed offline task suite and report generation |
| Observability | `app/observability/` | Request/task correlation context, redacting structured logs, metrics, traces, failure classes, cost |
| Deployment | `app/deployment/`, `Dockerfile`, `compose.yaml` | Image/Compose invariants and smoke probes |
| Workbench | `app/workbench/`, `docs/workbench/` | 12-week progress schema, static page generation, Pages deploy |

## Trust and Data Boundaries

- API keys and the optional API token are read only from runtime environment
  variables and are not returned by APIs, task traces, metrics, or logs;
  approval audit records store only a token fingerprint (`decided_by`).
  In real mode the provider base URL is validated before the key is sent
  (remote hosts must be `https`; embedded credentials and query/fragment
  are rejected).
- Model output, tool arguments, tool results, and task records use explicit
  Pydantic contracts, with size bounds on recorded arguments, tool results,
  model content, provider responses, and request bodies.
- SQLite access is centralized in the repository layer. Conversations,
  messages, tasks, approvals, and idempotency claims survive process
  restarts. List/export summary queries never read raw argument/result
  columns, so corruption there cannot block them while detail reads fail
  closed.
- Approval endpoints are human-operated; the model cannot approve its own
  high-risk tool call. MCP-bridged tools need approval unless explicitly
  annotated read-only and non-destructive.
- Public errors contain `code`, `message`, and `request_id`; raw provider
  responses never reach clients or logs. Agent/tool/approval/model logs
  record ids, codes, counts, and exception types only — never tool
  argument names or values, handler exception messages, or credentials
  (sensitive log field names are redacted by the logging adapter).
  Metrics record only
  aggregate counters — never request parameters, tool arguments, tokens,
  or client IPs.
- Docker Compose binds to `127.0.0.1` by default and passes documented
  settings through from the shell environment. The built-in auth is a
  single shared token (not a user/role system) and the rate limiter and
  metrics are in-memory, single-process; production exposure still
  requires TLS termination and secret management outside this starter.

## Deliberate Boundaries

This project is a testable single-Agent service, not a multi-tenant platform.
It has no user/role system, background queue, Redis, vector database,
multi-Agent handoff system, or hosted tracing backend. Each omission has a
documented trigger in `docs/roadmap/03-python_agent_12_week_execution_plan.md`.
