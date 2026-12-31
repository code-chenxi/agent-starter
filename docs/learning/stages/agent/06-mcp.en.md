# 06 MCP (Model Context Protocol)

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/06-mcp/main.py`. Project landing spots: `app/mcp/`, with LangGraph in `app/frameworks/`.

## Goals

- Explain what MCP solves: tools are exposed via a protocol, discovered first and then called;
- Independently start a stdio MCP server, with the client connecting, discovering, and calling;
- Bridge MCP tools into the Agent registry, with calls going through the protocol rather than local functions;
- (LangGraph subsection) Draw the framework boundary clearly, and prove equivalence with consistency.

## Necessary Concepts

### Three Roles and One stdio Channel

In Section 02, tools are in-process functions; adding a tool means changing code and releasing a version. MCP (Model Context Protocol) turns tools into protocol services: the server declares its tool list and input schemas, and the client first discovers (list) and then calls (call); tools can be independent processes/languages/releases; the cost is an extra layer of protocol and process management. The server `app/mcp/server.py` uses FastMCP to expose calculator, started independently with `python -m app.mcp.server`, sending and receiving JSON-RPC over stdio. Iron rule: stdout is the protocol channel, server logs always go to stderr, and stray prints break the framing. The client `McpStdioClient` spawns the subprocess, initializes, discovers, and calls, with bounded timeouts on all three stages.

```python
def create_server() -> FastMCP:
    server = FastMCP(
        SERVER_NAME,
        instructions="Safe local tools exposed by Agent Starter.",
    )

    @server.tool(
        name="calculator",
        description="Safely evaluate a finite arithmetic expression (+, -, *, /).",
        annotations=ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    def calculator_tool(
        expr: Annotated[
            str,
            Field(
                min_length=1,
                max_length=200,
                description="Finite arithmetic expression using +, -, *, and /.",
            ),
        ],
    ) -> str:
        """Evaluate a bounded finite arithmetic expression."""
        return calculate_tool(expr)

    return server
```

### The Order of Discovery, Validation, and Calling

The bridging layer's `discover()` in `app/mcp/bridge.py` discovers tools, and `register_discovered_tools()` registers them into `ToolRegistry`, indistinguishable from local tools to the loop, with protocol details not leaking to the upper layer. A discovered JSON schema is first converted by `build_arguments_model()` in `app/mcp/schema.py` into a strict Pydantic model, and the request is sent only after local validation passes; complex schemas that cannot be converted error explicitly — better to fail than to generate wrong validation. The example uses JSON-RPC shapes to demonstrate list/call/errors; the handshake and capability negotiation are handled by the SDK.

```python
class ToolServer:
    """模拟 MCP 服务端：工具带输入 schema 暴露，调用前本地校验。"""

    def __init__(self, tools: dict) -> None:
        # tools: 名称 -> (处理函数, 必填参数集合)
        self.tools = tools

    def handle(self, raw: str) -> str:
        request = json.loads(raw)
        method, req_id = request.get("method"), request.get("id")
        try:
            if method == "tools/list":
                result = {"tools": [
                    {"name": name, "inputSchema": {
                        "type": "object", "required": sorted(required)}}
                    for name, (_, required) in sorted(self.tools.items())]}
            elif method == "tools/call":
                params = request["params"]
                handler, required = self.tools[params["name"]]
                arguments = params.get("arguments", {})
                missing = required - arguments.keys()
                if missing:  # 参数不合法不浪费一次协议往返
                    raise ValueError(f"缺少参数：{sorted(missing)}")
                result = {"content": handler(**arguments)}
            else:
                raise ValueError(f"未知方法：{method}")
            return json.dumps({"jsonrpc": "2.0", "id": req_id,
                               "result": result}, ensure_ascii=False)
        except Exception as exc:  # 错误分型走协议返回，不崩进程
            return json.dumps({"jsonrpc": "2.0", "id": req_id,
                               "error": {"message": str(exc)}},
                              ensure_ascii=False)
```

### Failure Handling and Lifecycle

Errors come in four tiers: `McpConnectionError`, `McpTimeoutError`, `McpProtocolError`, `McpToolError`, mapped after bridging to stable tool-layer errors. Error text is redacted (absolute paths masked, subprocess stderr not leaked); on cancellation/exception, the session is closed and the subprocess exited, leaving no orphans. Smoke entry point: `python -m app.mcp --list`. Currently, MCP tools are deliberately not mounted into the production registry by default (startup spawns extra processes, and the resident/reconnection policy is undecided) — this is an explicitly written limitation. Proving it "went through the protocol": after stopping the server, calls must fail; if it can still compute, it secretly took the local function path.

### Subsection: LangGraph Orchestration

Hand-write the loop first (Section 02), then pick one framework. The selection rationale is in the ADR (`docs/adr/0001-agent-framework.md`): explicit state and conditional routing correspond to the existing `model → tools → model`, it can call our own `ModelClient` and `ToolRegistry`, and it is not tied to a provider. The graph's three elements: state (`AgentGraphState`, holding only serializable data), nodes (returning only partial updates), and conditional edges (routing only, no business logic); a cycle must have a step limit. The `AGENT_ORCHESTRATOR` switch (manual/langgraph) is validated and exposed in `/health`, with manual as the default. The boundary: the framework manages state merging/routing/event dispatch, while the application manages credentials, allowlists, validation, approval, persistence, SSE, and error codes — first ask "what remains if you delete the framework". Equivalence takes evidence: the six parity scenarios in `app/frameworks/benchmark.py` (multi-step success, allowlist rejection, unknown tool, tool failure, approval pause, step limit) are compared item by item; testing only the happy path does not count as equivalence.

```python
    def _build_graph(self):
        builder = StateGraph(AgentGraphState)
        builder.add_node("model", self._model_node)
        builder.add_node("tools", self._tools_node)
        builder.add_node("finalize", self._finalize_node)
        builder.add_edge(START, "model")
        builder.add_conditional_edges(
            "model",
            self._route_after_model,
            {"tools": "tools", "finalize": "finalize"},
        )
        builder.add_conditional_edges(
            "tools",
            self._route_after_tools,
            {"model": "model", "finalize": "finalize"},
        )
        builder.add_edge("finalize", END)
        return builder.compile()
```

## Hands-on Tasks

Implement on `app/` (when a reference implementation already exists, write it yourself first, then compare):

1. Run the example, comparing the four groups of assertions — discovery/schema, protocol calls, error returns, and the graph orchestration cycle: `python agent-lab/06-mcp/main.py`.
2. `app/mcp/server.py`: FastMCP exposes calculator (with annotations and parameter constraints), started over stdio, logs to stderr.
3. `app/mcp/client.py`: an async stdio client — spawn the subprocess, initialize, discover, call; timeouts on the three stages of connection/discovery/calling; four tiers of error types; clean shutdown on cancellation.
4. `app/mcp/schema.py` + `bridge.py`: convert JSON schema to a strict Pydantic model (explicitly error if unsupported); register discovered tools into `ToolRegistry`.
5. Smoke test: `python -m app.mcp --list` to see the tools and schemas; call calculator through the bridge to compute `12*8+5`; stop the server and call again to confirm failure.
6. LangGraph: `app/frameworks/langgraph_adapter.py` implements the model/tools/finalize nodes and conditional edges using the existing contracts; validate the `AGENT_ORCHESTRATOR` switch; run the parity benchmark.

## Acceptance Criteria

- [ ] All assertions in the example pass; `python -m app.mcp --list` lists calculator and its input schema;
- [ ] Calling through the protocol returns 101; after stopping the server, calls fail (proving it goes through the protocol); invalid arguments are rejected locally without sending a protocol request;
- [ ] Connection failures / timeouts / protocol errors / tool errors map to stable errors, with no absolute paths in the text; no orphan subprocesses after cancellation;
- [ ] Starting with `AGENT_ORCHESTRATOR=langgraph` and running a multi task gives the same steps as manual, and `/health` shows the current orchestrator; a misspelled switch value errors at startup;
- [ ] Parity 6/6 consistent; manual is still the default; `.venv/bin/python -m pytest -q` is fully green.

## Advanced Tasks

- Build your own MCP server: turn one capability of your own project (for example, querying tasks or logs) into an MCP server that the Agent can call.
- Permission control: the server side validates callers, and dangerous tools are not exposed by default.
- Multi-server management: connect to 2 or more servers at the same time, distinguishing sources when tool names collide.

Acceptance: your own server is successfully called by the Agent to complete a task; unauthorized calls are rejected.

## Common Pitfalls

- Logging to stdout and breaking stdio framing; calling directly after discovery without validation.
- Setting timeouts only on calls; not closing the subprocess after cancellation, leaving orphans.
- Errors leaking absolute paths/stderr; silently letting unsupported schemas through.
- Protocol details leaking to the upper layer; mounting MCP tools into production by default without considering residency and reconnection.
- (LangGraph) Treating the framework as a platform replacement, adopting two frameworks at once, equivalence by word of mouth, forgetting the step limit in the graph, stuffing non-serializable objects into state, nodes writing back the entire state, routing doing business logic, testing only happy-path parity, treating node events as a token stream.
