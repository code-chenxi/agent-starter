"""Standalone MCP server exposing the calculator tool over stdio."""

from __future__ import annotations

from typing import Annotated

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from app.tools.builtin import calculator

SERVER_NAME = "agent-starter-tools"


def calculate_tool(expr: str) -> str:
    expression = expr.strip()
    if not expression:
        raise ValueError("expr must not be blank")
    if len(expression) > 200:
        raise ValueError("expr must contain at most 200 characters")
    return calculator(expression)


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


mcp = create_server()


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
