import asyncio
import os
from pathlib import Path
import sys
from textwrap import dedent

import pytest
from mcp import StdioServerParameters

from app.mcp.bridge import register_discovered_tools
from app.mcp.client import (
    McpStdioClient,
    McpTimeoutError,
    McpToolDefinition,
    McpToolError,
)
from app.mcp.smoke import run_smoke
from app.tools.registry import ToolExecutionError

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def probe_server(tmp_path: Path) -> StdioServerParameters:
    script = tmp_path / "probe_mcp_server.py"
    script.write_text(
        dedent(
            """
            import os
            import anyio
            from mcp.server.fastmcp import FastMCP

            server = FastMCP("probe")

            @server.tool(name="pid")
            def pid() -> str:
                return str(os.getpid())

            @server.tool(name="wait")
            async def wait(seconds: float) -> str:
                await anyio.sleep(seconds)
                return "finished"

            @server.tool(name="fail")
            def fail() -> str:
                raise ValueError("synthetic tool failure")

            if __name__ == "__main__":
                server.run(transport="stdio")
            """
        ).strip(),
        encoding="utf-8",
    )
    return StdioServerParameters(
        command=sys.executable,
        args=[str(script)],
        cwd=str(REPOSITORY_ROOT),
    )


def process_exists(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


async def wait_for_exit(pid: int, timeout: float = 3.0) -> bool:
    deadline = asyncio.get_running_loop().time() + timeout
    while process_exists(pid):
        if asyncio.get_running_loop().time() >= deadline:
            return False
        await asyncio.sleep(0.05)
    return True


def test_cancelled_call_shuts_down_the_server_without_orphans(tmp_path):
    async def scenario():
        async with McpStdioClient(probe_server(tmp_path)) as client:
            pid = int(
                (await client.call_tool("pid", {})).text.strip()
            )
            task = asyncio.create_task(
                client.call_tool("wait", {"seconds": 5.0})
            )
            await asyncio.sleep(0.05)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        assert await wait_for_exit(pid)

    asyncio.run(scenario())


def test_timeout_and_tool_errors_are_stable_and_server_exits(tmp_path):
    async def scenario():
        async with McpStdioClient(probe_server(tmp_path)) as client:
            pid = int(
                (await client.call_tool("pid", {})).text.strip()
            )
            with pytest.raises(McpTimeoutError, match="timed out"):
                await client.call_tool(
                    "wait",
                    {"seconds": 1.0},
                    timeout_seconds=0.1,
                )
            with pytest.raises(McpToolError, match="synthetic tool failure"):
                await client.call_tool("fail", {})
        assert await wait_for_exit(pid)

    asyncio.run(scenario())


def test_bridge_maps_protocol_failures_to_tool_errors():
    class FailingClient:
        async def list_tools(self):
            return [
                McpToolDefinition(
                    name="calculator",
                    input_schema={
                        "type": "object",
                        "properties": {"expr": {"type": "string"}},
                        "required": ["expr"],
                    },
                )
            ]

        async def call_tool(self, name, arguments):
            del name, arguments
            raise McpToolError("calculator", "division by zero")

    async def scenario():
        registry = await register_discovered_tools(FailingClient())
        with pytest.raises(ToolExecutionError, match="MCP tool failed"):
            await registry.execute_async("calculator", {"expr": "1/0"})

    asyncio.run(scenario())


def test_smoke_discovers_tools_and_calls_calculator_offline():
    listed = asyncio.run(run_smoke(None))
    called = asyncio.run(run_smoke("12*8+5"))

    assert listed == {
        "ok": True,
        "tools": [
            {
                "name": "calculator",
                "description": (
                    "Safely evaluate a finite arithmetic expression (+, -, *, /)."
                ),
            }
        ],
    }
    assert called["call"] == {
        "tool": "calculator",
        "arguments": {"expr": "12*8+5"},
        "result": "101",
    }
