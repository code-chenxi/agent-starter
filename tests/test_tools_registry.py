import pytest

from app.models.base import Message, ToolSchema
from app.models.openai_compat import OpenAICompatibleClient
from app.tools.registry import (
    ToolArgumentsError,
    ToolNotFoundError,
    build_default_registry,
)


def test_registry_exposes_json_schema_compatible_tool_definitions():
    registry = build_default_registry()

    assert registry.names() == ["calculator", "make_todo"]
    schemas = {schema.name: schema for schema in registry.schemas()}
    assert all(isinstance(schema, ToolSchema) for schema in schemas.values())
    assert schemas["calculator"].parameters["required"] == ["expr"]
    assert schemas["calculator"].parameters["additionalProperties"] is False
    assert schemas["make_todo"].parameters["properties"]["text"]["maxLength"] == 500
    assert "arithmetic" in schemas["calculator"].description


def test_registry_executes_valid_typed_arguments():
    registry = build_default_registry()

    assert registry.execute("calculator", {"expr": " 12*8+5 "}) == "101"
    assert '"task": "开会"' in registry.execute("make_todo", {"text": "开会"})


@pytest.mark.parametrize(
    ("name", "arguments"),
    [
        ("calculator", {}),
        ("calculator", {"expr": "   "}),
        ("calculator", {"expr": 1}),
        ("calculator", {"expr": "1+1", "extra": True}),
        ("make_todo", {"text": ""}),
    ],
)
def test_registry_rejects_missing_or_invalid_arguments(name, arguments):
    with pytest.raises(ToolArgumentsError):
        build_default_registry().execute(name, arguments)


def test_registry_rejects_unknown_tools():
    with pytest.raises(ToolNotFoundError, match="nope"):
        build_default_registry().execute("nope", {})


def test_model_message_requires_content_or_tool_call():
    with pytest.raises(ValueError, match="content or tool calls"):
        Message(role="assistant")


@pytest.mark.parametrize(
    "tool_calls",
    [
        [{"id": "", "name": "calculator", "arguments": {}}],
        [{"id": "call_1", "name": "", "arguments": {}}],
        [{"id": "call_1", "name": "calculator", "arguments": ["not", "object"]}],
    ],
)
def test_malformed_tool_call_requests_are_rejected(tool_calls):
    payload = {"choices": [{"message": {"content": None, "tool_calls": tool_calls}}]}

    with pytest.raises(Exception, match="validation|object|function|JSON"):
        OpenAICompatibleClient._parse_response(payload)


def test_invalid_usage_values_become_stable_response_errors():
    payload = {
        "choices": [{"message": {"content": "ok"}}],
        "usage": {"prompt_tokens": -1, "completion_tokens": 0},
    }

    with pytest.raises(Exception, match="model response validation failed"):
        OpenAICompatibleClient._parse_response(payload)
