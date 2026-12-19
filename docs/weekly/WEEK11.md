# Week 11: Docker deployment

Period: 2026-12-19. Budget: 3–4 hours.
Goal: provide a repeatable container deployment with persistent SQLite data,
health checks, safe local exposure, and reusable verification commands.

**Status: Complete for code, configuration, and offline verification.** The
current execution environment has no Docker CLI or daemon, so an actual image
build and container restart could not be performed here.

## Tasks

- [x] W11-T01（[Issue #157](https://github.com/code-chenxi/agent-starter/issues/157) /
  [PR #162](https://github.com/code-chenxi/agent-starter/pull/162)）Add a slim
  non-root production Dockerfile and a sensitive-file build ignore policy.
- [x] W11-T02（[Issue #158](https://github.com/code-chenxi/agent-starter/issues/158) /
  [PR #163](https://github.com/code-chenxi/agent-starter/pull/163)）Add a
  localhost-bound Compose service with a named SQLite volume and hardened
  runtime settings.
- [x] W11-T03（[Issue #159](https://github.com/code-chenxi/agent-starter/issues/159) /
  [PR #164](https://github.com/code-chenxi/agent-starter/pull/164)）Add formal
  deployment file validation and an HTTP smoke probe.
- [x] W11-T04（[Issue #160](https://github.com/code-chenxi/agent-starter/issues/160) /
  [PR #165](https://github.com/code-chenxi/agent-starter/pull/165)）Add
  deterministic tests for deployment security invariants and smoke behavior.
- [x] W11-T05（[Issue #161](https://github.com/code-chenxi/agent-starter/issues/161) /
  [PR #166](https://github.com/code-chenxi/agent-starter/pull/166)）
  Document deployment, persistence, verification, security boundaries, and the
  Docker-daemon limitation.

## Acceptance

- [x] The Docker image definition is reproducible from project metadata and
  runs as a non-root user.
- [x] Credentials are never embedded in the image or Compose file.
- [x] SQLite is stored on a named volume at `/data`.
- [x] The container and Compose configuration define health checks.
- [x] The published port binds to `127.0.0.1`, avoiding accidental public
  exposure of the unauthenticated Agent API.
- [ ] An actual image build and container restart are verified on a host with
  Docker installed.

## Deployment Design

### Image

`Dockerfile` uses `python:3.12-slim-bookworm`, installs the local project with
runtime dependencies from `pyproject.toml`, copies only the application and
default knowledge corpus, and switches to the system `app` user. Bytecode and
pip caches are disabled, `/data` is owned by the runtime user, and a
standard-library `HEALTHCHECK` calls `/health` without installing `curl`.

`.dockerignore` excludes Git metadata, local virtual environments, caches,
database files, tests, docs, examples, `.env` variants, and snapshot sync
files. Build contexts therefore do not include local credentials or state.

### Compose

`compose.yaml` mounts `agent-data:/data`, sets
`AGENT_DATABASE_PATH=/data/agent.db`, and runs the root filesystem read-only
with a writable `/tmp` tmpfs. It drops all Linux capabilities, enables
`no-new-privileges`, and binds port `8000` only to `127.0.0.1`.

Model settings and reliability knobs use `${...}` references resolved from the
operator's process environment. No credential literal is stored in the file.

### Verification Tool

`app.deployment` provides:

```bash
.venv/bin/python -m app.deployment --files-only --root .
```

The command verifies the base image, non-root final user, health check, absence
of credential literals, localhost binding, named volume, read-only root,
privilege hardening, runtime environment references, and sensitive build
context exclusions.

After a deployment is running:

```bash
.venv/bin/python -m app.deployment \
  --base-url http://127.0.0.1:8000
```

The smoke probe first checks `/health`, then calls `/agent` with `calc 6*7` and
requires `42`. It reports HTTP status/failure class only and never echoes raw
response bodies or credentials.

## Run

On a host with Docker Engine and the Compose plugin:

```bash
docker compose build
docker compose up -d
docker compose ps
curl -s http://127.0.0.1:8000/health
```

Use a real provider by exporting configuration in the operator shell before
recreating the service:

```bash
export AGENT_MODEL_MODE=real
export AGENT_MODEL_API_KEY="<your-key>"
docker compose up -d --force-recreate
```

Do not put keys in `Dockerfile`, `compose.yaml`, or committed environment
files.

Verify persistence:

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 6*7"}'

docker compose restart agent
curl -s http://127.0.0.1:8000/tasks/<task_id>
```

The task remains available because SQLite lives in the named `agent-data`
volume. Remove the service without deleting data with `docker compose down`;
add `--volumes` only when intentionally deleting the database.

## Offline Verification

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m app.deployment --files-only --root .
```

Verification on 2026-12-19:

- `234 passed`, fully offline.
- Files-only validation: all 11 checks passed.
- Python unit tests cover successful and failing mock-transport smoke probes,
  CLI exit codes, unsafe repository fixtures, and response-body redaction.

## Current Limits

- The environment running this milestone does not provide `docker` or a Docker
  daemon. Therefore no image was built, no container was started, and a real
  restart/volume test remains pending on a Docker-capable host.
- The image uses ordinary package ranges from `pyproject.toml` rather than a
  fully locked wheel set. A production release should add a lock file and
  verify image digests in CI.
- Compose intentionally binds to localhost and does not add authentication.
  Public deployment requires an authenticated reverse proxy, TLS, rate
  limiting, and separate secret-management design.
