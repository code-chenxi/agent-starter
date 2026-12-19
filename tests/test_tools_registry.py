import asyncio

import pytest

from app.agent.loop import AgentLoop
from app.models.base import Message, ToolSchema
from app.models.mock import MockModelClient
from app.models.openai_compat import OpenAICompatibleClient
from app.tools.registry import (
    ToolArgumentsError,
    ToolExecutionError,
    ToolNotFoundError,
    ToolRegistry,
    ToolSpec,
    TodoArguments,
    build_default_registry,
)


def test_registry_exposes_json_schema_compatible_tool_definitions():
    registry = build_default_registry()

    assert registry.names() == [
        "calculator",
        "convert_units",
        "delete_record",
        "make_todo",
        "word_count",
    ]
    schemas = {schema.name: schema for schema in registry.schemas()}
    assert all(isinstance(schema, ToolSchema) for schema in schemas.values())
    assert schemas["calculator"].parameters["required"] == ["expr"]
    assert schemas["calculator"].parameters["additionalProperties"] is False
    assert schemas["make_todo"].parameters["properties"]["text"]["maxLength"] == 500
    assert "arithmetic" in schemas["calculator"].description
    assert schemas["delete_record"].name == "delete_record"


def test_high_risk_tool_is_marked_for_approval():
    registry = build_default_registry()

    assert registry.get("delete_record").requires_approval is True
    assert registry.get("calculator").requires_approval is False


def test_registry_executes_valid_typed_arguments():
    registry = build_default_registry()

    assert registry.execute("calculator", {"expr": " 12*8+5 "}) == "101"
    assert '"task": "开会"' in registry.execute("make_todo", {"text": "开会"})


def test_registry_awaits_async_handlers_while_keeping_sync_handlers():
    async def echo(text: str) -> str:
        await asyncio.sleep(0)
        return f"async:{text}"

    registry = ToolRegistry()
    registry.register(
        ToolSpec(
            name="async_echo",
            description="Async test tool.",
            arguments_model=TodoArguments,
            handler=echo,
        )
    )

    assert asyncio.run(
        registry.execute_async("async_echo", {"text": "hello"})
    ) == "async:hello"
    with pytest.raises(ToolExecutionError, match="async execution"):
        registry.execute("async_echo", {"text": "hello"})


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


def test_word_count_supports_english_and_chinese_text():
    registry = build_default_registry()

    english = registry.execute("word_count", {"text": "hello fast agent"})
    chinese = registry.execute("word_count", {"text": "你好 agent"})

    assert '"words":3' in english
    assert '"characters":16' in english
    assert '"words":3' in chinese
    assert '"characters":8' in chinese


@pytest.mark.parametrize(
    ("arguments", "expected"),
    [
        (
            {"value": 2, "from_unit": "km", "to_unit": "m"},
            "2 km = 2000 m",
        ),
        (
            {"value": 1500, "from_unit": "g", "to_unit": "kg"},
            "1500 g = 1.5 kg",
        ),
        (
            {"value": 100, "from_unit": "c", "to_unit": "f"},
            "100 c = 212 f",
        ),
    ],
)
def test_convert_units_handles_supported_families(arguments, expected):
    assert build_default_registry().execute("convert_units", arguments) == expected


@pytest.mark.parametrize(
    "arguments",
    [
        {"value": True, "from_unit": "km", "to_unit": "m"},
        {"value": 1, "from_unit": "km", "to_unit": "kg"},
        {"value": 1, "from_unit": "m", "to_unit": "m", "extra": 1},
        {"value": float("inf"), "from_unit": "m", "to_unit": "m"},
    ],
)
def test_convert_units_rejects_invalid_values_and_families(arguments):
    with pytest.raises(ToolArgumentsError, match="invalid arguments"):
        build_default_registry().execute("convert_units", arguments)


def test_expanded_mock_commands_execute_tools():
    loop = AgentLoop(
        MockModelClient(),
        build_default_registry(),
    )

    counted = asyncio.run(loop.run("wordcount one two three"))
    converted = asyncio.run(loop.run("convert 2 km m"))

    assert '"words":3' in (counted.content or "")
    assert converted.content == "2 km = 2000 m"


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
