"""Async Model Context Protocol client for local stdio servers."""

from __future__ import annotations

import asyncio
from contextlib import AsyncExitStack
from datetime import timedelta
import json
import logging
import re
import tempfile
from typing import Any, Self

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.shared.exceptions import McpError
from pydantic import BaseModel, ConfigDict, Field

from app.observability.logging import log_event

logger = logging.getLogger(__name__)

_ABSOLUTE_PATH = re.compile(r"(?:[A-Za-z]:\\[^\s]+|/(?:[^\s/]+/)*[^\s/]+)")


class McpClientError(Exception):
    code = "MCP_CLIENT_ERROR"


class McpConnectionError(McpClientError):
    code = "MCP_CONNECTION_ERROR"


class McpTimeoutError(McpClientError):
    code = "MCP_TIMEOUT"


class McpProtocolError(McpClientError):
    code = "MCP_PROTOCOL_ERROR"


class McpToolError(McpClientError):
    code = "MCP_TOOL_ERROR"

    def __init__(self, tool_name: str, message: str = "tool call failed") -> None:
        self.tool_name = tool_name
        super().__init__(f"MCP tool {tool_name!r} {message}")


class McpToolAnnotations(BaseModel):
    """MCP tool annotation hints, carried through discovery.

    Hints are advisory and may be absent (``None``).  The bridge
    treats anything that is not explicitly read-only as needing
    human approval, so a missing hint never grants direct execution.
    """

    model_config = ConfigDict(frozen=True, populate_by_name=True)

    title: str | None = None
    read_only_hint: bool | None = Field(
        default=None,
        alias="readOnlyHint",
    )
    destructive_hint: bool | None = Field(
        default=None,
        alias="destructiveHint",
    )
    idempotent_hint: bool | None = Field(
        default=None,
        alias="idempotentHint",
    )
    open_world_hint: bool | None = Field(
        default=None,
        alias="openWorldHint",
    )


class McpToolDefinition(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str = Field(min_length=1, max_length=128)
    description: str = ""
    input_schema: dict[str, Any] = Field(default_factory=dict)
    annotations: McpToolAnnotations | None = None


class McpToolResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    tool_name: str
    text: str


def _public_error_message(text: str) -> str:
    sanitized = _ABSOLUTE_PATH.sub("<redacted>", text)
    sanitized = re.sub(
        r"^error\s+calling\s+tool\s+['\"][^'\"]+['\"]\s*:\s*",
        "",
        sanitized,
        flags=re.IGNORECASE,
    )
    sanitized = re.sub(r"\s+", " ", sanitized).strip()
    if not sanitized:
        return "tool call failed"
    return sanitized[:240]


def _render_result(content: list[Any], structured: Any) -> str:
    text_parts = [
        block.text
        for block in content
        if isinstance(getattr(block, "text", None), str) and block.text
    ]
    if text_parts:
        return "\n".join(text_parts)
    if structured is not None:
        return json.dumps(structured, ensure_ascii=False, separators=(",", ":"))
    return ""


class McpStdioClient:
    """Own one MCP stdio subprocess and its initialized protocol session."""

    def __init__(
        self,
        server: StdioServerParameters,
        *,
        connect_timeout_seconds: float = 10.0,
        request_timeout_seconds: float = 10.0,
    ) -> None:
        if connect_timeout_seconds <= 0 or request_timeout_seconds <= 0:
            raise ValueError("MCP timeouts must be greater than zero")
        self._server = server
        self._connect_timeout = connect_timeout_seconds
        self._request_timeout = request_timeout_seconds
        self._stack: AsyncExitStack | None = None
        self._session: ClientSession | None = None

    @property
    def connected(self) -> bool:
        return self._session is not None

    async def __aenter__(self) -> Self:
        if self.connected:
            raise McpProtocolError("MCP client is already connected")

        stack = AsyncExitStack()
        try:
            errlog = tempfile.TemporaryFile(mode="w+", encoding="utf-8")
            stack.callback(errlog.close)
            read_stream, write_stream = await stack.enter_async_context(
                stdio_client(self._server, errlog=errlog)
            )
            session = ClientSession(
                read_stream,
                write_stream,
                read_timeout_seconds=timedelta(
                    seconds=self._request_timeout
                ),
            )
            await stack.enter_async_context(session)
            try:
                async with asyncio.timeout(self._connect_timeout):
                    await session.initialize()
            except TimeoutError as exc:
                raise McpTimeoutError(
                    "MCP server connection timed out"
                ) from exc
            self._stack = stack
            self._session = session
            return self
        except McpClientError:
            await self._close_stack(stack)
            raise
        except Exception as exc:
            await self._close_stack(stack)
            log_event(
                logger,
                logging.WARNING,
                "mcp.connection.failed",
                exception_type=type(exc).__name__,
            )
            raise McpConnectionError(
                "MCP server could not be started"
            ) from None

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        del exc_type, exc, tb
        await self.close()

    async def close(self) -> None:
        stack = self._stack
        self._stack = None
        self._session = None
        if stack is not None:
            await self._close_stack(stack)

    @staticmethod
    async def _close_stack(stack: AsyncExitStack) -> None:
        try:
            await stack.aclose()
        except Exception as exc:
            log_event(
                logger,
                logging.WARNING,
                "mcp.shutdown.failed",
                exception_type=type(exc).__name__,
            )

    def _require_session(self) -> ClientSession:
        if self._session is None:
            raise McpConnectionError("MCP client is not connected")
        return self._session

    async def list_tools(
        self,
        *,
        timeout_seconds: float | None = None,
    ) -> list[McpToolDefinition]:
        session = self._require_session()
        timeout = timeout_seconds or self._request_timeout
        if timeout <= 0:
            raise ValueError("timeout_seconds must be greater than zero")
        try:
            async with asyncio.timeout(timeout):
                listed = await session.list_tools()
        except TimeoutError as exc:
            raise McpTimeoutError("MCP tool discovery timed out") from exc
        except McpError as exc:
            log_event(
                logger,
                logging.WARNING,
                "mcp.tool_discovery.failed",
                error_code=exc.error.code,
                exception_type=type(exc).__name__,
            )
            raise McpProtocolError("MCP tool discovery failed") from None
        except Exception as exc:
            log_event(
                logger,
                logging.WARNING,
                "mcp.tool_discovery.failed",
                exception_type=type(exc).__name__,
            )
            raise McpProtocolError("MCP tool discovery failed") from None

        definitions: list[McpToolDefinition] = []
        for tool in listed.tools:
            schema = tool.inputSchema
            if not isinstance(schema, dict):
                raise McpProtocolError("MCP tool schema is invalid")
            annotations = getattr(tool, "annotations", None)
            definitions.append(
                McpToolDefinition(
                    name=tool.name,
                    description=tool.description or "",
                    input_schema=schema,
                    annotations=(
                        McpToolAnnotations.model_validate(
                            annotations.model_dump(by_alias=True)
                        )
                        if annotations is not None
                        else None
                    ),
                )
            )
        return definitions

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
        *,
        timeout_seconds: float | None = None,
    ) -> McpToolResult:
        session = self._require_session()
        if not name.strip():
            raise ValueError("tool name must not be blank")
        tool_arguments = {} if arguments is None else arguments
        if not isinstance(tool_arguments, dict):
            raise ValueError("tool arguments must be an object")
        timeout = timeout_seconds or self._request_timeout
        if timeout <= 0:
            raise ValueError("timeout_seconds must be greater than zero")

        try:
            async with asyncio.timeout(timeout):
                result = await session.call_tool(
                    name,
                    tool_arguments,
                    read_timeout_seconds=timedelta(seconds=timeout),
                )
        except TimeoutError as exc:
            raise McpTimeoutError("MCP tool call timed out") from exc
        except McpError as exc:
            # Tool name and codes only: the arguments sent to
            # the MCP server are parameter content.
            log_event(
                logger,
                logging.WARNING,
                "mcp.tool_call.failed",
                tool=name,
                error_code=exc.error.code,
                exception_type=type(exc).__name__,
                argument_count=len(tool_arguments),
            )
            raise McpProtocolError("MCP tool call failed") from None
        except Exception as exc:
            log_event(
                logger,
                logging.WARNING,
                "mcp.tool_call.failed",
                tool=name,
                exception_type=type(exc).__name__,
                argument_count=len(tool_arguments),
            )
            raise McpProtocolError("MCP tool call failed") from None

        text = _render_result(result.content, result.structuredContent)
        if result.isError:
            raise McpToolError(name, _public_error_message(text))
        return McpToolResult(tool_name=name, text=text)
