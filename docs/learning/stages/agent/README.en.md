# Stage 3 Agent Development · Learning Plan

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Prerequisite: [Stage 2 Application Development](../app/README.en.md).

This stage is organized around **task sheets**: each article first gives the necessary concepts (only what wasn't covered in Stage 1, concise and paired with code), then implements step by step on `app/`, and finally judges item by item against the acceptance criteria. The repository's `app/` is the reference implementation — first write/change it yourself following the task sheet, then compare; don't just read. The companion `agent-lab/<section>/main.py` uses the pure standard library and runs offline (fake model / fake transport layer); run it first to see the shape clearly, then land it in `app/`.

Each article has a fixed structure: goals → necessary concepts → hands-on tasks → acceptance criteria → common pitfalls.

| Section | Hands-on task (implement on app/) | Companion code |
|---|---|---|
| [01 Calling Large Model APIs and Structured Output](01-model-api.en.md) | `app/models/` contract, mock, real client, configuration switching, error classification | `agent-lab/01-model-api/main.py` |
| [02 Tool Calling and the Agent Loop](02-tool-loop.en.md) | `app/agent/` bounded loop, allowlist, failure containment; `app/tools/` five tools; `app/approvals/` approval | `agent-lab/02-tool-loop/main.py` |
| [03 Streaming Responses with SSE](03-streaming-sse.en.md) | Typed events, SSE encoding/decoding, disconnect cancellation, request_id threading | `agent-lab/03-streaming-sse/main.py` |
| [04 Conversation Persistence and Task Management](04-persistence.en.md) | Three tables + repository, task state machine, surviving restarts, fault mapping | `agent-lab/04-persistence/main.py` |
| [05 RAG](05-rag.en.md) | Safe loading, chunking, bigram+BM25, citation validation and refusal to answer | `agent-lab/05-rag/main.py` |
| [06 MCP](06-mcp.en.md) | stdio server/client, schema conversion, bridging the registry; LangGraph orchestration subsection | `agent-lab/06-mcp/main.py` |
| [07 Reliability and Evaluation](07-reliability-eval.en.md) | Retries/timeouts/idempotency/cancellation/tracing; evaluation set and regression testing | `agent-lab/07-reliability-eval/main.py` |
| [08 Context Management and Compression](08-context-management.en.md) | Budgeted window, summary compression, retention policy | `agent-lab/08-context-management/main.py` |
| [09 Memory Layers](09-memory-layers.en.md) | Short-term session / long-term facts / vector retrieval, read-write and forgetting | `agent-lab/09-memory-layers/main.py` |
| [10 Multi-Tool Orchestration and Parallel Calls](10-multi-tool-parallel.en.md) | Concurrent independent calls with ordered backfill, serial dependencies, failure isolation | `agent-lab/10-multi-tool-parallel/main.py` |
| [11 Human Approval and Interrupt Resume](11-approval-resume.en.md) | Serialized pause, approve/reject resume, idempotent execution | `agent-lab/11-approval-resume/main.py` |
| [12 Cost and Token Budgets](12-cost-budget.en.md) | Per-price accumulation, budget-exceeded downgrade/circuit-break | `agent-lab/12-cost-budget/main.py` |
| [13 Prompt Injection and Security](13-prompt-injection.en.md) | Untrusted-content isolation, parameter allowlists, privilege refusal | `agent-lab/13-prompt-injection/main.py` |
| [14 Observability and Tracing](14-tracing-observability.en.md) | Span tree, trace_id threading, latency and token rollups | `agent-lab/14-tracing-observability/main.py` |

Order: connect the model (01) → tools form a loop (02) → streaming output (03) → persist to the database (04) → give it knowledge (05) → external tool protocol (06) → reliability and evaluation wrap-up (07).

Through-line principle: model output is always untrusted input — validate before use, check eligibility before tool execution, dangerous actions wait for external approval, refuse to answer without evidence, and failures must be visible rather than packaged as success.

This stage is organized by topic into 14 articles: tools in 02, approval deepened into 11, evaluation in 07 with regression testing, LangGraph orchestration merged into 06; 08–14 add context, memory, parallel orchestration, approval resume, cost, security, and observability.
