"""Offline smoke workflow for MCP discovery and one protocol call."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from mcp import StdioServerParameters

from app.mcp.client import McpClientError, McpStdioClient

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def local_server_parameters() -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp.server"],
        cwd=str(REPOSITORY_ROOT),
    )


async def run_smoke(
    expr: str | None = "12*8+5",
    *,
    server: StdioServerParameters | None = None,
    timeout_seconds: float = 10.0,
) -> dict[str, Any]:
    async with McpStdioClient(
        server or local_server_parameters(),
        connect_timeout_seconds=timeout_seconds,
        request_timeout_seconds=timeout_seconds,
    ) as client:
        definitions = await client.list_tools()
        tools = [
            {
                "name": definition.name,
                "description": definition.description,
            }
            for definition in definitions
        ]
        payload: dict[str, Any] = {"ok": True, "tools": tools}
        if expr is None:
            return payload
        result = await client.call_tool("calculator", {"expr": expr})
        payload["call"] = {
            "tool": "calculator",
            "arguments": {"expr": expr},
            "result": result.text,
        }
        return payload


def safe_error_payload(error: McpClientError) -> dict[str, Any]:
    return {
        "ok": False,
        "error": {
            "code": error.code,
            "message": str(error),
        },
    }
