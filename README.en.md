# Agent Starter

[中文](README.md)

A single-agent FastAPI service built as a continuously evolving project, paired
with a complete FastAPI learning curriculum and a static learning workbench.
It covers Mock/real model switching, multi-step tool calling, SSE streaming,
SQLite persistence, human approval for risky tools, evaluation, local Markdown
RAG, MCP, an optional LangGraph orchestrator, reliability, observability, and
container deployment. Without an API key it defaults to an offline Mock model,
and the test suite needs no API key.

**[Learning workbench](https://code-chenxi.github.io/agent-starter/)** ·
[Mindmap](https://code-chenxi.github.io/agent-starter/mindmap/) ·
[Learning notes](https://code-chenxi.github.io/agent-starter/docs/learning/README.html) ·
[Code playground](https://code-chenxi.github.io/agent-starter/code/) ·
[Index](https://code-chenxi.github.io/agent-starter/search/) ·
[Releases](https://github.com/code-chenxi/agent-starter/releases)

Status: the project core is complete (latest release `v0.16.0`); the full
offline test suite currently passes **1212 tests**.

## Learning workbench

The GitHub Pages site is the main entry point for studying this repository:

## Development workflow

- `main` is the release branch (GitHub Pages deploys from `main` only); it is protected — no direct or force pushes, changes land via pull request, no human approval required.
- `dev` is the integration branch (protected against force pushes and deletion). **Task PRs target `dev` by default.**
- At stage/milestone end, merge `dev` into `main`, tag a release, and confirm the Pages deployment. See [docs/WORKFLOW.md](docs/WORKFLOW.md).

The top navigation has four entries — **Mindmap / Learning notes / Code
playground / Index** — identical on every page; architecture and the GitHub
repository are linked from the homepage.

- **[Learning workbench](https://code-chenxi.github.io/agent-starter/)** —
  today's tasks, real checklist progress (clickable checkmarks sync locally),
  stage entries, resume-reading, and fuzzy search over the checklist,
  knowledge points, documents, and code.
- **[Mindmap](https://code-chenxi.github.io/agent-starter/mindmap/)** — three
  views: the full 155-item map (stage level by default, expand level by
  level, node search + minimap), per-stage maps (Stage 0 / Stage 1 / Stage 2 App Development / Stage 3 Agent Development / Companion / Appendix · Misc), and a per-week
  map of the project plan (62 tasks, week picked from a dropdown).
- **[Code playground](https://code-chenxi.github.io/agent-starter/code/)** —
  all 155 examples in a Jupyter-Notebook layout: collapsible file list,
  highlighted `In [n]` code cells with green run buttons, separate `Out[n]`
  output cells, run-all, and jumps to the companion documents.
  Six file-list groups: Stage 0 Python (`python-lab/`, 16), Stage 1
  FastAPI (`ai-lab/`, 110 with Tutorial/Advanced/Deployment/How-To
  subgroups), Stage 2 App Development (`app-lab/`, 6), Stage 3 Agent
  Development (`agent-lab/`, 7), Companion topics (`companion-lab/`, 8),
  and Appendix · Misc (`misc-lab/`, 8),
  with Chinese document titles in the file list.
- **[Index](https://code-chenxi.github.io/agent-starter/search/)** — full
  search as an admin-style table (title / type tag / stage / required /
  open) with type, stage, and required-only filters, pagination, and an
  expandable detail row showing a content summary and path; the project
  board (weekly milestone cards) is a tab on this page.
- **In-site documentation** — repository Markdown documents render
  inside the site (no jumping back to GitHub), with left navigation, a page
  table of contents, syntax-highlighted code blocks with copy buttons,
  in-browser Python examples, reading progress with resume, Chinese/English
  UI switching, dark mode, and mobile layout.

## Learning curriculum (155 items)

The [FastAPI prerequisites checklist](docs/learning/fastapi-prerequisites.md)
tracks 155 items across Stage 0 Python, Stage 1 FastAPI, Stage 2 App
Development, Stage 3 Agent Development, Companion topics, and Appendix · Misc. Every item has a learning
document and a runnable example (learning materials are in Chinese).
Start from the [learning index](docs/learning/README.md).

| Stage | Focus | Items | Examples | Release |
|---|---|---:|---:|---|
| Stage 0 Python | Official Python Tutorial 3.15 (Chinese), 16 chapters | 16 | 16 | [stage0-v1.0.0](https://github.com/code-chenxi/agent-starter/releases/tag/stage0-v1.0.0) |
| Stage 1 FastAPI | Tutorial, Advanced, Deployment, How-To Recipes | 110 | 110 | [stage1-v1.0.0](https://github.com/code-chenxi/agent-starter/releases/tag/stage1-v1.0.0) |
| Stage 2 App Development | Project structure & config, database & ORM, auth & permissions, API testing, cache & background tasks, logging, errors & deployment | 6 | 6 | — |
| Stage 3 Agent Development | LLM API, tool calling & Agent loop, SSE, conversation persistence, RAG, MCP, reliability & evaluation | 7 | 7 | — |
| Companion | pytest, httpx, SQLite, logging, Docker, LLM, Agent Loop, evaluation | 8 | 8 | [stage4-v1.0.0](https://github.com/code-chenxi/agent-starter/releases/tag/stage4-v1.0.0) |
| Appendix · Misc | Type hints, decorators, async, HTTP, REST, Pydantic, CLI & Git | 8 | 8 | — |

Materials live in `docs/learning/stages/` (stage0, stage1, stage2,
stage3, howto, app, agent, stage4, misc); example code lives per group in
`python-lab/`, `ai-lab/` (stage1, stage2, deploy, howto),
`app-lab/`, `agent-lab/`, `companion-lab/`, and `misc-lab/` (one `main.py` per section),
which is what the code playground reads. The project itself is released as
[v0.16.0](https://github.com/code-chenxi/agent-starter/releases/tag/v0.16.0).

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m uvicorn app:app --reload
curl -s http://127.0.0.1:8000/health
```

On Windows, use `.venv\Scripts\python.exe` instead of `.venv/bin/python`.
Open `http://127.0.0.1:8000/docs` for the OpenAPI documentation, or run one
multi-step agent call:

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> review plan"}'
```

No key is configured by default, so the service runs fully offline in Mock
mode. To use a real OpenAI-compatible model, inject `AGENT_MODEL_MODE=real`
and `AGENT_MODEL_API_KEY` through the runtime environment (never commit keys).
Docker Compose is also supported: `docker compose up -d` binds
`127.0.0.1:8000` only and persists SQLite in a named volume.

Run the tests (offline, no API key needed):

```bash
.venv/bin/python -m pytest -q   # 1210 passed
```

## What's inside

- Provider-neutral model interface with an OpenAI-compatible implementation,
  a hand-written multi-step agent loop, and an optional LangGraph comparison.
- Typed tools with human approval, timeouts, and side-effect idempotency.
- SSE streaming, cancellation propagation, unified errors, request IDs.
- SQLite persistence for conversations, messages, tasks, approvals,
  idempotency records, and traces, with verified backup/restore tooling.
- Local Markdown RAG (BM25, citation checks, refusal without evidence) and
  MCP stdio server/client tool bridging.
- Fixed evaluation sets, health/readiness probes, metrics, structured logs,
  optional shared-token auth, rate limiting, and a CORS allowlist.
- Non-root container image, Compose setup, and deployment smoke checks.

Out of scope for now: multi-agent orchestration, a multi-user/organization
permission system, Redis/task queues, and a vector database.

## Repository layout

```text
app/                 FastAPI service (agent loop, tools, persistence, RAG, MCP, workbench builder)
docs/learning/       155-item checklist and stage materials
docs/weekly/         weekly task and acceptance records
docs/workbench/      Learning workbench source data and static pages
python-lab/          Stage 0 Python code
ai-lab/              Stage 1 FastAPI code
app-lab/             Stage 2 App Development code
agent-lab/           Stage 3 Agent Development code
companion-lab/       Companion topics code
misc-lab/            Appendix · Misc code
evaluation/          Fixed evaluation tasks and question sets
docs/knowledge/      Default local Markdown corpus
tests/               Offline pytest suite (1212 tests)
```

## Detailed reference

The sections below are the detailed operational reference: configuration,
auth, backup/restore, retention, API overview, limitations, and weekly
progress.

## Project scope

This is a testable, persistent, evaluable, and deployable single-agent
project, showcasing:

- a provider-neutral model interface with an OpenAI-compatible implementation;
- a hand-written multi-step Agent Loop with an optional LangGraph orchestrator
  for comparison (dependencies installed with the package);
- typed tools, human approval, timeouts, and side-effect idempotency;
- SSE streaming responses, cancellation propagation, unified errors, and
  request correlation;
- optional shared-token auth, single-process request rate limiting, an exact
  CORS Origin allowlist, runtime metrics, and readiness probes;
- SQLite conversations, messages, tasks, approvals, idempotency claims, and
  task traces, with a verified backup/restore CLI (see "Database backup and
  restore" below);
- fixed evaluation sets, retrieval evaluation, and framework consistency
  benchmarks;
- local Markdown RAG and MCP stdio tool calling;
- a non-root container image, Compose, health checks, and deployment smoke
  checks.

Out of scope for now: a multi-agent orchestration platform, a user/organization
permission system, Redis/task queues, a vector database, and hosted monitoring.
See the [execution plan](docs/roadmap/03-python_agent_12_week_execution_plan.md)
for the conditions under which these would be introduced.

## Tech stack

Python 3.11+, FastAPI, Pydantic 2, httpx, SQLite, pytest, the MCP Python SDK,
LangGraph 0.2 (optional orchestrator, dependencies installed with the package),
and Docker/Compose. The static workbench uses in-repository HTML/CSS/JS, with
no backend and no external CDN.

## Current capabilities

- `GET /health`: liveness probe; returns the effective model mode, orchestrator,
  and tool names without leaking configuration values, and stays open for
  container health checks.
- `GET /ready`: readiness probe; checks that the database is writable, the
  model mode, and the knowledge base state, returning `503 NOT_READY` if any
  check fails (see "Health and readiness" below).
- `GET /metrics`: in-process runtime metrics as JSON (request counts/status
  codes, average latency, agent run success/failure, model/tool calls, approval
  counts), reset on restart (see "Runtime metrics" below).
- `POST /agent`: runs a bounded multi-step tool loop and returns step
  correlation, model call count, and token usage.
- `POST /agent/stream`: pushes `status`, `tool_call`, `tool_result`, `token`,
  `error`, and `done` over SSE.
- Conversation and task APIs: create, list, search by title, rename, view,
  export, and delete conversations, and query tasks with restart-safe traces;
  `GET /tasks` lists task summaries across conversations by status (see "Task
  list" below).
- Approval API: high-risk tools pause before human approval; repeated approval
  does not re-execute side effects; `GET /approvals` lists approval summaries
  by status (see "Approval list" below).
- Tool API: `GET /tools` lists all registered tools (name, description,
  parameter Schema summary, whether approval is required, whether it has side
  effects), including MCP-bridged tools (see "Tool list" below).
- Knowledge API: Markdown loading, Chinese-friendly BM25, citation checks, and
  refusal without evidence.
- Evaluation: 25 fixed tasks, 10 RAG questions, and 6 manual/LangGraph
  comparison scenarios.
- MCP: a standalone stdio Server, an async Client, dynamic Schemas, and a tool
  registry bridge. Bridging passes through tool annotations: only tools
  explicitly marked `readOnlyHint` (and not destructive) can run directly;
  destructive, non-read-only, or unannotated tools conservatively require human
  approval by default and go through idempotency records as side effects.
- Reliability: bounded model retries, model/tool timeouts, persistent
  idempotency, cancellation cleanup, failure classification, and configurable
  token cost estimation.
- Graceful shutdown: when the lifespan closes, new Agent work is rejected
  first, in-flight runs are given a grace period to finish and are cancelled on
  timeout with their terminal state persisted, then MCP connections, the model
  client connection pool, and the owned database are closed in order (see
  "Graceful shutdown" below).
- Deployment: non-root image, read-only root filesystem, SQLite named volume,
  localhost-only binding, offline configuration validation, and HTTP smoke
  checks.
- Plan workbench: static pages generated from structured progress data showing
  the weekly milestones, 62 tasks, Issues/PRs, test status, and filtering,
  with no backend or external CDN.
- Auth, rate limiting, and CORS: an optional single shared API Token (covering
  everything except `/health`), single-client sliding-window rate limiting, and
  an exact Origin allowlist for browser cross-origin access, all off by default
  (see "API auth and approval audit", "Request rate limiting", and "CORS"
  below).
- OpenAPI documentation: `/docs` (Swagger UI), `/redoc`, and `/openapi.json`
  fully describe all endpoints (groups, summaries, parameters, and error
  response models); when a Token is configured, a Bearer security scheme is
  declared and Swagger UI's Authorize can debug directly with the Token (see
  "Running locally" below).
- Tests: 1210 offline pytest cases using injected models and Mock HTTP
  transport.

## Directory structure

```text
app/
  main.py                  FastAPI endpoints and dependency wiring
  core/                    Environment config, auth/rate limiting/CORS, stable errors, error handling, OpenAPI metadata
  agent/                   Hand-written loop, shared execution primitives, task lifecycle
  api/                     SSE formatting and disconnect-aware adapters
  models/                  Model contract, Mock, OpenAI-compatible client, retries
  tools/                   Built-in tools, typed Schemas, timeouts, registry
  approvals/               Human approval and side-effect idempotency
  persistence/             SQLite migrations, repositories, records, backup/restore CLI
  rag/                     Markdown, BM25, citations, retrieval evaluation
  mcp/                     MCP Server/Client, Schema bridge, smoke checks
  frameworks/              LangGraph adapter and consistency benchmark
  evaluation/              Fixed-task Runner and report generation
  observability/           Request context, logs, metrics, traces, failure classification, cost
  deployment/              Container config checks and HTTP smoke checks
  workbench/               project progress Schema, HTML generator, CLI
docs/knowledge/            Default local Markdown corpus
evaluation/                Fixed tasks, RAG corpus, question sets
tests/                     Offline pytest tests
docs/roadmap/              project plan and finalization rationale
docs/weekly/               Weekly tasks, acceptance, runs, limitations
docs/reports/              Reproducible evaluation and benchmark reports
docs/architecture.md       Architecture, request flow, trust boundaries
docs/demo.md               3-5 minute demo script
docs/workbench/            Structured progress data, static pages, styles, filter scripts
.github/workflows/pages.yml  Pages tests, build, validation, deployment
python-lab/ ai-lab/ app-lab/ agent-lab/ companion-lab/ misc-lab/  Self-study examples only; not part of the application
Dockerfile                 Non-root production container image
compose.yaml               Local safe binding, health checks, persistent volume
```

## Environment and installation

Python 3.11+ is required; running containers requires Docker Engine and the
Compose plugin.

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

On Windows, use `.venv\Scripts\python.exe`.

## Configuration

The default is `AGENT_MODEL_MODE=auto`; without a Key it falls back to Mock
automatically.

| Environment variable | Default | Description |
|---|---|---|
| `AGENT_MODEL_MODE` | `auto` | `auto`, `mock`, `real` |
| `AGENT_MODEL_API_KEY` | none | Read only from the runtime environment; never written to the repository, image, or responses |
| `AGENT_MODEL_BASE_URL` | `https://open.cdn01.cn/v1` | OpenAI-compatible API URL; validated before entering real mode with a Key: remote URLs must be `https` (plaintext `http` only for localhost/loopback), and embedded credentials, missing host, and query/fragment are rejected |
| `AGENT_MODEL_NAME` | `deepseek-v4.1-flash-1214` | Model name |
| `AGENT_MODEL_TIMEOUT_SECONDS` | `30` | Per-request model timeout |
| `AGENT_MODEL_MAX_ATTEMPTS` | `3` | Maximum model attempts (1-5) |
| `AGENT_MODEL_RETRY_BACKOFF_SECONDS` | `0.25` | Base backoff for retryable errors; the provider's `Retry-After` (seconds or HTTP-date) is a lower bound on the wait, and above 30 seconds it does not retry and errors directly |
| `AGENT_TOOL_TIMEOUT_SECONDS` | `10` | Tool execution timeout (max 300); synchronous handlers run in a thread and cannot be force-terminated on timeout, and a side-effect timeout is recorded as outcome unknown (`TOOL_OPERATION_OUTCOME_UNKNOWN`) and must not be retried directly |
| `AGENT_PROMPT_COST_PER_MILLION` | `0.50` | Estimated price per million prompt tokens (USD) |
| `AGENT_COMPLETION_COST_PER_MILLION` | `1.50` | Estimated price per million completion tokens (USD) |
| `AGENT_AGENT_MAX_STEPS` | `6` | Maximum Agent Loop steps (1-20) |
| `AGENT_MAX_TOOL_CALLS_PER_TURN` | `8` | Maximum tool_calls executed per model reply (1-32); extras are dropped without execution, reported back to the model, and recorded in `truncated_tool_calls` |
| `AGENT_MAX_TOOL_RESULT_CHARS` | `20000` | Character limit for tool results and model content (512-1000000); anything beyond is truncated with an original-length marker, identically for persistence and for feeding back to the model |
| `AGENT_MAX_TOOL_ARGUMENT_CHARS` | `20000` | Character limit for the serialized recorded tool arguments (512-1000000); recorded copies beyond it (steps, stream events, history, idempotency records) store only a summary marker. Valid non-approval tools still execute with full arguments; an approval tool whose arguments exceed the limit does not park, and reports `TOOL_ARGUMENTS_TOO_LARGE` so the model shrinks them; parked approval arguments are stored in full and executed exactly as approved |
| `AGENT_APPROVAL_TTL_SECONDS` | `86400` | Validity period for a pending approval tool action (1-2592000 seconds, default 24 hours); `expires_at` is persisted at creation, and after expiry approve/reject does not execute the tool and the approval and task fail terminally with `TOOL_APPROVAL_EXPIRED`; startup reconciliation sweeps expired pending approvals, and in a long-running process reading an approval/task also expires it lazily, with no need to wait for a restart or a decision attempt |
| `AGENT_IDEMPOTENCY_RETENTION_SECONDS` | `2592000` | Retention period for side-effect tool idempotency records (terminal `completed`/`failed`) (1-31536000 seconds, default 30 days); startup reconciliation sweeps expired terminal records, and `in_progress` records are never swept. **Security boundary: the retention period is the deduplication window** — once a record is swept, an approval with the same tool and same arguments is no longer recognized as a replay and will execute again; do not set retention shorter than your retry/replay cycle |
| `AGENT_RETENTION_DAYS` | `0` | Optional terminal-history retention period (days, 0-3650, see "Data retention sweep" below); `0`/unset = disabled and history is never auto-deleted; with a positive integer, startup reconciliation sweeps strictly expired terminal tasks/approvals and idle conversation messages; active/pending-approval work, conversations themselves, and idempotency records are never swept |
| `AGENT_ORCHESTRATOR` | `manual` | `manual` or `langgraph` |
| `AGENT_API_TOKEN` | none | Optional single shared API Token (see "API auth and approval audit" below); unset/blank = no auth; when configured, every endpoint except `/health` (including `/ready` and `/metrics`) requires `Authorization: Bearer <token>` |
| `AGENT_RATE_LIMIT_PER_MINUTE` | `0` | Optional per-client request rate limiting (see "Request rate limiting" below); `0`/unset = disabled; a positive integer (1-100000) is the per-client request limit per 60-second sliding window, and exceeding it returns `429 RATE_LIMITED` + `Retry-After` |
| `AGENT_CORS_ORIGINS` | none | Optional browser cross-origin allowlist (see "CORS" below); unset/blank = disabled and no `Access-Control-*` headers are returned; configure as comma-separated exact Origins (e.g. `https://app.example.com,http://localhost:5173`, at most 32), and the wildcard `*` is always rejected |
| `AGENT_SHUTDOWN_TIMEOUT_SECONDS` | `30` | Graceful shutdown grace period (seconds, 0-300, see "Graceful shutdown" below); on close, in-flight Agent runs first get this long to finish on their own and are cancelled on timeout; `0` = cancel immediately |
| `AGENT_DATABASE_PATH` | `data/agent.db` | SQLite file path (default database for the backup/restore/prune CLIs, see "Database backup and restore" and "Data retention sweep" below) |
| `AGENT_KNOWLEDGE_DIR` | `docs/knowledge` | Markdown knowledge base directory |

In `real` mode without a Key it still falls back to Mock; `mock` is always
offline. `/health` returns only the final effective mode. Real model Keys are
injected only through the operator shell or the deployment platform's runtime
environment.

### API auth and approval audit

No auth by default (the zero-config local flow is unchanged). Setting
`AGENT_API_TOKEN` enables single shared Token auth: every endpoint except
`GET /health` (including `/ready`, `/metrics`, `/docs`, and `/openapi.json`)
requires the request header `Authorization: Bearer <token>`, and a missing,
wrong, or malformed one uniformly returns a `401 UNAUTHORIZED` envelope (never
echoing any credential); `/health` is the only path that stays open, for
container health checks, and returns neither the Token nor auth configuration.
The readiness probe `/ready` reports dependency status and loads the knowledge
base index, so it is authenticated at the same level as ordinary endpoints:
orchestrator probes must carry the Token header (see "Health and readiness"
below); when no Token is configured it stays open, consistent with the local
zero-config flow. A Token may only be visible ASCII without whitespace; generate
a long random string (e.g. `openssl rand -hex 32`), inject it only through the
runtime environment, and never write it into the repository or image; rotation
means changing the environment variable and restarting.

```bash
export AGENT_API_TOKEN="<redacted>"
curl -s http://127.0.0.1:8000/conversations \
  -H "Authorization: Bearer $AGENT_API_TOKEN"
```

**Boundary: this is a single shared Token, not a multi-user system** — there are
no per-user credentials, roles, or permission scopes, and anyone holding the
Token has full API permissions (including approving high-risk tool calls); when
exposed externally it should still sit behind HTTPS / a reverse proxy, and the
Token must not be transmitted in plaintext. Approval decisions record the audit
fields `decided_by` + `decided_at` (visible via `GET /approvals/{id}` and the
approval list `GET /approvals`): with auth enabled, `decided_by` is a SHA-256
fingerprint prefix of the Token (`api-token:<12 hex digits>`, changing on
rotation, never storing the plaintext Token); with auth disabled it is recorded
as `anonymous`; for pending approvals, system terminal states such as expiry or
interruption, and historical approvals decided before the upgrade, `decided_by`
is `null`.

### Request rate limiting

Disabled by default (the zero-config local flow is unchanged). Setting
`AGENT_RATE_LIMIT_PER_MINUTE` to a positive integer enables rate limiting: each
client may send at most that many requests in a 60-second sliding window, and
exceeding it uniformly returns a `429 RATE_LIMITED` envelope with `Retry-After`
(the seconds until the oldest request in the window expires); rejected requests
do not count toward the window, so retrying early does not extend the wait. The
exact path `/health` is exempt, so container health checks are unaffected; all
other paths (including `/ready`, unknown paths, and `/docs`) count, and once
allowed they consume quota whether they ultimately succeed or error — the
readiness probe frequency must be counted in the rate-limit quota (e.g. probing
every 15 seconds is 4 per minute), and setting the quota too low will make the
probe itself receive `429` and falsely report not ready.

Client identity = the connection's client address + the fingerprint of the
configured API Token (an anonymous marker when auth is disabled), stored hashed;
logs and responses never record IPs or plaintext Tokens. When auth is not
configured, an `Authorization` header carried by the request does not
participate in identity, so rotating it cannot reset the quota;
`X-Forwarded-For` is not trusted (it can be forged without a trusted proxy
chain), so behind a reverse proxy all callers share the proxy address and one
quota; rate limiting by true source should be done at the proxy layer.

Middleware order: metrics → CORS (if enabled) → auth → rate limiting → request
body reading → routing. Unauthorized requests return `401` without consuming
rate-limit quota; rate limiting runs before request body reading, so over-limit
requests do not buffer the body; CORS preflight is answered before auth and rate
limiting and consumes no quota (see "CORS" below).

**Boundary: in-memory implementation, single-process counting** — counts reset
on process restart and are not shared across workers/replicas, so the effective
limit multiplies with the process count; for global rate limiting, implement it
at the reverse proxy or a shared storage layer. The number of tracked clients is
capped (the least recently active are evicted), so address rotation cannot grow
memory without bound.

### CORS (browser cross-origin access)

Disabled by default (the zero-config local flow is unchanged, and responses
carry no `Access-Control-*` headers). When the frontend and API are on different
origins (e.g. a dev server at `http://localhost:5173` calling
`http://127.0.0.1:8000`), set a comma-separated exact Origin allowlist:

```bash
export AGENT_CORS_ORIGINS="https://app.example.com,http://localhost:5173"
```

Each entry must be an exact Origin `scheme://host[:port]`: only `http`/`https`,
a host is required, embedded credentials, paths (a lone `/` is stripped), query,
and fragment are not accepted, the port must be valid, empty entries (e.g. a
trailing comma) are an error, and there may be at most 32; case, default ports
(80/443), and internationalized domain names are normalized to the serialized
Origin the browser actually sends, and duplicates are deduplicated.
Configuration errors are reported at startup without echoing the configured
values.

**Wildcards are always rejected**: `*`, `https://*.example.com`, and the opaque
origin `null` cannot be configured. The reason is that responses carry
credentials (`Access-Control-Allow-Credentials: true`, echoing the exact request
Origin and never returning `*`), and wildcards cannot be combined with
credentialed responses — there is no wildcard mode to misconfigure here; list
each frontend you want to allow explicitly. A non-local `http` Origin means the
page itself is transmitted in plaintext; outside local development, use an
`https` frontend.

Preflight (`OPTIONS` + `Origin` + `Access-Control-Request-Method`) allows the
methods the API actually provides (`GET`/`HEAD`/`POST`/`PATCH`/`DELETE`) and the
request headers `Authorization`, `Content-Type`, and `X-Request-ID`, with
preflight results cached for 600 seconds; among response headers, browser JS can
read `X-Request-ID`, `Retry-After`, and the export download's
`Content-Disposition`. Preflight from an Origin not on the allowlist fails
without `Access-Control-Allow-Origin`; methods/request headers outside the
allowed lists likewise fail preflight and are blocked by the browser.

The middleware order is metrics → CORS → auth → rate limiting → request body
reading → routing, so: preflight needs no Token (browser preflight never carries
`Authorization` anyway) and consumes no rate-limit quota, but is still counted
by runtime metrics; actual requests go through auth and rate limiting as usual,
and their `401`/`429` responses also carry CORS headers, so browser clients can
read the unified error envelope instead of an opaque network failure.

**Boundary: CORS is not auth.** An actual request from an Origin not on the
allowlist still executes on the server (including side effects); the browser
simply does not expose the response to the page; non-browser clients are
unaffected by CORS. Access control still relies on `AGENT_API_TOKEN` and the
network boundary. Conversely, once an allowlisted Origin obtains the Token, its
page JS can read all API responses (including the approval endpoints), so only
list frontends you trust.

### Graceful shutdown

When the process receives a termination signal (or the ASGI lifespan closes), it
wraps up in a fixed order rather than closing the database under a running turn:

1. **Reject new work**: once shutdown begins, `POST /agent`,
   `POST /agent/stream`, approval approve/reject, and `POST /knowledge/query`
   return the unified envelope `503 SERVICE_SHUTTING_DOWN` (if streaming has
   already started, the same code is reported as an SSE `error` event), and no
   new task is persisted. Read-only endpoints are unaffected.
2. **Wait for in-flight runs**: turns/streams/approval executions/knowledge
   queries already started get at most `AGENT_SHUTDOWN_TIMEOUT_SECONDS`
   (default 30 seconds, 0-300) to finish on their own; `0` means cancel
   immediately. Runs still unfinished after the timeout are cancelled; streaming
   responses end with SSE `error` (`SERVICE_SHUTTING_DOWN`) + `done`
   (`reason: service_shutting_down`) terminal events rather than a dropped
   stream, and tasks are persisted terminally as `SERVICE_SHUTTING_DOWN`
   (distinguished from a client disconnect's `CLIENT_DISCONNECTED`, with trace
   failure classification `service_shutdown`), leaving no `running` task for the
   next startup reconciliation. Work that ignores cancellation is waited on for
   only a few more seconds, then abandoned with a `shutdown.abandoned` log; it
   never hangs shutdown; a synchronous tool's worker thread cannot be
   force-terminated, and its side-effect outcome is unknown, with the same
   semantics as a tool timeout.
3. **Close resources in order**: tool registry close hooks (the MCP subprocess
   connections behind MCP-bridged tools; the same client bridged multiple times
   is closed only once) → the model client (the OpenAI-compatible client's own
   shared connection pool; an injected `httpx` client belongs to the caller and
   is not closed for them) → the internally owned SQLite repository (an injected
   repository still belongs to the caller and is not closed for them). A failure
   in any step only logs `shutdown.resource_close_failed` (resource name +
   exception type) and continues, without skipping later closes.

The whole shutdown has structured logs: `shutdown.started` /
`shutdown.cancelling` / `shutdown.drained` / `shutdown.complete`, carrying only
in-flight/cancelled/abandoned counts and the grace period, no content. Note the
ownership boundary: the model client and tool registry close hooks passed to
`create_app` are owned by application shutdown; one application instance goes
through exactly one lifecycle, and after shutdown the same instance must not be
reused to serve. The container orchestrator's termination grace period should be
longer than `AGENT_SHUTDOWN_TIMEOUT_SECONDS`, or the process will be force-killed
before wrapping up completes.

### Runtime metrics

`GET /metrics` returns an aggregate counter snapshot for the current process:

```json
{
  "requests": {"total": 12, "by_status": {"200": 10, "404": 2},
               "average_latency_ms": 3.21},
  "agent_runs": {"total": 3, "succeeded": 2, "failed": 0,
                 "awaiting_approval": 1},
  "model_calls": {"total": 5},
  "tool_calls": {"total": 3},
  "approvals": {"created": 1, "approved": 0, "rejected": 0}
}
```

Counting rules:

- **Requests**: every HTTP request that produces a response counts, including
  `401`/`429`/`413` rejections and `/health`; `by_status` buckets by status code,
  and `average_latency_ms` is the average latency of counted requests (streaming
  responses count until the stream ends or disconnects). The current `/metrics`
  request is counted only after the snapshot is generated and appears in the next
  snapshot; requests that disconnect without producing a response do not count.
- **Agent runs**: each prepared (task-persisted) synchronous/streaming run counts
  exactly once: normal completion is `succeeded`; tool failure, exceeding the
  step limit, model error, and cancellation are `failed`; parking for approval is
  `awaiting_approval`. `succeeded` and `awaiting_approval` count only after the
  completion/parking is successfully persisted; a run whose persistence fails
  (the endpoint returns `503 PERSISTENCE_ERROR`) counts as `failed` (model/tool
  counts are kept), so the endpoint never errors while metrics report success, and
  `awaiting_approval` never disagrees with approvals `created`. Requests that
  fail preparation (conversation not found, conversation busy, cancelled while
  queued) are not runs.
- **Model/tool calls**: consistent with the task record, taking the run result's
  `model_calls` and the number of recorded tool steps (a failed model attempt
  that reports no usage does not count toward `model_calls`; pending-approval and
  rejected tool steps are recorded calls and count toward `tool_calls`, and
  approved execution is not counted again). A cancelled run with no result counts
  only as `failed`; its model call count is unknown and not counted. Model calls
  from knowledge queries are not Agent runs and do not count.
- **Approvals**: `created` is the number of approvals created by parking;
  `approved`/`rejected` count only the one time a decision actually takes effect,
  and repeated approve/reject is not counted again; expired approvals count only
  in `created`.

Storage is bounded: only scalar counters, status-code buckets (at most 100-599),
and the latency sum/count; no per-request samples are stored, and there is no
breakdown by client, path, or tool; request parameters, tool arguments, Tokens,
and client IPs are never recorded and never appear in responses. With auth
enabled, `/metrics` requires a Token like every endpoint except `/health`
(`/health` stays open); with rate limiting enabled it is likewise covered by rate
limiting.

**Boundary: single-process in-memory counting** — counts accumulate only within
the current process, reset on restart, and are not shared across workers/replicas;
each process reports only its own traffic. For cluster-wide numbers, aggregate
the per-process snapshots (or structured logs) externally; do not treat a
single-process snapshot as a global total.

### Structured logs

Logs for the Agent run path are single-line JSON (`event` + fields), tied together
by two correlation ids: `request_id` identifies one HTTP request (or one
programmatic run, the same as the response header `X-Request-ID` and the
`request_id` in the error envelope), and `task_id` identifies the persisted Agent
task. The hand-written loop and LangGraph orchestration, and synchronous and
streaming transports, follow the same rules:

- **Runs/model/tools**: `agent.run.finished`, `agent.run.cancelled`,
  `agent.model.failed`, model retries (`model.request.retrying` /
  `model.request.retry_after_too_long`), `agent.tool.executed`,
  `agent.tool.failed` / `agent.tool.timeout`, and truncation/drop events all carry
  the turn's `request_id` and `task_id` — including when a programmatic call passes
  `request_id` explicitly, without depending on HTTP middleware. When a synchronous
  tool handler completes late in a background thread after timing out,
  `tool.handler.late_completion` still carries the original run's two ids (captured
  at the timeout moment, not lost when the request context is restored).
- **Approvals**: after parking is persisted, `approval.parked` is logged (the
  original run's `request_id`); the one time an approve/reject actually takes
  effect, `approval.decided` is logged (the decision request's `request_id`, with
  `task_id` pointing back to the parked task; repeated decisions are not logged
  again); an approval tool execution failure logs `approval.tool.failed`, and
  cancellation logs `approval.execution.cancelled`. All three carry `approval_id`,
  the tool name, and the result status.
- **No argument content is logged**: logs record only the argument count
  (`argument_count`), not argument names or values; handler exceptions log only the
  exception type and error code, not the exception message or stack trace (the
  message may embed argument values); credential fields such as `decided_by`,
  Tokens, and API Keys are redacted to `[redacted]` even if mistakenly passed into
  log fields, and field values that cannot be JSON-serialized are replaced with a
  type placeholder rather than crashing the log call.

Filtering by `task_id` reconstructs a run's model retries, tool executions, and
approval process; filtering by `request_id` reconstructs all logs for one request
(including an approval decision request).

### Health and readiness

The two probes have different jobs; do not mix them up:

- `GET /health` (liveness): returns `200` as long as the process is alive and can
  route; it does not check dependencies. It is the only open path, and the
  Dockerfile/Compose container health checks hit it — restarting a container cannot
  fix a broken dependency, so the liveness check must not push the container into a
  restart loop.
- `GET /ready` (readiness): whether the instance can take traffic right now. All
  checks passing returns `200`; any failure returns `503`, and the orchestrator/load
  balancer drains traffic accordingly without restarting.

```json
{"status": "ready", "mode": "mock",
 "checks": {"database": "ok", "model": "ok", "knowledge": "ready",
            "shutdown": "ok"}}
```

On failure it is the unified error envelope plus per-check status (probes look only
at the status code; operators look at `checks`):

```json
{"status": "not_ready", "mode": "mock",
 "checks": {"database": "error", "model": "ok", "knowledge": "ready",
            "shutdown": "ok"},
 "error": {"code": "NOT_READY", "message": "Service is not ready yet",
           "request_id": "..."}}
```

The four checks:

- **database**: inserts a probe row inside a transaction that always rolls back,
  verifying the real write path (write lock, Schema, page allocation); on success
  no data is persisted and the probe row never appears in lists; a read-only or
  corrupted database, a missing Schema, or a write lock held beyond the busy-wait
  timeout (5 seconds; set the probe timeout longer than this) all fail.
- **model**: verifies configuration only and does not contact the provider (no cost,
  and a provider outage does not flap readiness; it surfaces as per-request model
  errors). Explicitly setting `AGENT_MODEL_MODE=real` but actually running Mock for
  lack of a Key is judged not ready — the operator wants a real model; a deliberate
  `mock` and an `auto` fallback to Mock are both ready.
- **knowledge**: reuses the knowledge base status. Both `ready` and `empty` pass (chat
  can still serve with an empty base, and it may have been deliberately emptied;
  `checks` truthfully reports `empty` for separate alerting); `unavailable`
  (documents exist but cannot be loaded) is judged not ready. The knowledge index is
  cached in-process: each status/query first checks the corpus by file signature
  (relative path, inode, size, mtime/ctime); if unchanged it reuses the built index
  without re-reading documents, and after edits/additions/deletions/renames the next
  call rebuilds automatically; load failures are not cached, so fixing them recovers
  without a restart.
- **shutdown**: once graceful shutdown begins (while draining in-flight runs), new
  Agent work is already rejected with `503 SERVICE_SHUTTING_DOWN` and readiness
  fails immediately (`shutdown: "error"`), so the orchestrator drains traffic; the
  `/health` liveness probe still returns `200` and does not push a draining container
  into a restart loop.

Responses contain only check names and status words: no database/knowledge base
paths, model names, provider URLs, Keys, Tokens, or document counts, and internal
details of check exceptions go only to logs, never to responses.

**Auth policy**: `/ready` is at the same level as `/metrics` — with
`AGENT_API_TOKEN` enabled, probes must carry a Token, and with rate limiting enabled
the probe frequency counts toward the quota; with no Token configured it is open,
consistent with the local zero-config flow. Orchestrator probe example:

```bash
curl -s http://127.0.0.1:8000/ready \
  -H "Authorization: Bearer $AGENT_API_TOKEN"
```

## Running locally

```bash
.venv/bin/python -m uvicorn app:app --reload
curl -s http://127.0.0.1:8000/health
```

Open `http://127.0.0.1:8000/docs` for the OpenAPI documentation (`/redoc` is the
read-only version, `/openapi.json` is the machine-readable Schema). All 21 endpoints
are grouped under operations / agent / conversations / knowledge / tasks / approvals /
tools, each with a summary, description, parameter descriptions, and error responses
annotated by what is actually returned: errors are uniformly the
`{"error": {"code", "message", "request_id"}}` envelope (validation failures `422`
additionally carry `error.details`), not FastAPI's default `HTTPValidationError`
shape; streaming endpoints are annotated `text/event-stream` and export endpoints as
attachment downloads. With no Token configured the docs are open and Try it out can
call directly; with `AGENT_API_TOKEN` configured, `/docs` and `/openapi.json`
themselves also require a Token (in a browser, open them through a tool that can set
headers or a reverse proxy), the Schema declares the `ApiToken` Bearer security
scheme on all endpoints except `GET /health`, and after entering the Token via Swagger
UI's Authorize, Try it out calls with `Authorization: Bearer <token>`. The documentation
declarations do not change any runtime behavior. One multi-step call:

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> review plan"}'
```

Streaming call:

```bash
curl -N -X POST http://127.0.0.1:8000/agent/stream \
  -H "content-type: application/json" \
  -d '{"text":"multi 7*6 -> stream plan"}'
```

Using a real OpenAI-compatible model:

```bash
AGENT_MODEL_MODE=real AGENT_MODEL_API_KEY="<your-key>" \
.venv/bin/python -m uvicorn app:app --reload
```

## Docker Compose

Compose binds only `127.0.0.1:8000` by default, SQLite lives in the named volume
`agent-data:/data`, the root filesystem is read-only, and all Linux capabilities are
removed. The image and Compose container health checks hit the open liveness probe
`/health`; use `/ready` for readiness judgments (with a Token when auth is enabled, see
"Health and readiness" above), and do not point the container health check at `/ready`,
or a dependency failure will push the container into a restart loop instead of draining
traffic.

```bash
docker compose build
docker compose up -d
docker compose ps
curl -s http://127.0.0.1:8000/health
```

Configuration is passed in from the current shell, not written into the image or
Compose: all environment variables in the table above (except `AGENT_DATABASE_PATH`,
fixed to the named volume, and the in-image `AGENT_KNOWLEDGE_DIR`) are passed through
Compose, and variables not set in the shell stay empty so the application uses its
defaults. Real model example:

```bash
export AGENT_MODEL_MODE=real
export AGENT_MODEL_API_KEY="<your-key>"
docker compose up -d --force-recreate
```

```bash
.venv/bin/python -m app.deployment --files-only --root .
.venv/bin/python -m app.deployment --base-url http://127.0.0.1:8000
```

`docker compose down` keeps the data volume; only explicitly using `--volumes` deletes
the database. With auth off by default, the API should not be exposed directly to the
public internet through this Compose file; before exposing it externally, set
`AGENT_API_TOKEN` (plus rate limiting as needed; list only trusted frontends in the CORS
allowlist) and terminate TLS at the reverse proxy layer.

## Database backup and restore

Conversations, messages, tasks, approvals, and idempotency records all live in a single
SQLite file (`AGENT_DATABASE_PATH`, default `data/agent.db`). Do not copy this file
directly while the service is running: in WAL mode the latest commits may exist only in
the `-wal` sidecar file, and a manual copy can miss data or capture a torn state. Use
the built-in CLI:

```bash
# Backup (can run while the service is up; the online backup API takes a consistent snapshot)
.venv/bin/python -m app.persistence backup backups/agent-2026-12-20.db

# Verify a backup file (without modifying it)
.venv/bin/python -m app.persistence verify backups/agent-2026-12-20.db

# Restore (stop the service first, then overwrite; an existing target requires explicit --force)
.venv/bin/python -m app.persistence restore backups/agent-2026-12-20.db --force
```

The `--database` for `backup`/`restore` defaults to `$AGENT_DATABASE_PATH` or
`data/agent.db`; on success one line of JSON is printed (action, source/target paths,
byte count, integrity, and table list), and on failure the exit code is 1 with the reason
on stderr.

Policy (all fail closed):

- **Backup**: writes via the SQLite online backup API to a temporary file in the target
  directory, and atomically moves it into place only after verification passes
  (`integrity_check` + `foreign_key_check` + required tables present), with file
  permissions `0600` (it contains full conversations and tool arguments); a verification
  failure leaves no file behind. If the source database is already corrupted, the backup
  fails with an error rather than delivering a corrupted copy as a backup — it is not a
  forensic salvage tool. An existing target is not overwritten unless `--force` atomically
  replaces it.
- **Verify**: accepts only standalone backup files. A file with `-wal`/`-journal`
  sidecars next to it was manually copied from a running database and may be missing
  unflushed commits, so it is always rejected; regenerate it with `backup` above.
  Corrupted, truncated, foreign-key-violating, or table-missing files (not this service's
  database) are likewise rejected.
- **Restore**: verifies the backup first, then touches the target, and verifies the
  restore result once more before moving it into place. An existing target without
  `--force` is rejected; even with `--force`, if the target has `-wal`/`-shm`/`-journal`
  sidecar files (the service is still running or did not shut down cleanly) or is held
  under a write lock by another connection, it is rejected — **the service must be stopped
  before restoring**; a clean shutdown checkpoints and removes the sidecar files. If a
  process crash left sidecar files behind and you are sure you want to discard the current
  database, first move the database together with its sidecar files away, then restore to
  the now-vacant target path. If the target file is already corrupted, `--force` restore is
  designed exactly for that and can overwrite directly.
- **Path safety**: `:memory:`, directories, nonexistent sources, non-SQLite files, a
  target that is the same file as the source (including hard links), and a target that is
  a symlink are all rejected without modifying any existing file; failures leave no
  temporary files.

With a Compose deployment the database is in a named volume: run the same commands inside
the container and write the backup to a mounted-out directory, or stop the container first
and then operate on the file in the volume; do not copy volume files directly from the host
while the container is running.

## Data retention sweep

Terminal tasks, decided approvals, and messages grow over time. The retention sweep is an
optional policy that is **disabled by default**: without `AGENT_RETENTION_DAYS` configured
(or set to `0`), history is never auto-deleted; set to a positive integer (1-3650 days),
each startup sweeps strictly expired terminal history (older than `now - days`) once, after
interrupted-work reconciliation. It can also be run manually at any time with the CLI;
`--days` must be given explicitly and `AGENT_RETENTION_DAYS` is not read:

```bash
# Check the counts first: a dry-run reports the exact counts a real sweep would delete right now, deleting nothing
.venv/bin/python -m app.persistence prune --days 90 --dry-run

# After confirming, run the real sweep (can run while the service is up)
.venv/bin/python -m app.persistence prune --days 90
```

`--database` defaults to `$AGENT_DATABASE_PATH` or `data/agent.db`. On success one line of
JSON is printed: `action`, `database`, `retention_days`, `cutoff`, `dry_run`, and `counts`
(the three counts `approvals`/`tasks`/`messages`; in a dry-run these are the "would delete"
counts). Argument errors exit with code 2; an unavailable database exits with code 1 and the
reason on stderr.

Sweep scope (only strictly expired rows are deleted):

- **Terminal tasks** (`completed`/`failed`, by `finished_at`, falling back to `updated_at`
  for old rows missing it), deleted together with all their approvals, which are counted;
- **Terminal approvals** (`approved`/`rejected`/`failed`, by `updated_at`), only when their
  task is also terminal or nonexistent — an approval whose task is still
  `awaiting_approval` holds an execution result yet to land and is never deleted, however
  old;
- **Messages** (by `created_at`), only in conversations with no active task and no
  pending/executing approval, so a live turn never has its history pulled out.

Safety boundaries:

- `pending`/`running`/`awaiting_approval` tasks and `pending`/`executing` approvals are
  **never deleted**; a terminal task still carrying such an approval is kept whole.
- **Conversations themselves are never deleted**: the sweep only clears expired history;
  conversation titles and messages/tasks within the retention period remain; to delete a
  whole conversation use `DELETE /conversations/{id}`.
- **Idempotency records are not the sweep's business**: they are the deduplication window
  for side-effect tools and are swept only by `AGENT_IDEMPOTENCY_RETENTION_SECONDS` during
  startup reconciliation.
- Rows with unparseable, timezone-less, or future timestamps are always kept (fail closed);
  history is never deleted based on a guessed date.
- Selection and deletion happen in a single transaction: running the CLI while the service
  is up is safe, and a failure rolls back entirely rather than deleting half.
  `:memory:`, directories, nonexistent files, non-SQLite files, and databases missing
  required tables are all rejected without creating or modifying any file.
- **Deletion is irreversible** and there is no recycle bin; already-executed tool side
  effects are not undone by it. Run `--dry-run` first to check the counts, and back up per
  the previous section first if the history might still be needed.

## Plan workbench

Online at: <https://code-chenxi.github.io/agent-starter/>

The pages are generated from `docs/workbench/progress.json` and include the status of the
12 milestones and 62 tasks, Issue/PR links, and per-week test counts; they support title
search and status filtering, with no backend and no CDN.

Regenerate and preview locally:

```bash
.venv/bin/python -m app.workbench \
  --data docs/workbench/progress.json \
  --output docs/workbench/index.html
.venv/bin/python -m http.server 8080 --directory docs/workbench
```

Open `http://127.0.0.1:8080/`. On `main`, when workbench-related paths change
(`app/workbench/`, `docs/workbench/`, workbench tests, `pyproject.toml`, or the workflow
itself), GitHub Actions runs the full test suite, regenerates and validates the pages, and
deploys `docs/workbench`; merges touching other paths do not trigger a Pages deployment.

## API overview

| Method and path | Purpose |
|---|---|
| `GET /health` | Liveness probe: mode, orchestrator, tools (open) |
| `GET /ready` | Readiness probe: database writable / model mode / knowledge base state, `503 NOT_READY` on failure (see "Health and readiness" above) |
| `GET /metrics` | In-process runtime metrics snapshot (see "Runtime metrics" above) |
| `POST /agent` | Run an Agent task synchronously |
| `POST /agent/stream` | SSE streaming execution and cancellation |
| `POST/GET /conversations` | Create or list conversations (`GET` supports `q` title substring search, see below) |
| `GET /conversations/{id}` | Conversation, message, and task history (`messages_limit/offset`, `tasks_limit/offset` pagination, default 500 each, response includes `*_total` and `*_truncated` markers) |
| `PATCH /conversations/{id}` | Rename a conversation (see below) |
| `GET /conversations/{id}/export` | Export a conversation JSON archive (redacted summary, see below) |
| `DELETE /conversations/{id}` | Delete a conversation and its messages, tasks, and approvals (irreversible, see below) |
| `GET /tasks` | List task summaries across conversations by status (paginated, see "Task list" below) |
| `GET /tasks/{id}` | Task status, steps, usage, and timestamps |
| `GET /tasks/{id}/trace` | Lifecycle, tool events, failure classification, and cost |
| `GET /approvals` | List approval summaries by status (paginated, see "Approval list" below) |
| `GET /approvals/{id}` | View high-risk tool approval details |
| `POST /approvals/{id}/approve` | Approve and execute a high-risk tool (repeated approval does not re-execute) |
| `POST /approvals/{id}/reject` | Reject a high-risk tool |
| `GET /tools` | List registered tools with approval/side-effect markers (see "Tool list" below) |
| `GET /knowledge/status` | Knowledge base status |
| `POST /knowledge/query` | Answer with citations or explicitly refuse |

### Conversation rename and search

`PATCH /conversations/{id}` with `{"title": "..."}` renames a conversation and returns
the updated conversation record on success. The title is stripped of leading/trailing
whitespace; after stripping it must be non-empty and at most 200 characters (consistent
with creation); non-compliant titles return `422 VALIDATION_ERROR` without changing the
original title; a nonexistent conversation returns the unified
`404 CONVERSATION_NOT_FOUND` envelope. Renaming refreshes `updated_at`, moving the
conversation to the front of the list immediately.

```bash
curl -s -X PATCH http://127.0.0.1:8000/conversations/<conversation-id> \
  -H 'Content-Type: application/json' \
  -d '{"title": "New title"}'
```

`GET /conversations?q=<keyword>` filters the list by title substring: the keyword is at
most 200 characters after stripping leading/trailing whitespace, and a blank or omitted
keyword means no filtering; ASCII letters are case-insensitive and other text matches
verbatim. The keyword enters SQL as a bound parameter, so wildcards such as `%`, `_`, and
backslash match literally, and injection-style input matches only conversations whose
title really contains that text. `limit`/`offset` pagination and ordering by `updated_at`
descending are exactly as in the unfiltered list.

```bash
curl -s 'http://127.0.0.1:8000/conversations?q=title&limit=20&offset=0'
```

Auth and rate limiting apply to rename and search as well (consistent with every endpoint
except `/health`).

### Conversation export

`GET /conversations/{id}/export` returns a versioned JSON archive (`export_version: 1`,
`exported_at`, conversation metadata, full messages, task summaries, and approval
summaries) downloaded as an attachment (`conversation-<id>.json`); a nonexistent
conversation returns the unified `404 CONVERSATION_NOT_FOUND` envelope.

```bash
curl -s -OJ http://127.0.0.1:8000/conversations/<conversation-id>/export
```

All three collections — messages, tasks, and approvals — can be paginated:
`messages_limit/offset`, `tasks_limit/offset`, `approvals_limit/offset` (default 500
each, maximum 2000, offset cap consistent with the detail endpoint), and the response
includes the corresponding `*_total` and `*_truncated` markers so a paginated result is
never mistaken for a complete export; a single task exports at most 500 steps, likewise
with `steps_total`/`steps_truncated` markers. Metadata, the three paginated collections,
and totals come from a single snapshot read (the conversation detail endpoint works the
same way): concurrent renames, appends, or deletions cannot make pagination disagree with
totals, and a concurrent deletion either exports the complete pre-deletion archive or
returns 404, never a half-deleted mixed result; lazy approval expiry triggered by the
export is also reflected in the metadata.

**Redaction policy:** message and task input/output are exported in full (that is the
conversation itself), but raw tool arguments, previews inside over-limit argument
summaries, tool results, step and approval error messages, approval arguments and results,
and the approval decision-maker `decided_by` are never exported — steps and approvals
appear only as result summaries (tool, status, duration, error code, argument count,
timestamps, etc.), itemized in the response's `redaction` field. To see raw arguments, use
the task/approval detail endpoints; do not treat the export file as a complete audit
record. Auth and rate limiting apply to export as well (consistent with every endpoint
except `/health`).

### Conversation deletion

`DELETE /conversations/{id}` deletes the conversation and all its messages, tasks, and
approval records in a single transaction, returning `{"deleted": true,
"conversation_id": "...", "deleted_counts": {"approvals": n, "tasks": n, "messages": n}}`
on success; afterwards `GET /conversations/{id}` returns `404 CONVERSATION_NOT_FOUND`, and
repeated deletion returns the same 404 envelope. **Deletion is irreversible** and there is
no recycle bin; already-executed tool side effects are not undone by deleting the
conversation.

**Active guard:** as long as the conversation still has unfinished tasks
(`pending`/`running`/`awaiting_approval`, i.e. executing or with a pending approval
action), deletion always returns `409 CONVERSATION_BUSY` and deletes nothing — wait for
the task to finish, or approve/reject the pending action, then delete. A pending approval
action older than `AGENT_APPROVAL_TTL_SECONDS` is lazily expired at deletion time and does
not block deletion forever.

Side-effect tool idempotency records are **not deleted with the conversation**: they are a
global deduplication window not attached to any conversation, and deleting them would let
an approval with the same tool and same arguments be treated as a new action and execute
again; they are swept only by the `AGENT_IDEMPOTENCY_RETENTION_SECONDS` retention period.
Auth and rate limiting apply to the deletion endpoint as well (consistent with every
endpoint except `/health`).

```bash
curl -s -X DELETE http://127.0.0.1:8000/conversations/<conversation-id>
```

### Task list

`GET /tasks` lists task summaries across conversations (newest first), so in-progress,
awaiting-approval, or failed tasks can be discovered without knowing a conversation or
task id first:

```bash
curl -s 'http://127.0.0.1:8000/tasks?status=failed&limit=20&offset=0'
```

`status` is optional and accepts only the five values `pending`, `running`,
`awaiting_approval`, `completed`, and `failed`; any other value returns
`422 VALIDATION_ERROR` rather than silently degrading to an unfiltered list.
`limit`/`offset` pagination is consistent with the approval list (`limit` default 50,
maximum 200, with a unified offset cap), and the response is `{"tasks": [...],
"tasks_total": n, "tasks_truncated": bool}`, with pagination and totals from a single
snapshot read; an out-of-range offset returns an empty page with the total unchanged.

Summaries include the task/conversation ids, request id, status, error code `error_code`,
token usage `usage`, model call count `model_calls`, and created/updated/started/finished
timestamps. Steps `steps` (raw tool arguments and results), full input/output
`input_text`/`output_text`, and the error message `error_message` never appear in
summaries, and the repository query does not read those columns at all — corruption in
them does not block the list (task details still fail closed on corruption); `usage` is a
column summaries do read, and its corruption fails closed like the detail view, returning
`503 PERSISTENCE_ERROR` without echoing content. To see steps and full text, use
`GET /tasks/{id}`.

Before filtering and counting, the list first globally lazily sweeps expired approvals: a
task whose pending approval exceeds `AGENT_APPROVAL_TTL_SECONDS` no longer appears under
`status=awaiting_approval`, but appears in the same response under `status=failed` with
`TOOL_APPROVAL_EXPIRED`, with no need to wait for a restart, a decision attempt, or reading
the detail first. Auth and rate limiting apply to the list as well (consistent with every
endpoint except `/health`).

### Approval list

`GET /approvals` lists approval summaries across conversations (newest first), so pending
actions can be discovered without knowing an approval id first:

```bash
curl -s 'http://127.0.0.1:8000/approvals?status=pending&limit=20&offset=0'
```

`status` is optional and accepts only the five values `pending`, `executing`, `approved`,
`rejected`, and `failed`; any other value returns `422 VALIDATION_ERROR` rather than
silently degrading to an unfiltered list. `limit`/`offset` pagination is consistent with
the conversation list (`limit` default 50, maximum 200, with a unified offset cap), and
the response is `{"approvals": [...], "approvals_total": n, "approvals_truncated": bool}`,
with pagination and totals from a single snapshot read; an out-of-range offset returns an
empty page with the total unchanged.

Summaries include the approval/task/conversation ids, tool call id, tool name, status,
error code, created/updated/expires/decided times, and the audit field `decided_by` (a
Token fingerprint or `anonymous`, never containing plaintext credentials; `null` for
pending approvals and system terminal states such as expiry). Raw tool arguments
`arguments`, the tool result `result`, and the error message `error_message` never appear
in summaries, and the repository query does not read those columns at all — corruption in
them does not block the list (approval details still fail closed on corruption); to see raw
arguments, use `GET /approvals/{id}`. Unlike the conversation export's redacted summary,
the list is an operations/audit view, so it carries the `decided_by` fingerprint.

Before filtering and counting, the list first globally lazily sweeps expired approvals: a
pending approval exceeding `AGENT_APPROVAL_TTL_SECONDS` no longer appears under
`status=pending`, but appears in the same response under `status=failed` with
`TOOL_APPROVAL_EXPIRED` (its waiting task terminally fails in sync), with no need to wait
for a restart, a decision attempt, or reading the detail first. Auth and rate limiting
apply to the list as well (consistent with every endpoint except `/health`).

### Tool list

`GET /tools` lists all registered tools sorted by name, so what the Agent can call and
which calls pause for human approval can be known without reading source code:

```bash
curl -s http://127.0.0.1:8000/tools
```

The response is `{"tools": [...], "tools_total": n}`, each item containing `name`,
`description`, `parameters` (a parameter Schema summary: `type`, `properties`, `required`,
`additionalProperties`, and length/pattern/numeric/enum constraints), `requires_approval`,
and `side_effect`. Among the built-in tools, only `delete_record` requires approval and is
a side effect; the rest can execute directly. Tools registered via the MCP bridge are
ordinary registry entries and are likewise listed with their registration-time markers:
those explicitly marked `readOnlyHint` (and not destructive) can execute directly, while
destructive, non-read-only, or unannotated ones are conservatively marked as requiring
approval + side effect. Nested parameter models are presented with renamed `$defs`
(`definition_0`, etc.) + `$ref`, and references still resolve.

Summaries do not leak implementation internals: handler callables, parameter model class
names (the Schema `title` and original `$defs` names), parameter defaults, and timeout
configuration never appear. Auth and rate limiting apply to the list as well (consistent
with every endpoint except `/health`); with a Token configured, the tool list is not
public; `/health` still returns only tool names for container health checks.

The request body limit is 64 KiB (both declared length and chunked transfer count);
exceeding it returns `413 REQUEST_BODY_TOO_LARGE` before entering the handling logic. The
unified error structure is `{"error":{"code":"...","message":"...","request_id":"..."}}`.
An SSE failure first sends `error`, then `done` (`ok=false`); a mid-execution failure keeps
`result`, so the steps, model calls, and token usage already produced remain available for
the persisted task and trace.

## Testing and evaluation

Full offline test suite:

```bash
.venv/bin/python -m pytest -q
```

Current expectation: `1210 passed`.

Fixed 25-task evaluation:

```bash
.venv/bin/python -m app.evaluation \
  --json-output docs/reports/week6-baseline.json \
  --markdown-output docs/reports/week6-baseline.md
```

Fixed 10-question RAG evaluation:

```bash
.venv/bin/python -m app.rag.evaluation \
  --json-output docs/reports/week7-rag-baseline.json \
  --markdown-output docs/reports/week7-rag-baseline.md
```

Hand-written loop vs. LangGraph consistency benchmark:

```bash
.venv/bin/python -m app.frameworks.benchmark \
  --iterations 15 \
  --json-output docs/reports/week9-framework-comparison.json \
  --markdown-output docs/reports/week9-framework-comparison.md
```

Real stdio MCP smoke check:

```bash
.venv/bin/python -m app.mcp --list
.venv/bin/python -m app.mcp '12*8+5'
```

Current baseline: fixed tasks `25/25`, tool selection `19/19`, arguments `19/19`, error
handling `10/10`; RAG retrieval `10/10`; manual/LangGraph comparison `6/6`. The Week 10
rerun showed no behavioral regression versus Week 6; see the
[evaluation report](docs/reports/week10-evaluation.md).

## Execution flow

1. Middleware from outermost to innermost: runtime metrics counting, optional Token auth
   (except `/health`), optional request rate limiting, request context (correlating
   `request_id`, 64 KiB request body limit); FastAPI validates the input and creates or
   reuses a conversation in SQLite.
2. `AgentService` chooses the hand-written loop or LangGraph and requests the model
   through the unified `ModelClient`.
3. After the response is validated by Pydantic, tool calls go through allowlist,
   argument, timeout, and approval checks; side-effect tools additionally go through a
   persistent idempotency claim.
4. Tool results are fed back to the model under their original `tool_call_id` until
   completion, waiting for approval, or reaching the step limit. Calls after a
   pending-approval call in the same turn do not execute; they are recorded as `cancelled`
   steps and counted in `dropped_tool_calls`, never silently dropped.
5. Output, steps, usage, and error status are persisted; the ordinary response or SSE
   returns the unified contract.

For the full components, module responsibilities, and trust boundaries, see the
[architecture document](docs/architecture.md).

## Known limitations

- The current execution environment has no Docker CLI; image builds and actual container
  restarts need re-verification on a Docker host.
- No real model provider request has been made from this environment; the compatible
  client is covered by MockTransport and injected clients, and runtime Keys are provided
  by the deployer.
- Compose is for local demonstration only; public deployment needs the built-in optional
  Token auth and rate limiting enabled, plus external TLS and secrets management (a single
  shared Token is not a multi-user permission system).
- RAG is BM25 over a small corpus; synonym/paraphrase recall is limited, and document
  upload and vector retrieval are not supported.
- The service uses a single-process SQLite design, with no task queue, distributed locks,
  or multi-tenant isolation.
- Model cost is an estimate from token counts and configured unit prices, not a provider
  bill.
- While the same side effect is still `in_progress`, a subsequent conflicting request
  fails explicitly rather than waiting.

## Project progress

- Week 1: Fixed input and tool boundaries, established the pytest foundation.
- Week 2: Application packaging, model abstraction, real API, structured validation.
- Week 3: Hand-written multi-step Agent Loop, allowlist, step limit, and logging.
- Week 4: SSE, disconnect cancellation, request correlation, and unified errors.
- Week 5: SQLite conversations, messages, tasks, and restart persistence.
- Week 6: Tool expansion, human approval, the 25-item evaluation set, and baseline.
- Week 7: Markdown RAG, Chinese-friendly BM25, citations, and retrieval evaluation.
- Week 8: MCP Server/Client, tool discovery, and Bridge.
- Week 9: Chose LangGraph as the optional orchestrator and verified manual consistency.
- Week 10: Bounded retries, timeouts, idempotency, cancellation, traces, and cost.
- Week 11: Docker/Compose, SQLite volume, validation, and smoke checks.
- Week 12: Final documentation and demo, regression report, static plan workbench, and
  GitHub Pages.

For daily tasks, original acceptance criteria, run commands, and limitations, see the
[weekly records](docs/weekly/README.md).
