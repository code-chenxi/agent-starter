# Week 12: Project wrap-up and release

Period: 2026-12-19. Budget: 3–4 hours.
Goal: consolidate documentation, final verification, and a static workbench for
the complete 12-week plan.

**Status: Complete with documented environment-dependent checks.** All code,
tests, documentation, and Pages deployment work passed on 2026-12-19 with
**347 offline tests**.

## Tasks

- [x] W12-T01（[Issue #167](https://github.com/code-chenxi/agent-starter/issues/167) /
  [PR #172](https://github.com/code-chenxi/agent-starter/pull/172)）Finalize the
  README, architecture document, and five-minute demo guide.
- [x] W12-T02（[Issue #168](https://github.com/code-chenxi/agent-starter/issues/168) /
  [PR #173](https://github.com/code-chenxi/agent-starter/pull/173)）Rerun final
  evaluation and save the regression report.
- [x] W12-T03（[Issue #169](https://github.com/code-chenxi/agent-starter/issues/169) /
  [PR #174](https://github.com/code-chenxi/agent-starter/pull/174)）Add validated
  structured workbench data and a deterministic HTML generator.
- [x] W12-T04（[Issue #170](https://github.com/code-chenxi/agent-starter/issues/170) /
  [PR #175](https://github.com/code-chenxi/agent-starter/pull/175)）Build the
  static workbench, add GitHub Actions Pages deployment, and verify HTTP 200.
- [x] W12-T05（[Issue #171](https://github.com/code-chenxi/agent-starter/issues/171) /
  [PR #176](https://github.com/code-chenxi/agent-starter/pull/176)）
  Complete final acceptance, release documentation, and handoff.

## Final Acceptance

- [x] A new reader can install and start the project from `README.md`.
- [x] The full offline pytest suite passes (`347 passed`).
- [x] Multi-step tool calls and call/result correlation work.
- [x] SSE stream responses and disconnect cancellation work.
- [x] Conversations, messages, tasks, approvals, traces, and costs persist.
- [x] The fixed 25-task evaluation and comparison reports are available.
- [x] Markdown RAG returns citations or abstains without evidence.
- [x] The Agent discovers and invokes a tool through MCP.
- [x] Manual and LangGraph orchestration pass the six-scenario parity suite.
- [x] Timeouts, retries, idempotency, logs, cancellation, and task traces exist.
- [x] The 12-week workbench is generated from structured data and deployed to
  GitHub Pages.
- [ ] A live provider request and an actual Docker image build/restart were not
  run in this environment; both paths are covered offline and documented.

## Final Entry Points

- Project guide: `README.md`
- Architecture and trust boundaries: `docs/architecture.md`
- Five-minute demo: `docs/demo.md`
- Verification reports: `docs/reports/week12-final-verification.md` and
  `docs/reports/week12-final-verification.json`
- Structured workbench source: `docs/workbench/progress.json`
- Workbench URL: <https://code-chenxi.github.io/agent-starter/>
- Pages workflow: `.github/workflows/pages.yml`

## Workbench

`app.workbench` validates `docs/workbench/progress.json` with Pydantic and
renders a deterministic, escaped, backend-free HTML page. The data contains all
12 weekly milestones, 62 tasks, statuses, test counts, and Issue/PR numbers.

The committed page is responsive, supports a dark color scheme, keeps full
content visible without JavaScript, and adds local search/status filters when
JavaScript is available. There are no CDN assets, analytics, secrets, or
network calls.

The GitHub Actions workflow runs the full test suite, regenerates and checks
the page, uploads only `docs/workbench`, and deploys with repository-scoped
Pages permissions. GitHub Pages was enabled through the REST API.

```bash
.venv/bin/python -m app.workbench \
  --data docs/workbench/progress.json \
  --output docs/workbench/index.html

.venv/bin/python -m http.server 8080 --directory docs/workbench
```

Open `http://127.0.0.1:8080/`.

## Final Verification

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m app.evaluation \
  --json-output /tmp/evaluation.json \
  --markdown-output /tmp/evaluation.md
.venv/bin/python -m app.rag.evaluation \
  --json-output /tmp/rag.json \
  --markdown-output /tmp/rag.md
.venv/bin/python -m app.frameworks.benchmark --iterations 15 \
  --json-output /tmp/framework.json \
  --markdown-output /tmp/framework.md
.venv/bin/python -m app.deployment --files-only --root .
```

Verification on 2026-12-19:

- `347 passed`, fully offline.
- Fixed evaluation: `25/25`; no correctness, tool, argument, exception, token,
  or cost regression from Week 6 or Week 10.
- RAG evaluation: `10/10`; top-k `8/8`; evidence `8/8`; abstention `10/10`.
- Manual/LangGraph parity: `6/6`.
- Deployment configuration: `11/11`.
- Pages workflow run `50443142458` completed successfully.
- `https://code-chenxi.github.io/agent-starter/`, `styles.css`, and `app.js`
  returned HTTP 200.

## Remaining Environment-Dependent Checks

- The current environment has no Docker CLI or daemon, so the image was not
  built and no container/volume restart was executed.
- No live model-provider request was made. The OpenAI-compatible client,
  retries, timeouts, and error mapping are covered with MockTransport and
  injected clients; runtime credentials remain operator-supplied.
- Compose is intentionally localhost-only. Public deployment still needs
  authentication, TLS, rate limiting, and external secret management.
