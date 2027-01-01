# 06 Logging, Error Handling, and Deployment (Docker)

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/06-logging-deploy/main.py` (`python app-lab/06-logging-deploy/main.py`). Hands-on targets: `Dockerfile` and `compose.yaml` at the root, `app/observability/`, `app/core/errors.py`, `app/core/error_handlers.py`.

> This article is a task sheet, not a concept lesson: middleware, error handling, and Docker deployment were already covered in Stage 1 (see links back below). This article's task is to actually deploy your own project with Docker and verify it: cold build, startup, a real request, and no data loss on restart.

## Goals

- Cold-build `app/` into an image with Docker and start it with Compose, running as non-root with data persisted;
- Published ports bind only locally, and secrets are injected only from the environment, never entering the image or Compose literals;
- After deployment, you can automatically confirm the service is alive and the business works: health check + one real-request smoke test;
- Logs are structured JSON with request_id and redaction, and errors use a unified envelope.

## Hands-on Tasks

Do these on your own project in `app/`, in order:

1. **Run the reference example**: `python app-lab/06-logging-deploy/main.py`, confirm the four groups of assertions — log redaction, error envelope, liveness/readiness, and Dockerfile self-check — all pass.
2. **Check the deployment files line by line**: Read the root `Dockerfile` and `compose.yaml` (refer to the code examples) and say what problem each line prevents; check `.dockerignore` for missing entries among `.env`, database files, and `.venv`; confirm the image installs only what is needed to run, runs as a non-root user, and has a health check defined.
3. **Cold build**: Build the image in a clean environment (or with `docker build --no-cache`) and confirm it succeeds without relying on the local cache; no secrets or real databases can be found in the build context.
4. **Compose startup**: After `docker compose up -d`, check the logs to confirm normal startup; confirm the SQLite data is on a named volume (for example `/data`), published ports bind only to `127.0.0.1`, and environment variables are injected from the local environment rather than hard-coded in Compose.
5. **Smoke verification**: First probe `/health`, then send one real business request and check the result (don't only check liveness); deliberately send a bad request and confirm the error is the unified envelope (code/message/request_id), with no stack trace or secrets in the response.
6. **No data loss on restart**: Write one piece of data, then `docker compose restart`, then `docker compose down && docker compose up -d` to rebuild the container, and confirm the data is still there; change an environment variable and rebuild the container (not just restart) to confirm the new value takes effect.
7. **Check the logs**: From the container logs, thread together one complete request by request_id, and confirm it is structured JSON with sensitive fields redacted; run the project's deployment validation (`python -m app.deployment`) and see the static check report pass item by item.
8. **Write down the boundary**: Write into the deployment notes what is still missing for public exposure (authentication/authorization, TLS, rate limiting, the limitations of in-process state under multiple workers, connecting to the inventory table from article 05); on a machine without Docker, honestly mark the unverified items — don't pretend they were verified.

## Links Back to the Original Text (Mainly Stage 1)

When stuck, review the original text; it is not repeated here:

- [Docker Deployment](../stage3/08-docker.en.md) — the Docker wiring from the official deployment chapter;
- [Server and Workers](../stage3/07-server-workers.en.md) — the relationship between worker count and in-process state;
- [Middleware](../stage1/39-middleware.en.md), [Error Handling](../stage1/24-handling-errors.en.md) — which layer request_id, logging, and the error envelope hang on.

## Code Examples (Task Reference)

The following code blocks are kept from the original companion examples / project code; refer to them while making your changes.

Excerpt from the companion example `app-lab/06-logging-deploy/main.py`:

```python
SENSITIVE = {"api_key", "token", "password", "authorization"}


def log_event(logger: logging.Logger, event: str, **fields) -> None:
    """一条日志一个 JSON 对象；敏感键打码，方便按 request_id 过滤。"""
    safe = {k: ("***" if k in SENSITIVE else v) for k, v in fields.items()}
    logger.info(json.dumps({"event": event, **safe}, ensure_ascii=False))


def error_envelope(code: str, message: str, request_id: str) -> dict:
    """HTTP 与流式共用同一错误形状，调用方只写一套分支。"""
    return {"error": {"code": code, "message": message,
                      "request_id": request_id}}
```

Excerpt from the project code `app/core/errors.py`:

```python
@dataclass(frozen=True, slots=True)
class ErrorSpec:
    status_code: int
    code: str
    message: str

    def to_detail(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}

    def to_envelope(self, request_id: str) -> dict[str, dict[str, str]]:
        return {
            "error": {
                **self.to_detail(),
                "request_id": request_id,
            }
        }

    def to_http_exception(self) -> HTTPException:
        return HTTPException(
            status_code=self.status_code,
            detail=self.to_detail(),
        )
```

Excerpt from the project file `Dockerfile`:

```dockerfile
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --system app \
    && useradd --system --gid app --home-dir /home/app --create-home app

COPY pyproject.toml ./
COPY app ./app
COPY docs/knowledge ./docs/knowledge

RUN python -m pip install --no-cache-dir . \
    && install -d -o app -g app -m 0750 /data

USER app

ENV AGENT_DATABASE_PATH=/data/agent.db \
    AGENT_KNOWLEDGE_DIR=/app/docs/knowledge

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).read()"]

CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
```

Excerpt from the project file `compose.yaml`:

```yaml
    volumes:
      - agent-data:/data
    read_only: true
    tmpfs:
      - /tmp:size=64m,mode=1777
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    restart: unless-stopped
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).read()"
      interval: 15s
      timeout: 3s
      start_period: 10s
      retries: 3

volumes:
  agent-data:
```

## Acceptance Criteria

- [ ] The cold build succeeds, the image runs as non-root, and credentials do not enter the image or Compose literals;
- [ ] After Compose startup, both `/health` and one real business request smoke test pass, with results checked correct;
- [ ] SQLite is on a named volume, and data survives container restart and rebuild;
- [ ] Published ports bind only to `127.0.0.1`, and the public-exposure gaps (authentication/authorization / TLS / rate limiting) are explicitly written as limitations;
- [ ] Logs are structured JSON with request_id and sensitive fields redacted; errors use the unified envelope with no stack trace leaking;
- [ ] The deployment validation report passes item by item; items not verified on a machine with Docker are honestly marked;
- [ ] All assertions in the reference example pass.

## Advanced Tasks

- Monitoring logs: structured logs carry a request id, so all logs for one request can be threaded together by id.
- Health checks and metrics: beyond `/health`, expose simple metrics (request count, error count, latency) that can be viewed after deployment.
- Rate limiting: add rate limits to public APIs, returning 429 when exceeded, with tests.
- Release rollback: record the version of each deployment, so you can return to the previous version in one step when something goes wrong.

Acceptance: one request's logs are traceable; load testing triggers 429; you can explain the rollback steps and have rehearsed them once.

## Common Pitfalls

- Secrets entering the image / Compose literals; `.dockerignore` missing `.env`, databases, `.venv`.
- Running as root; data written to the container's writable layer, so deleting the container loses data.
- Binding ports to `0.0.0.0`, exposing unauthenticated APIs to the public internet.
- Declaring success after only checking `/health`; a health check pointing at a readiness probe causing a restart loop.
- Changing an environment variable and only running `restart` without rebuilding the container; the volume owner being wrong so non-root cannot write.
- Logging secrets and full parameters; errors returning the stack trace verbatim to the caller.
- Unbounded metric labels (paths / user ids as labels); treating cost estimates as bill reconciliation.
- A local build hitting the cache and assuming everything is fine; only a cold build in a clean environment counts.

## Deepening: Docker Deployment and CI

Deployment is not "it runs" but **repeatable, rollback-able, observable**: the same commit builds the same image, a bad release can be reverted, and health/logs tell you whether it is alive.

| Step | Practice | Spring/Java parallel |
|---|---|---|
| Multi-stage build | Build layer installs deps; runtime layer carries artifacts only | Maven build layer + JRE runtime |
| Dependency cache | Copy `pyproject.toml`/`uv.lock` first, source later | Copy `pom.xml` first to warm the local repo |
| Non-root | Create a plain user in the image | Same blast-radius reduction |
| Health check | `/health` checks process and key dependencies only | Actuator `/actuator/health` |
| CI gate | lint → tests → build image → smoke; any red blocks merge | Same shape as Jenkins/GitHub Actions |

### Tasks

1. Time a cold build and a one-line-change build; confirm the dependency layer cache hits.
2. Add a CI smoke step: poll `/health` to 200, then call one real endpoint; failure turns the pipeline red.
3. Rehearse rollback to the previous image tag; verify volume data survives.
4. Inspect the image: no `.env`, test data, or local databases inside.
5. Verify structured single-line logs with request_id traceable end to end.

### Acceptance

- [ ] Cold vs incremental build times recorded, incremental clearly faster;
- [ ] Red CI (tests or smoke) blocks merge;
- [ ] Rollback rehearsed without data loss;
- [ ] No secrets/local data in image; process runs non-root;
- [ ] Health distinguishes "process alive" from "dependencies usable".

<details class="fold-quote"><summary>Supplement: why not deploy latest</summary>

`latest` is a mutable pointer; today's and tomorrow's differ, so rollback has no target. Deploy immutable tags (version or short commit hash); `latest` is only a convenience alias. If you cannot answer "which tag is live", deployment is out of control.

</details>
