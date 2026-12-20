"""Tool list endpoint: discovery without handler internals.

``GET /tools`` lists every registered tool sorted by name with
its description, parameter-schema summary, and
approval/side-effect flags.  MCP-bridged tools are ordinary
registry entries and appear with the flags they were registered
with.  The handler callable, argument-model class name (schema
``title``/``$defs`` names), argument defaults, and timeout
configuration never appear.
"""

import asyncio
import json

from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

from app.core.config import Settings
from app.main import create_app
from app.mcp.bridge import register_discovered_tools
from app.mcp.client import (
    McpToolAnnotations,
    McpToolDefinition,
    McpToolResult,
)
from app.tools.registry import (
    ToolRegistry,
    ToolSpec,
    build_default_registry,
    summarize_parameters_schema,
)

API_TOKEN = "tool-list-test-token"


def make_app(tmp_path, *, tool_registry=None, **settings_overrides):
    return create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "agent.db"),
            **settings_overrides,
        ),
        tool_registry=tool_registry,
    )


def test_default_tools_listed_sorted_with_flags_and_schemas(tmp_path):
    with TestClient(make_app(tmp_path)) as client:
        response = client.get("/tools")

    assert response.status_code == 200
    payload = response.json()
    assert payload["tools_total"] == 5
    tools = {tool["name"]: tool for tool in payload["tools"]}
    assert [tool["name"] for tool in payload["tools"]] == [
        "calculator",
        "convert_units",
        "delete_record",
        "make_todo",
        "word_count",
    ]
    for name, tool in tools.items():
        assert set(tool) == {
            "name",
            "description",
            "parameters",
            "requires_approval",
            "side_effect",
        }
        assert tool["description"]
        assert tool["parameters"]["type"] == "object"
        assert tool["parameters"]["additionalProperties"] is False
        if name == "delete_record":
            assert tool["requires_approval"] is True
            assert tool["side_effect"] is True
        else:
            assert tool["requires_approval"] is False
            assert tool["side_effect"] is False

    calculator = tools["calculator"]["parameters"]
    assert calculator["required"] == ["expr"]
    assert calculator["properties"]["expr"] == {
        "type": "string",
        "minLength": 1,
        "maxLength": 200,
    }
    convert = tools["convert_units"]["parameters"]
    assert convert["required"] == ["value", "from_unit", "to_unit"]
    assert convert["properties"]["value"]["type"] == "number"
    assert convert["properties"]["from_unit"]["enum"] == [
        "km",
        "m",
        "cm",
        "kg",
        "g",
        "c",
        "f",
    ]
    delete = tools["delete_record"]["parameters"]
    assert delete["properties"]["record_id"]["pattern"] == (
        "^[A-Za-z0-9._-]+$"
    )


def test_empty_registry_lists_no_tools(tmp_path):
    with TestClient(
        make_app(tmp_path, tool_registry=ToolRegistry())
    ) as client:
        response = client.get("/tools")

    assert response.status_code == 200
    assert response.json() == {"tools": [], "tools_total": 0}


class SecretNestedArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token_hint: str = Field(default="do-not-echo-this-default")


class SecretToolArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nested: SecretNestedArguments
    count: int = Field(default=7, ge=0, le=10)


def test_summary_never_leaks_handler_or_model_internals(tmp_path):
    def secret_handler_xyz(nested, count):
        return "ok"

    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="custom_tool",
            description="Custom tool.",
            arguments_model=SecretToolArguments,
            handler=secret_handler_xyz,
            requires_approval=True,
            side_effect=True,
            timeout_seconds=7.5,
        )
    )
    with TestClient(
        make_app(tmp_path, tool_registry=registry)
    ) as client:
        response = client.get("/tools")

    assert response.status_code == 200
    text = response.text
    for leaked in (
        "secret_handler_xyz",
        "SecretToolArguments",
        "SecretNestedArguments",
        "do-not-echo-this-default",
        "handler",
        "timeout",
        "title",
        "default",
        "7.5",
    ):
        assert leaked not in text
    (tool,) = response.json()["tools"]
    assert tool["requires_approval"] is True
    assert tool["side_effect"] is True
    parameters = tool["parameters"]
    assert parameters["required"] == ["nested"]
    # The nested model survives as a renamed definition the
    # $ref still resolves to, without its class name.
    (definition_name, definition), = parameters["$defs"].items()
    assert definition_name == "definition_0"
    assert definition["properties"]["token_hint"] == {"type": "string"}
    assert parameters["properties"]["nested"] == {
        "$ref": "#/$defs/definition_0"
    }
    assert parameters["properties"]["count"] == {
        "type": "integer",
        "minimum": 0,
        "maximum": 10,
    }


class FakeMcpClient:
    def __init__(self, definitions):
        self.definitions = definitions

    async def list_tools(self):
        return self.definitions

    async def call_tool(self, name, arguments):
        return McpToolResult(tool_name=name, text="ok")


def test_mcp_bridged_tools_listed_with_registered_flags(tmp_path):
    definitions = [
        McpToolDefinition(
            name="search",
            description="Search the remote index.",
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search text.",
                    },
                    "filter": {
                        "type": "object",
                        "properties": {
                            "tag": {"type": "string"},
                        },
                        "required": ["tag"],
                    },
                    "limit": {"type": "integer", "default": 5},
                },
                "required": ["query"],
            },
            annotations=McpToolAnnotations(read_only_hint=True),
        ),
        McpToolDefinition(
            name="wipe",
            description="Wipe remote state.",
            input_schema={"type": "object", "properties": {}},
            annotations=None,
        ),
    ]
    registry = asyncio.run(
        register_discovered_tools(
            FakeMcpClient(definitions),
            build_default_registry(),
            prefix="mcp_",
        )
    )
    with TestClient(
        make_app(tmp_path, tool_registry=registry)
    ) as client:
        response = client.get("/tools")

    assert response.status_code == 200
    payload = response.json()
    assert payload["tools_total"] == 7
    tools = {tool["name"]: tool for tool in payload["tools"]}
    assert "calculator" in tools
    search = tools["mcp_search"]
    assert search["description"] == "Search the remote index."
    assert search["requires_approval"] is False
    assert search["side_effect"] is False
    assert search["parameters"]["required"] == ["query"]
    assert search["parameters"]["properties"]["query"] == {
        "type": "string",
        "description": "Search text.",
    }
    # Nested object parameter: renamed definition, no generated
    # model class name, optional so wrapped in anyOf with null.
    assert "Arguments" not in json.dumps(search)
    (definition,) = search["parameters"]["$defs"].values()
    assert definition["required"] == ["tag"]
    assert definition["properties"]["tag"] == {"type": "string"}
    wipe = tools["mcp_wipe"]
    assert wipe["requires_approval"] is True
    assert wipe["side_effect"] is True
    assert wipe["parameters"]["properties"] == {}


def test_tools_requires_token_when_configured(tmp_path):
    with TestClient(
        make_app(tmp_path, api_token=API_TOKEN)
    ) as client:
        unauthenticated = client.get("/tools")
        wrong = client.get(
            "/tools", headers={"Authorization": "Bearer wrong"}
        )
        authenticated = client.get(
            "/tools",
            headers={"Authorization": f"Bearer {API_TOKEN}"},
        )
        health = client.get("/health")

    assert unauthenticated.status_code == 401
    assert unauthenticated.json()["error"]["code"] == "UNAUTHORIZED"
    assert wrong.status_code == 401
    assert authenticated.status_code == 200
    assert authenticated.json()["tools_total"] == 5
    assert health.status_code == 200


def test_tools_counts_toward_rate_limit(tmp_path):
    with TestClient(
        make_app(tmp_path, rate_limit_per_minute=1)
    ) as client:
        first = client.get("/tools")
        second = client.get("/tools")
        health = client.get("/health")

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "RATE_LIMITED"
    assert health.status_code == 200


def test_summarize_schema_drops_unknown_refs_and_titles():
    summary = summarize_parameters_schema(
        {
            "title": "InternalArguments",
            "type": "object",
            "properties": {
                "known": {"$ref": "#/$defs/InternalNested"},
                "unknown": {"$ref": "#/$defs/Elsewhere"},
                "choice": {"enum": [{"nested": "value"}, "plain"]},
            },
            "$defs": {
                "InternalNested": {
                    "title": "InternalNested",
                    "type": "object",
                    "properties": {"x": {"type": "string"}},
                }
            },
        }
    )

    assert "Internal" not in json.dumps(summary)
    assert summary["properties"]["known"] == {
        "$ref": "#/$defs/definition_0"
    }
    assert summary["properties"]["unknown"] == {}
    # Enum values are call contract and pass through verbatim,
    # even when they are objects.
    assert summary["properties"]["choice"]["enum"] == [
        {"nested": "value"},
        "plain",
    ]
    assert summary["$defs"]["definition_0"]["properties"] == {
        "x": {"type": "string"}
    }
