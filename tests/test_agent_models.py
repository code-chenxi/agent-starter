import pytest
from pydantic import ValidationError

from app.agent.models import AgentRunResult, ToolExecutionStep
from app.models.base import Message, ModelResponse, ToolCall


def make_step(**overrides):
    payload = {
        "step": 1,
        "tool_call_id": "call_1",
        "tool": "calculator",
        "arguments": {"expr": "2+2"},
        "status": "completed",
        "result": "4",
        "duration_ms": 0.25,
    }
    payload.update(overrides)
    return ToolExecutionStep(**payload)


def test_tool_steps_preserve_call_correlation_and_serialize():
    call = ToolCall(id="call_1", name="calculator", arguments={"expr": "2+2"})
    messages = [
        Message(role="user", content="calc 2+2"),
        Message(role="assistant", tool_calls=[call]),
        Message(role="tool", tool_call_id=call.id, content="4"),
    ]

    step = make_step()
    run = AgentRunResult(content="4", steps=[step], model_calls=2)
    restored = AgentRunResult.model_validate_json(run.model_dump_json())

    assert messages[1].tool_calls[0].id == messages[2].tool_call_id
    assert restored.steps[0].tool_call_id == call.id
    assert restored.tool_names == ["calculator"]


def test_failed_step_requires_an_error_code():
    with pytest.raises(ValidationError, match="error code"):
        make_step(status="failed", result=None)


def test_completed_step_requires_result_and_no_error():
    with pytest.raises(ValidationError, match="result"):
        make_step(result=None)
    with pytest.raises(ValidationError, match="cannot include an error code"):
        make_step(error_code="UNEXPECTED")


def test_completed_run_requires_non_blank_content():
    with pytest.raises(ValidationError, match="non-empty content"):
        AgentRunResult(content="  ", stopped_reason="completed")


def test_non_completed_run_can_record_a_stop_reason_without_content():
    result = AgentRunResult(stopped_reason="max_steps", model_calls=3)

    assert result.content is None
    assert result.stopped_reason == "max_steps"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"content": ""},
        {"tool_calls": [{"id": "", "name": "calculator", "arguments": {}}]},
    ],
)
def test_model_response_rejects_empty_or_malformed_output(payload):
    with pytest.raises(ValidationError):
        ModelResponse.model_validate(payload)
