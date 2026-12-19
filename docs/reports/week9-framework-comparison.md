# Week 9 Framework Comparison

Deterministic offline comparison of the framework-free Agent Loop and the LangGraph adapter. Durations and diagnostic text are excluded from parity checks.

## Result

- Parity: **6/6 scenarios matched**
- Benchmark iterations per scenario: **15**
- Network required: **no**

## Parity Scenarios

| Scenario | Observation | Result |
| --- | --- | --- |
| `multi_step` | Two correlated tool calls and a final response. | match |
| `disallowed_tool` | A tool outside the allow-list is rejected. | match |
| `unknown_tool` | An unregistered tool is recorded as an error. | match |
| `tool_failure` | A failing tool is contained and the model recovers. | match |
| `approval_pause` | A high-risk tool pauses before execution. | match |
| `step_limit` | Repeated tool calls stop at max_steps. | match |

## Code Surface

| File | Physical lines | Nonblank lines |
| --- | ---: | ---: |
| `app/agent/loop.py` | 241 | 223 |
| `app/agent/runtime.py` | 143 | 129 |
| `app/frameworks/langgraph_adapter.py` | 320 | 296 |

- Manual runner plus shared runtime: **384 physical lines** (352 nonblank).
- LangGraph adapter plus shared runtime: **463 physical lines** (425 nonblank).
- Physical line counts include comments and formatting. Both paths share app/agent/runtime.py.

## Offline Latency

| Scenario | Manual mean | LangGraph mean |
| --- | ---: | ---: |
| `multi_step` | 4.715 ms | 11.295 ms |
| `disallowed_tool` | 1.022 ms | 7.408 ms |
| `unknown_tool` | 0.960 ms | 7.474 ms |
| `tool_failure` | 1.233 ms | 7.637 ms |
| `approval_pause` | 0.972 ms | 5.184 ms |
| `step_limit` | 1.301 ms | 12.576 ms |

Timings include runner construction, are offline, and vary by host.

## Interpretation

The manual loop remains the default and teaching baseline. LangGraph adds explicit state and routing nodes without taking ownership of tool authorization, validation, persistence, approvals, or public error mapping.
