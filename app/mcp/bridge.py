"""Register discovered MCP tools as protocol-backed Agent tools.

Approval policy: only a tool explicitly annotated ``readOnlyHint``
(and not ``destructiveHint``) executes directly in the agent loop.
Destructive tools, tools that are not read-only, and tools with no
annotations at all default conservatively to
``requires_approval=True`` plus ``side_effect=True``, so they park
for human review and claim the approval path's persistent
idempotency record instead of running unattended.
"""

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


def _executes_directly(definition: Any) -> bool:
    annotations = getattr(definition, "annotations", None)
    if annotations is None:
        return False
    return (
        annotations.read_only_hint is True
        and annotations.destructive_hint is not True
    )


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
        seen: set[str] = set()
        for definition in definitions:
            if not _VALID_TOOL_NAME.fullmatch(definition.name):
                raise ValueError(
                    f"unsupported MCP tool name: {definition.name!r}"
                )
            if definition.name in seen:
                raise ValueError(
                    f"duplicate MCP tool name: {definition.name!r}"
                )
            seen.add(definition.name)
        return cls(client, definitions)

    async def aclose(self) -> None:
        """Close the underlying MCP client connection."""
        close = getattr(self._client, "close", None)
        if callable(close):
            await close()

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
        # Build and validate every spec before registering any of
        # them: a duplicate, conflicting, unconvertible, or over-long
        # tool must fail the whole batch without leaving the registry
        # half-populated (or holding a name that later breaks
        # registry.schemas(), whose names are capped at 128 chars).
        specs: list[ToolSpec] = []
        for definition in self._definitions:
            registered_name = f"{prefix}{definition.name}"
            if not _VALID_TOOL_NAME.fullmatch(registered_name):
                raise ValueError(
                    f"registered MCP tool name is invalid: "
                    f"{registered_name!r}"
                )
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

            guarded = not _executes_directly(definition)
            specs.append(
                ToolSpec(
                    name=registered_name,
                    description=definition.description,
                    arguments_model=arguments_model,
                    handler=handler,
                    requires_approval=guarded,
                    side_effect=guarded,
                )
            )
        registry.register_many(specs)
        # The handlers above hold the MCP client (a subprocess
        # connection); hand its close to the registry so app
        # shutdown closes it after in-flight runs drain.  The
        # registry deduplicates by the client key below, so the
        # same client bridged twice still closes once.  A
        # client without close() (a test double) registers no
        # hook.
        close = getattr(self._client, "close", None)
        if callable(close):
            registry.add_shutdown_hook(
                close, key=("mcp-client", id(self._client))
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
