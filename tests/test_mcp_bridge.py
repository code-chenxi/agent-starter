import asyncio
from pathlib import Path
import sys

import pytest
from mcp import StdioServerParameters

from app.agent.loop import AgentLoop
from app.mcp.bridge import McpToolBridge, register_discovered_tools
from app.mcp.client import (
    McpProtocolError,
    McpStdioClient,
    McpToolAnnotations,
    McpToolDefinition,
    McpToolResult,
)
from app.models.base import (
    ModelClient,
    ModelResponse,
    ToolCall,
)
from app.tools.registry import (
    ToolArgumentsError,
    ToolRegistry,
    build_default_registry,
)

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
        annotations=McpToolAnnotations(read_only_hint=True),
    )
    client = FakeMcpClient([definition])
    registry = asyncio.run(
        register_discovered_tools(client, prefix="mcp_")
    )

    assert registry.names() == ["mcp_calculator"]
    spec = registry.get("mcp_calculator")
    assert spec.requires_approval is False
    assert spec.side_effect is False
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
        annotations=McpToolAnnotations(read_only_hint=True),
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


def _definition(name, input_schema=None):
    return McpToolDefinition(
        name=name,
        description=f"{name} tool.",
        input_schema=input_schema
        or {"type": "object", "properties": {}},
    )


def test_discover_rejects_duplicate_tool_names():
    client = FakeMcpClient(
        [_definition("echo"), _definition("echo")]
    )

    with pytest.raises(ValueError, match="duplicate MCP tool name"):
        asyncio.run(McpToolBridge.discover(client))


def test_register_duplicate_names_leaves_registry_unchanged():
    bridge = McpToolBridge(
        FakeMcpClient([]),
        [
            _definition("good_tool"),
            _definition("good_tool"),
            _definition("later_tool"),
        ],
    )
    registry = ToolRegistry()

    with pytest.raises(ValueError, match="tool already registered"):
        bridge.register(registry)

    assert registry.names() == []


def test_register_unconvertible_schema_leaves_registry_unchanged():
    bridge = McpToolBridge(
        FakeMcpClient([]),
        [
            _definition("first_ok"),
            _definition("bad_schema", {"type": "string"}),
        ],
    )
    registry = ToolRegistry()

    with pytest.raises(McpProtocolError):
        bridge.register(registry)

    assert registry.names() == []


def test_register_conflict_with_existing_tool_is_atomic():
    bridge = McpToolBridge(
        FakeMcpClient([]),
        [_definition("brand_new"), _definition("calculator")],
    )
    registry = build_default_registry()
    before = registry.names()

    with pytest.raises(ValueError, match="tool already registered"):
        bridge.register(registry)

    assert registry.names() == before
    assert "brand_new" not in registry.names()


def test_register_overlong_prefixed_name_is_rejected_atomically():
    bridge = McpToolBridge(
        FakeMcpClient([]),
        [_definition("short"), _definition("a" * 100)],
    )
    registry = ToolRegistry()

    with pytest.raises(
        ValueError, match="registered MCP tool name is invalid"
    ):
        bridge.register(registry, prefix="p" * 40)

    assert registry.names() == []


def test_register_valid_batch_registers_every_tool():
    client = FakeMcpClient([])
    bridge = McpToolBridge(
        client,
        [_definition("alpha"), _definition("beta")],
    )
    registry = bridge.register(ToolRegistry(), prefix="mcp_")

    assert registry.names() == ["mcp_alpha", "mcp_beta"]
    assert [schema.name for schema in registry.schemas()] == [
        "mcp_alpha",
        "mcp_beta",
    ]
    assert (
        asyncio.run(registry.execute_async("mcp_beta", {}))
        == "value-from-protocol"
    )
    assert client.calls == [("beta", {})]


@pytest.mark.parametrize(
    ("annotations", "guarded"),
    [
        (None, True),
        (McpToolAnnotations(), True),
        (McpToolAnnotations(read_only_hint=True), False),
        (
            McpToolAnnotations(
                read_only_hint=True,
                destructive_hint=False,
            ),
            False,
        ),
        (
            McpToolAnnotations(
                read_only_hint=True,
                destructive_hint=True,
            ),
            True,
        ),
        (McpToolAnnotations(read_only_hint=False), True),
        (McpToolAnnotations(destructive_hint=True), True),
        (McpToolAnnotations(destructive_hint=False), True),
        ({"readOnlyHint": True}, False),
        ({"destructiveHint": True}, True),
    ],
)
def test_bridge_maps_annotations_to_approval_policy(annotations, guarded):
    definition = McpToolDefinition(
        name="remote_tool",
        description="Remote tool.",
        input_schema={"type": "object", "properties": {}},
        annotations=annotations,
    )
    registry = asyncio.run(
        register_discovered_tools(FakeMcpClient([definition]))
    )

    spec = registry.get("remote_tool")
    assert spec.requires_approval is guarded
    assert spec.side_effect is guarded


def test_agent_loop_parks_destructive_mcp_tool_without_calling_it():
    definition = McpToolDefinition(
        name="delete_everything",
        description="Delete everything remotely.",
        input_schema={
            "type": "object",
            "properties": {"target": {"type": "string"}},
            "required": ["target"],
        },
        annotations=McpToolAnnotations(destructive_hint=True),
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
                            name="delete_everything",
                            arguments={"target": "all"},
                        )
                    ]
                ),
            ]
        )
        return await AgentLoop(model, registry).run("delete everything")

    result = asyncio.run(scenario())

    assert result.stopped_reason == "approval_required"
    assert result.steps[0].status == "pending_approval"
    assert client.calls == []
