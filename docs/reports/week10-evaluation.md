# Week 10 Evaluation Report

The fixed 25-task evaluation was rerun after model/tool retries, tool
idempotency, task tracing, and cancellation hardening.

## Week 6 Comparison

| Metric | Week 6 | Week 10 | Change |
| --- | ---: | ---: | --- |
| Passed tasks | 25/25 | 25/25 | No change |
| Tool selection | 19/19 | 19/19 | No change |
| Argument accuracy | 19/19 | 19/19 | No change |
| Exception handling | 10/10 | 10/10 | No change |
| Total tokens | 1,540 | 1,540 | No change |
| Total cost | $0.001111 | $0.001111 | No change |
| Average latency | 2.213 ms | 2.121 ms | Host timing noise |

There are no behavioral regressions. All success, approval, anomalous, and
failure scenarios retain their expected status, public error code, tools, and
arguments.

## Task Outcomes

| Category | Tasks | Result |
| --- | ---: | --- |
| `simple` | 3 | 3/3 passed |
| `tool_selection` | 8 | 8/8 passed |
| `multi_step` | 3 | 3/3 passed |
| `approval` | 1 | 1/1 passed |
| `anomalous` | 6 | 6/6 passed |
| `failure` | 4 | 4/4 passed |

The machine-readable summary is
`docs/reports/week10-evaluation.json`.

## Reproduce

```bash
.venv/bin/python -m app.evaluation \
  --json-output /tmp/week10-evaluation.json \
  --markdown-output /tmp/week10-evaluation.md
```

The command uses the same illustrative `$0.50 / $1.50` per-million-token
prices as the Week 6 baseline. The saved JSON keeps one compact result per task
and the full aggregate metrics; the CLI remains the source for the full
per-assertion report.
