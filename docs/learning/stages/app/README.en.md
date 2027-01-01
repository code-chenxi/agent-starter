# Stage 2 Project Practice: Learning Plan

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map).

Stage 1 has already covered the FastAPI concepts (routing, parameters, dependencies, security, databases, testing, background tasks, deployment), so **Stage 2 no longer teaches concepts, it only does tasks**: all six articles are task sheets, hands-on work on your own project in `app/` at the repository root — sort out the structure, add tables, add JWT, fill in tests, add caching and background tasks, Docker deployment. Each article has a fixed structure: goals → hands-on tasks (step-by-step, executable) → links back to the original text → code examples (task reference) → acceptance criteria → common pitfalls. When stuck, follow the link back to the Stage 1 original text; don't learn it all over again here.

The companion code is in `app-lab/` at the repository root, one directory per section with entry point `main.py`, matching the task sheets by number; the examples are all runnable with the pure standard library (`python app-lab/<section>/main.py`), using sqlite3, hmac/hashlib, dict+TTL, etc. to equivalently demonstrate the core shapes of SQLAlchemy, PyJWT, and Redis — run through them once before getting hands-on, as a reference. The real deliverable is the change to the `app/` project itself and the new test cases in `tests/`, not a reading reflection.

## Order and How to Study

Advance by number, don't skip:Sorting out the structure is the foundation, adding tables and JWT determines data and boundaries, filling in tests ensures changes are trustworthy, caching and background tasks handle performance and slow work, and Docker deployment is responsible for going live. The study method for each article is a fixed four steps:

1. Run the companion example, confirm all assertions pass, and treat it as the reference shape for the task;
2. Follow the hands-on task steps on `app/`; when stuck, follow the "links back to the original text" to review the corresponding chapter;
3. Add the tests required by that article, and run the full `pytest -q` to confirm you haven't broken anything else;
4. Self-test item by item against the acceptance criteria; only when you can demonstrate it and point to evidence does it count as passed, then tick it off in the workbench.

| Section | What you do on your own project | Companion reference | Main landing spots |
|---|---|---|---|
| [01 Project Structure and Configuration Management](01-project-structure.en.md) | Sort out layering and dependency direction, consolidate configuration, add a new configuration field | `app-lab/01-project-structure/main.py` | `app/main.py`, `app/core/config.py` |
| [02 Database and ORM](02-database-orm.en.md) | Add a table with a foreign key: migration, repository, API, tests | `app-lab/02-database-orm/main.py` | `app/persistence/repository.py` |
| [03 Authentication and Authorization (JWT)](03-auth-jwt.en.md) | Evolve from a single token to multi-user JWT: user table, login, signature verification, roles | `app-lab/03-auth-jwt/main.py` | `app/core/auth.py` |
| [04 API Testing](04-testing.en.md) | Inventory coverage gaps, fix problems red-then-green, parameterize bad inputs | `app-lab/04-testing/main.py` | `tests/` |
| [05 Caching and Background Tasks](05-cache-tasks.en.md) | Add cache-aside to read APIs, move slow work out of the request path | `app-lab/05-cache-tasks/main.py` | `app/rag/service.py`, `app/api/streaming.py` |
| [06 Logging, Error Handling, and Deployment](06-logging-deploy.en.md) | Docker cold build, Compose startup, smoke test, no data loss on restart, CI gate and rollback | `app-lab/06-logging-deploy/main.py` | `Dockerfile`, `compose.yaml`, `app/observability/` |
| [07 Database Migrations with Alembic](07-alembic-migrations.en.md) | Versioned migration chain, upgrade/downgrade, data migration and rollback rehearsal | `app-lab/07-alembic-migrations/main.py` | `app/persistence/`, migrations |
| [08 Pagination, Filtering, and Sorting](08-pagination-filtering.en.md) | Cursor pagination without skipped rows, filter allowlists, stable sorting | `app-lab/08-pagination-filtering/main.py` | `app/api/`, `app/persistence/repository.py` |
| [09 File Upload and Object Storage](09-file-upload-storage.en.md) | Chunk validation, hash deduplication, presigned direct upload, type/size limits | `app-lab/09-file-upload-storage/main.py` | `app/api/`, storage layer |
| [10 WebSocket Real-Time Push](10-websocket.en.md) | Connection management, broadcast, heartbeat, disconnect cleanup, auth | `app-lab/10-websocket/main.py` | `app/api/` |
| [11 Rate Limiting and Idempotency](11-rate-limit-idempotency.en.md) | Token-bucket rate limiting, idempotency keys against duplicate submits | `app-lab/11-rate-limit-idempotency/main.py` | `app/core/`, middleware |
| [12 API Versioning and Error Code Conventions](12-api-versioning-errors.en.md) | Versioning strategy, error envelope, error code dictionary | `app-lab/12-api-versioning-errors/main.py` | `app/api/`, `app/core/` |

After finishing this stage, `app/` will be a real application with a clear structure, complete data and permissions, guarded by tests, and deployable to production; then move on to [Stage 3 Agent Development](../agent/README.en.md), where models and tools are just one more layer of business logic in this application.

## Relationship to Project Progression

This stage's task sheets correspond to the actual application-side work in project progression: Section 04 corresponds to fixing the starter and establishing the pytest foundation, and Section 06 corresponds to Docker deployment. The other topics (models, loops, streaming, persistence, tool approval, RAG, MCP, LangGraph, reliability evaluation) belong to Stage 3. When doing the tasks, follow the order in this document.

## Prerequisites

- Stage 0 Python and Stage 1 FastAPI fully completed — every article in this stage links back to the Stage 1 original text; if you haven't learned it, go back and learn it first;
- Able to run `app/` and `pytest` locally; Section 06 requires a machine with Docker; if you don't have one, honestly mark the unverified items as the task sheet says.
