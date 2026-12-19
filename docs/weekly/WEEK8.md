# Week 8: MCP

Period: 2026-12-19. Budget: 4–5 hours.
Goal: expose one existing tool through MCP, consume it with an async client,
and let the Agent Loop invoke it through the protocol.

**Status: Complete.** All five tasks and five acceptance checks passed on
2026-12-19 with **177 offline tests**.

## Tasks

- [x] W08-T01（[Issue #127](https://github.com/code-chenxi/agent-starter/issues/127) /
  [PR #132](https://github.com/code-chenxi/agent-starter/pull/132)）Add the
  official MCP SDK and a standalone calculator stdio server.
- [x] W08-T02（[Issue #128](https://github.com/code-chenxi/agent-starter/issues/128) /
  [PR #133](https://github.com/code-chenxi/agent-starter/pull/133)）Implement
  the async stdio client with bounded timeouts and typed errors.
- [x] W08-T03（[Issue #129](https://github.com/code-chenxi/agent-starter/issues/129) /
  [PR #134](https://github.com/code-chenxi/agent-starter/pull/134)）Bridge
  discovered MCP tools into the async Agent tool registry.
- [x] W08-T04（[Issue #130](https://github.com/code-chenxi/agent-starter/issues/130) /
  [PR #135](https://github.com/code-chenxi/agent-starter/pull/135)）Verify MCP
  errors, cancellation, clean shutdown, and the offline smoke command.
- [x] W08-T05（[Issue #131](https://github.com/code-chenxi/agent-starter/issues/131) /
  [PR #136](https://github.com/code-chenxi/agent-starter/pull/136)）Document
  the MCP workflow, commands, and boundaries.

## Acceptance

- [x] The MCP server starts independently over stdio.
- [x] The MCP client connects, initializes, discovers tools, and invokes calls.
- [x] The Agent discovers `calculator` from the MCP server.
- [x] The Agent executes `calculator` through the protocol instead of a local
  Python function.
- [x] Tool errors, invalid schema arguments, timeouts, cancellation, and
  shutdown failures map to stable errors.

## Architecture

1. `app/mcp/server.py` creates a `FastMCP` server and exposes the bounded
   calculator as a typed tool over stdio.
2. `app/mcp/client.py` owns one subprocess and initialized `ClientSession`.
   It captures child stderr, applies connection and request timeouts, and
   returns typed tool definitions and results.
3. `app/mcp/schema.py` converts the discovered JSON input schema into a strict
   Pydantic model, including required fields, enums, nullable values, and
   common length/range constraints.
4. `app/mcp/bridge.py` registers protocol-backed `ToolSpec` handlers. Invalid
   arguments fail locally before a call; MCP failures become tool errors.
5. `ToolRegistry.execute_async` awaits async handlers while sync tools and
   human approval continue to use the existing synchronous path.

Transport and protocol details remain inside `app/mcp`; the Agent Loop only
sees normal registered tools.

## Failure Handling

| Failure | Public result |
|---|---|
| Server cannot start or session is not connected | `McpConnectionError` |
| Connect, discovery, or call exceeds its timeout | `McpTimeoutError` |
| Protocol/SDK error or malformed tool schema | `McpProtocolError` |
| Server returns a tool error | `McpToolError` with sanitized text |
| Agent invokes a bridge tool that fails | `TOOL_EXECUTION_FAILED` |

Child stderr is captured and not included in API or client error messages.
Absolute POSIX and Windows paths in tool error text are redacted.

## Run and Verify

The server normally runs as a child process owned by the client:

```bash
.venv/bin/python -m app.mcp.server
```

Discover tools and run one call through the real MCP protocol:

```bash
.venv/bin/python -m app.mcp --list
.venv/bin/python -m app.mcp '12*8+5'
```

The smoke command starts the local server, initializes a session, lists the
tool schema, calls `calculator`, closes the session, and exits the child.

Programmatic use inside one event loop:

```python
from app.mcp.bridge import register_discovered_tools
from app.mcp.client import McpStdioClient
from app.mcp.smoke import local_server_parameters

async with McpStdioClient(local_server_parameters()) as client:
    registry = await register_discovered_tools(client)
    result = await registry.execute_async("calculator", {"expr": "6*7"})
```

Run the full offline suite:

```bash
.venv/bin/python -m pytest -q
```

Verification on 2026-12-19:

- `177 passed`, with only the existing Starlette/httpx warning.
- Discovery, real stdio calls, invalid arguments, unknown tools, tool failures,
  timeouts, cancellation, and no-orphan shutdown are covered.
- `python -m app.mcp '12*8+5'` returns `101` without a model API key.

## Current Limits

- This milestone exposes one tool, `calculator`; discovery and bridging are
  generic, but no other built-in tool is exported yet.
- The MCP client connects per workflow instead of maintaining a shared daemon.
- MCP tool calls are part of the offline smoke and Agent tests, not the default
  production `/agent` registry, so startup does not spawn extra processes.
- The dynamic schema converter covers the JSON Schema subset needed by local
  MCP tools; unsupported complex schema constructs fail explicitly.
