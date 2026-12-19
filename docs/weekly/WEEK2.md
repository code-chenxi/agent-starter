# Week 2: Real model API and structured output

Period: 2026-12-19. Budget: 3–4 hours.
Goal: switch between mock and provider-backed models without changing the API, and validate every model payload before use.

**Status: Complete.** All five tasks and six acceptance checks passed on 2026-12-19.

## Tasks

- [x] W02-T01（[Issue #67](https://github.com/code-chenxi/agent-starter/issues/67) /
  [PR #72](https://github.com/code-chenxi/agent-starter/pull/72)）Move the
  FastAPI app into the `app/` package and add immutable environment settings.
- [x] W02-T02（[Issue #68](https://github.com/code-chenxi/agent-starter/issues/68) /
  [PR #73](https://github.com/code-chenxi/agent-starter/pull/73)）Add the async
  `ModelClient`, deterministic mock, and OpenAI-compatible HTTP provider.
- [x] W02-T03（[Issue #69](https://github.com/code-chenxi/agent-starter/issues/69) /
  [PR #74](https://github.com/code-chenxi/agent-starter/pull/74)）Validate model
  responses and messages, and expose typed tool schemas.
- [x] W02-T04（[Issue #70](https://github.com/code-chenxi/agent-starter/issues/70) /
  [PR #75](https://github.com/code-chenxi/agent-starter/pull/75)）Integrate model
  clients and the tool registry into `/health` and `/agent`.
- [x] W02-T05（[Issue #71](https://github.com/code-chenxi/agent-starter/issues/71) /
  [PR #76](https://github.com/code-chenxi/agent-starter/pull/76)）Add offline API
  tests, implementation notes, and updated run instructions.

## Acceptance

- [x] Mock and real model modes can be selected through `AGENT_MODEL_MODE`.
- [x] Credentials are read from environment variables only and never returned by
  `/health` or logged.
- [x] Model content, tool calls, arguments, and token usage pass Pydantic validation.
- [x] Timeouts, transient provider failures, invalid payloads, and tool errors map
  to explicit HTTP status codes and stable error codes.
- [x] All tests run without a real provider by injecting fake clients or transports.
- [x] README and this weekly record describe configuration, execution, and validation.

## Implementation Notes

- `app/core/config.py` owns environment parsing. `auto` uses the real provider only
  when `AGENT_MODEL_API_KEY` is present; `real` without a key falls back to mock;
  `mock` always stays offline.
- `app/models/` separates the provider-independent contract, mock implementation,
  OpenAI-compatible HTTP implementation, and factory. The HTTP client never exposes
  upstream response bodies or credentials in errors.
- `app/tools/registry.py` converts Pydantic argument models into model-facing JSON
  schemas and validates arguments again at execution time.
- `app/main.py` accepts an injected model client and registry for deterministic
  tests while production construction uses the settings factory.

## Run and Verify

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

Offline mock mode is the default. To use the configured OpenAI-compatible provider:

```bash
AGENT_MODEL_MODE=real \
AGENT_MODEL_API_KEY="<your-key>" \
AGENT_MODEL_BASE_URL="https://open.cdn01.cn/v1" \
AGENT_MODEL_NAME="deepseek-v4.1-flash-1214" \
.venv/bin/python -m uvicorn app:app --reload
```

```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 12*8+5"}'
```

Verification on 2026-12-19: `.venv/bin/python -m pytest -q` → **53 passed**,
offline and without network access.
