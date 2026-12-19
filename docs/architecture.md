# Architecture

Agent Starter is a single-process FastAPI service with SQLite persistence and a
provider-neutral Agent runtime. The manual loop and optional LangGraph graph
share the same model, tool, approval, persistence, and public-error boundaries.

## Request Flow

```mermaid
flowchart TB
    Client[HTTP or SSE client] --> Middleware[RequestContextMiddleware]
    Middleware --> API[FastAPI routes]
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
    Middleware --> Logs[Structured JSON logs]
```

## Request Lifecycle

1. `RequestContextMiddleware` validates or creates `X-Request-ID` and attaches it
   to response headers and structured logs.
2. FastAPI validates input and creates or reuses a conversation plus a pending
   task in SQLite.
3. `AgentService` selects the manual loop or `AGENT_ORCHESTRATOR=langgraph`.
4. Both orchestrators call the same provider-neutral `ModelClient`, validate the
   response with Pydantic, and stop on a final answer, approval pause, or step
   limit.
5. Tool calls pass registry lookup, allow-list validation, argument validation,
   a timeout, and an approval gate when required. Side-effect tools also use a
   persistent operation key so duplicate approvals cannot repeat the effect.
6. Successful output, failed status, steps, usage, and request correlation are
   persisted. `GET /tasks/{id}/trace` reconstructs a restart-safe execution trail
   and cost estimate.
7. SSE execution sends typed frames and cancels the active manual or LangGraph
   work when the client disconnects.

## Module Ownership

| Area | Module | Responsibility |
| --- | --- | --- |
| API | `app/main.py`, `app/core/` | Validation, routes, configuration, stable HTTP errors |
| Agent | `app/agent/` | Manual loop, shared runtime, task lifecycle, response shaping |
| Framework adapter | `app/frameworks/` | Optional LangGraph graph and parity benchmark |
| Models | `app/models/` | Mock/provider contract, structured output, retries |
| Tools | `app/tools/` | Typed schemas, validation, timeouts, registered handlers |
| Approvals | `app/approvals/` | Human decision and at-most-once side-effect claims |
| Persistence | `app/persistence/` | SQLite schema, migrations, repository, records |
| RAG | `app/rag/` | Markdown loading, chunking, BM25, citations, abstention |
| MCP | `app/mcp/` | stdio server/client, schema conversion, registry bridge |
| Evaluation | `app/evaluation/`, `evaluation/` | Fixed offline task suite and report generation |
| Observability | `app/observability/` | Request context, logs, traces, failure classes, cost |
| Deployment | `app/deployment/`, `Dockerfile`, `compose.yaml` | Image/Compose invariants and smoke probes |

## Trust and Data Boundaries

- API keys are read only from runtime environment variables and are not returned
  by APIs or task traces.
- Model output, tool arguments, tool results, and task records use explicit
  Pydantic contracts.
- SQLite access is centralized in the repository layer. Conversations, messages,
  tasks, approvals, and idempotency claims survive process restarts.
- Approval endpoints are human-operated; the model cannot approve its own
  high-risk tool call.
- Public errors contain `code`, `message`, and `request_id`; raw provider
  responses and internal exceptions stay in logs.
- Docker Compose binds to `127.0.0.1` by default. Production exposure requires
  authentication, TLS, rate limiting, and secret management outside this
  starter.

## Deliberate Boundaries

This project is a testable single-Agent service, not a multi-tenant platform.
It has no user/role system, background queue, Redis, vector database,
multi-Agent handoff system, or hosted tracing backend. Each omission has a
documented trigger in `docs/roadmap/03-python_agent_12_week_execution_plan.md`.
