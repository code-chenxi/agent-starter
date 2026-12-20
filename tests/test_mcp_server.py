import asyncio
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


def server_parameters() -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp.server"],
        cwd=str(REPOSITORY_ROOT),
    )


async def list_server_tools():
    async with stdio_client(server_parameters()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            return listed.tools


async def call_server_tool(name: str, arguments: dict):
    async with stdio_client(server_parameters()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            return await session.call_tool(name, arguments)


def test_server_exposes_schema_and_calculates_through_stdio():
    tools = asyncio.run(list_server_tools())

    assert [tool.name for tool in tools] == ["calculator"]
    calculator = tools[0]
    assert calculator.description
    assert calculator.inputSchema["type"] == "object"
    assert calculator.inputSchema["properties"]["expr"]["type"] == "string"
    assert calculator.inputSchema["properties"]["expr"]["maxLength"] == 200
    assert calculator.inputSchema["required"] == ["expr"]
    assert calculator.annotations is not None
    assert calculator.annotations.readOnlyHint is True
    assert calculator.annotations.destructiveHint is False


def test_server_returns_result_and_protocol_tool_errors():
    success = asyncio.run(call_server_tool("calculator", {"expr": "12*8+5"}))
    division = asyncio.run(call_server_tool("calculator", {"expr": "1/0"}))
    blank = asyncio.run(call_server_tool("calculator", {"expr": "  "}))

    assert success.isError is False
    assert success.content[0].text == "101"
    assert division.isError is True
    assert "division by zero" in division.content[0].text.lower()
    assert blank.isError is True
    assert "blank" in blank.content[0].text.lower()


def test_server_rejects_unknown_tool_through_protocol():
    result = asyncio.run(call_server_tool("missing_tool", {}))

    assert result.isError is True
    assert "missing_tool" in result.content[0].text
