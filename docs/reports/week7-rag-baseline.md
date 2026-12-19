# RAG Retrieval Evaluation

- Dataset version: 1
- Top-k: 3
- Status: **PASSED**

## Metrics

| Metric | Value |
| --- | ---: |
| Passed questions | 10/10 |
| Top-k retrieval rate | 8/8 (100.0%) |
| Expected-evidence hit rate | 8/8 (100.0%) |
| Abstention accuracy | 10/10 (100.0%) |
| Average latency | 0.054 ms |

## Questions

| Question | Expected evidence | Pass | Top result |
| --- | --- | --- | --- |
| `loop-step-limit` | agent_loop.md :: Multi-step loop | PASS | agent_loop.md :: Multi-step loop |
| `loop-call-correlation` | agent_loop.md :: Call correlation | PASS | agent_loop.md :: Call correlation |
| `sqlite-persistence` | agent_loop.md :: Persistence | PASS | agent_loop.md :: Persistence |
| `approval-security` | agent_loop.md :: Approval security | PASS | agent_loop.md :: Approval security |
| `evaluation-cost` | operations.md :: Evaluation runner | PASS | operations.md :: Evaluation runner |
| `database-wal` | operations.md :: Database files | PASS | operations.md :: Database files |
| `offline-key-fallback` | zh_guide.md :: 离线模式 | PASS | zh_guide.md :: 离线模式 |
| `chinese-bm25` | zh_guide.md :: 知识库检索 | PASS | zh_guide.md :: 知识库检索 |
| `unanswerable-space` | abstain | PASS | none |
| `unanswerable-chinese` | abstain | PASS | none |
