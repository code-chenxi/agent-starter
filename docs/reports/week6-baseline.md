# Agent Evaluation Report

- Dataset version: 1
- Pricing per million tokens: $0.50 prompt / $1.50 completion

## Summary

| Metric | Value |
| --- | ---: |
| Task success | 25/25 (100.0%) |
| Tool selection accuracy | 19/19 (100.0%) |
| Argument accuracy | 19/19 (100.0%) |
| Exception handling pass | 10/10 (100.0%) |
| Average latency | 2.213 ms |
| Total tokens | 1,540 |
| Total cost | $0.00111100 |
| Average cost | $0.00004444 |

## Tasks

| Task | Category | Result | Status | Tools | Latency | Cost |
| --- | --- | --- | --- | --- | ---: | ---: |
| `simple-greeting` | simple | PASS | completed | none | 4.267 ms | $0.00002150 |
| `simple-capabilities` | simple | PASS | completed | none | 1.289 ms | $0.00002250 |
| `simple-unknown-request` | simple | PASS | completed | none | 0.978 ms | $0.00002300 |
| `calc-basic` | tool_selection | PASS | completed | calculator | 1.375 ms | $0.00003400 |
| `calc-precedence` | tool_selection | PASS | completed | calculator | 1.077 ms | $0.00003450 |
| `todo-create` | tool_selection | PASS | completed | make_todo | 1.219 ms | $0.00005500 |
| `wordcount-english` | tool_selection | PASS | completed | word_count | 2.124 ms | $0.00004700 |
| `wordcount-chinese` | tool_selection | PASS | completed | word_count | 1.223 ms | $0.00004500 |
| `convert-km-m` | tool_selection | PASS | completed | convert_units | 1.280 ms | $0.00003900 |
| `convert-g-kg` | tool_selection | PASS | completed | convert_units | 1.028 ms | $0.00003950 |
| `convert-c-f` | tool_selection | PASS | completed | convert_units | 1.177 ms | $0.00003900 |
| `multi-calc-todo` | multi_step | PASS | completed | calculator, make_todo | 1.173 ms | $0.00007350 |
| `multi-second-value` | multi_step | PASS | completed | calculator, make_todo | 1.287 ms | $0.00007350 |
| `multi-chinese` | multi_step | PASS | completed | calculator, make_todo | 1.260 ms | $0.00007000 |
| `approval-delete` | approval | PASS | approval_required | delete_record | 1.013 ms | $0.00001500 |
| `failure-div-zero` | anomalous | PASS | error | calculator | 2.493 ms | $0.00007450 |
| `failure-calc-bool` | anomalous | PASS | error | calculator | 1.843 ms | $0.00007500 |
| `failure-calc-infinity` | anomalous | PASS | error | calculator | 1.758 ms | $0.00007500 |
| `failure-calc-overflow` | anomalous | PASS | error | calculator | 1.855 ms | $0.00007500 |
| `failure-convert-family` | anomalous | PASS | error | convert_units | 1.105 ms | $0.00007900 |
| `failure-convert-number` | anomalous | PASS | error | convert_units | 1.468 ms | $0.00008050 |
| `failure-unknown-tool` | failure | PASS | error | missing_tool | 0.985 ms | $0.00002000 |
| `failure-model-timeout` | failure | PASS | error | none | 20.128 ms | $0.00000000 |
| `failure-provider-transient` | failure | PASS | error | none | 1.038 ms | $0.00000000 |
| `failure-invalid-model-output` | failure | PASS | error | none | 0.871 ms | $0.00000000 |

All fixed tasks met their expected outcomes.
