import asyncio
from pathlib import Path
import sys
from textwrap import dedent

import pytest
from mcp import StdioServerParameters

from app.mcp.client import (
    McpConnectionError,
    McpStdioClient,
    McpTimeoutError,
    McpToolError,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def calculator_server() -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp.server"],
        cwd=str(REPOSITORY_ROOT),
    )


def slow_server_parameters(tmp_path: Path) -> StdioServerParameters:
    script = tmp_path / "slow_mcp_server.py"
    script.write_text(
        dedent(
            """
            import anyio
            from mcp.server.fastmcp import FastMCP

            server = FastMCP("slow-test")

            @server.tool(name="wait")
            async def wait(seconds: float) -> str:
                await anyio.sleep(seconds)
                return "finished"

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


def test_client_discovers_and_calls_the_stdio_server():
    async def scenario():
        async with McpStdioClient(calculator_server()) as client:
            definitions = await client.list_tools()
            result = await client.call_tool("calculator", {"expr": "12*8+5"})

        assert [item.name for item in definitions] == ["calculator"]
        assert definitions[0].input_schema["required"] == ["expr"]
        assert definitions[0].annotations is not None
        assert definitions[0].annotations.read_only_hint is True
        assert definitions[0].annotations.destructive_hint is False
        assert result.text == "101"
        assert client.connected is False

    asyncio.run(scenario())


def test_client_maps_tool_errors_and_redacts_host_paths():
    async def scenario():
        async with McpStdioClient(calculator_server()) as client:
            with pytest.raises(McpToolError) as division:
                await client.call_tool("calculator", {"expr": "1/0"})
            with pytest.raises(McpToolError) as missing:
                await client.call_tool("missing_tool", {})

        assert "division by zero" in str(division.value).lower()
        assert str(REPOSITORY_ROOT) not in str(division.value)
        assert "missing_tool" in str(missing.value)

    asyncio.run(scenario())


def test_client_requires_an_active_connection():
    async def scenario():
        client = McpStdioClient(calculator_server())
        with pytest.raises(McpConnectionError):
            await client.list_tools()

    asyncio.run(scenario())


def test_client_maps_startup_failure_without_exposing_command_path():
    async def scenario():
        client = McpStdioClient(
            StdioServerParameters(
                command="/definitely/missing/mcp-server",
                args=[],
            )
        )
        with pytest.raises(McpConnectionError) as caught:
            await client.__aenter__()
        assert "/definitely/missing" not in str(caught.value)

    asyncio.run(scenario())


def test_client_enforces_call_timeout_and_closes_cleanly(tmp_path):
    async def scenario():
        async with McpStdioClient(
            slow_server_parameters(tmp_path),
            request_timeout_seconds=5.0,
        ) as client:
            with pytest.raises(McpTimeoutError):
                await client.call_tool(
                    "wait",
                    {"seconds": 1.0},
                    timeout_seconds=0.1,
                )

        assert client.connected is False

    asyncio.run(scenario())
