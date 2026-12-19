"""Register discovered MCP tools as protocol-backed Agent tools."""

from __future__ import annotations

import re
from typing import Any

from app.mcp.client import (
    McpClientError,
    McpStdioClient,
    McpTimeoutError,
)
from app.mcp.schema import build_arguments_model
from app.tools.registry import (
    ToolExecutionError,
    ToolRegistry,
    ToolSpec,
)

_VALID_TOOL_NAME = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


class McpToolBridge:
    def __init__(
        self,
        client: McpStdioClient,
        definitions: list[Any],
    ) -> None:
        self._client = client
        self._definitions = definitions

    @classmethod
    async def discover(cls, client: McpStdioClient) -> "McpToolBridge":
        definitions = await client.list_tools()
        for definition in definitions:
            if not _VALID_TOOL_NAME.fullmatch(definition.name):
                raise ValueError(
                    f"unsupported MCP tool name: {definition.name!r}"
                )
        return cls(client, definitions)

    @property
    def tool_names(self) -> list[str]:
        return [definition.name for definition in self._definitions]

    def register(
        self,
        registry: ToolRegistry,
        *,
        prefix: str = "",
    ) -> ToolRegistry:
        if prefix and not _VALID_TOOL_NAME.fullmatch(prefix):
            raise ValueError("MCP tool prefix is invalid")
        for definition in self._definitions:
            registered_name = f"{prefix}{definition.name}"
            arguments_model = build_arguments_model(
                definition.name,
                definition.input_schema,
            )

            async def handler(
                _remote_name: str = definition.name,
                **arguments: Any,
            ) -> str:
                try:
                    result = await self._client.call_tool(
                        _remote_name,
                        arguments,
                    )
                except McpTimeoutError as exc:
                    raise ToolExecutionError(
                        f"MCP tool timed out: {_remote_name}"
                    ) from exc
                except McpClientError as exc:
                    raise ToolExecutionError(
                        f"MCP tool failed: {_remote_name}"
                    ) from exc
                return result.text

            registry.register(
                ToolSpec(
                    name=registered_name,
                    description=definition.description,
                    arguments_model=arguments_model,
                    handler=handler,
                )
            )
        return registry


async def register_discovered_tools(
    client: McpStdioClient,
    registry: ToolRegistry | None = None,
    *,
    prefix: str = "",
) -> ToolRegistry:
    bridge = await McpToolBridge.discover(client)
    return bridge.register(registry or ToolRegistry(), prefix=prefix)
