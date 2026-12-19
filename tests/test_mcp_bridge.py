import asyncio
from pathlib import Path
import sys

import pytest
from mcp import StdioServerParameters

from app.agent.loop import AgentLoop
from app.mcp.bridge import register_discovered_tools
from app.mcp.client import (
    McpStdioClient,
    McpToolDefinition,
    McpToolResult,
)
from app.models.base import (
    ModelClient,
    ModelResponse,
    ToolCall,
)
from app.tools.registry import ToolArgumentsError

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


class ScriptedModel(ModelClient):
    mode = "mock"

    def __init__(self, responses):
        self.responses = list(responses)
        self.seen_tools: list[list[str]] = []

    async def generate(self, messages, tools=None):
        del messages
        self.seen_tools.append([tool.name for tool in tools or []])
        return self.responses.pop(0)


class FakeMcpClient:
    def __init__(self, definitions):
        self.definitions = definitions
        self.calls = []

    async def list_tools(self):
        return self.definitions

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))
        return McpToolResult(tool_name=name, text="value-from-protocol")


def test_bridge_builds_strict_schema_models_and_calls_the_client():
    definition = McpToolDefinition(
        name="calculator",
        description="Calculate safely.",
        input_schema={
            "type": "object",
            "properties": {
                "expr": {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 20,
                },
                "precision": {
                    "type": "integer",
                    "minimum": 0,
                    "maximum": 6,
                },
            },
            "required": ["expr"],
        },
    )
    client = FakeMcpClient([definition])
    registry = asyncio.run(
        register_discovered_tools(client, prefix="mcp_")
    )

    assert registry.names() == ["mcp_calculator"]
    spec = registry.get("mcp_calculator")
    schema = spec.arguments_model.model_json_schema()
    assert schema["required"] == ["expr"]
    assert schema["additionalProperties"] is False
    assert asyncio.run(
        registry.execute_async(
            "mcp_calculator",
            {"expr": "1+1", "precision": 2},
        )
    ) == "value-from-protocol"
    assert client.calls == [("calculator", {"expr": "1+1", "precision": 2})]

    with pytest.raises(ToolArgumentsError):
        asyncio.run(
            registry.execute_async("mcp_calculator", {"expr": 1})
        )
    assert len(client.calls) == 1


def test_agent_loop_awaits_an_async_mcp_backed_tool():
    definition = McpToolDefinition(
        name="make_todo",
        description="Create a todo through a fake protocol client.",
        input_schema={
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    )
    client = FakeMcpClient([definition])

    async def scenario():
        registry = await register_discovered_tools(client)
        model = ScriptedModel(
            [
                ModelResponse(
                    tool_calls=[
                        ToolCall(
                            id="call_1",
                            name="make_todo",
                            arguments={"text": "async review"},
                        )
                    ]
                ),
                ModelResponse(content="Created asynchronously."),
            ]
        )
        return await AgentLoop(model, registry).run("create an async todo")

    result = asyncio.run(scenario())

    assert result.content == "Created asynchronously."
    assert result.steps[0].status == "completed"
    assert result.steps[0].result == "value-from-protocol"
    assert client.calls == [("make_todo", {"text": "async review"})]


def test_agent_calls_calculator_through_a_real_mcp_stdio_session():
    async def scenario():
        server = StdioServerParameters(
            command=sys.executable,
            args=["-m", "app.mcp.server"],
            cwd=str(REPOSITORY_ROOT),
        )
        async with McpStdioClient(server) as client:
            registry = await register_discovered_tools(client)
            model = ScriptedModel(
                [
                    ModelResponse(
                        tool_calls=[
                            ToolCall(
                                id="call_1",
                                name="calculator",
                                arguments={"expr": "12*8+5"},
                            )
                        ]
                    ),
                    ModelResponse(content="The MCP result is 101."),
                ]
            )
            result = await AgentLoop(model, registry).run("calculate")
        return result, model

    result, model = asyncio.run(scenario())

    assert result.content == "The MCP result is 101."
    assert result.steps[0].tool == "calculator"
    assert result.steps[0].result == "101"
    assert model.seen_tools[0] == ["calculator"]
