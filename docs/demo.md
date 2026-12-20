# Five-Minute Demo

This demo runs entirely in mock mode and needs no API key. Model calls, tool
execution, persistence, RAG, MCP, and both orchestrators remain visible.
Authentication and rate limiting are off by default; if you set
`AGENT_API_TOKEN`, add `-H "Authorization: Bearer $AGENT_API_TOKEN"` to every
request below except `/health`.

## 1. Start and Check Health (30 seconds)

```bash
.venv/bin/python -m uvicorn app:app --reload
```

In a second terminal:

```bash
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/ready
curl -s http://127.0.0.1:8000/metrics
```

Show `mode: "mock"`, `orchestrator: "manual"`, and the registered tools.
`/health` is liveness only and stays open for container health checks;
`/ready` additionally checks database writability, model mode, and the
knowledge base (`503 NOT_READY` on failure), and `/metrics` returns the
in-process request/run counters (restart-zero, single-process).

## 2. Multi-Step Agent and Trace (45 seconds)

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> demo review"}'
```

Point out `calculator` followed by `make_todo`, correlated steps, model-call
count, token usage, `conversation_id`, and `task_id`.

```bash
curl -s http://127.0.0.1:8000/tasks/<task_id>
curl -s http://127.0.0.1:8000/tasks/<task_id>/trace
```

The trace shows lifecycle and tool events, failure class, duration, and
estimated cost.

## 3. Streaming (30 seconds)

```bash
curl -N -X POST http://127.0.0.1:8000/agent/stream \
  -H "content-type: application/json" \
  -d '{"text":"multi 7*6 -> stream demo"}'
```

Show ordered `status`, `tool_call`, `tool_result`, `token`, and `done` frames.
Stopping `curl` early exercises `CLIENT_DISCONNECTED` cancellation.

## 4. Approval and Idempotency (45 seconds)

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"delete record-demo"}'
```

Copy `approval_id`, inspect it, approve it, then approve the same ID again:

```bash
curl -s http://127.0.0.1:8000/approvals/<approval_id>
curl -s -X POST http://127.0.0.1:8000/approvals/<approval_id>/approve
curl -s -X POST http://127.0.0.1:8000/approvals/<approval_id>/approve
```

The task pauses before execution and the repeated approval returns the same
completed side-effect result without running it twice. The cross-conversation
operator lists find work without knowing ids first:

```bash
curl -s 'http://127.0.0.1:8000/approvals?status=approved'
curl -s 'http://127.0.0.1:8000/tasks?status=completed&limit=5'
```

Summaries never include raw tool arguments/results or full input/output
text; detail endpoints remain the place for those.

## 5. RAG and MCP (45 seconds)

```bash
curl -s http://127.0.0.1:8000/knowledge/status
curl -s -X POST http://127.0.0.1:8000/knowledge/query \
  -H "content-type: application/json" \
  -d '{"question":"How many tasks are in the fixed evaluation suite?","top_k":3}'
```

Show the cited local Markdown answer, then call the calculator through a real
stdio MCP round trip from another terminal:

```bash
.venv/bin/python -m app.mcp '12*8+5'
```

## 6. LangGraph Parity (30 seconds)

Stop the first server and restart with:

```bash
AGENT_ORCHESTRATOR=langgraph \
.venv/bin/python -m uvicorn app:app --reload
```

Run the same `multi 23*4 -> graph review` request. The response contract and
step statuses match the manual loop.

## 7. Verification and Deployment (45 seconds)

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m app.evaluation \
  --json-output /tmp/evaluation.json \
  --markdown-output /tmp/evaluation.md
.venv/bin/python -m app.deployment --files-only --root .
```

Show 100% fixed-task success, full offline tests, and the 11 deployment
configuration checks. If Docker is available, finish with
`docker compose up -d`, `/health`, and
`python -m app.deployment --base-url http://127.0.0.1:8000`.
