from fastapi.testclient import TestClient
import pytest

from app.core.config import Settings
from app.main import create_app
from app.models.base import (
    Message,
    ModelClient,
    ModelTimeoutError,
    ModelUsage,
    ToolSchema,
)
from app.observability.tracing import (
    CostEstimate,
    CostPolicy,
    TaskTrace,
    TraceEvent,
    calculate_estimated_cost,
)


class SecretTimeoutModel(ModelClient):
    mode = "mock"

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ):
        del messages, tools
        raise ModelTimeoutError("private upstream body secret-token")


def test_cost_estimate_uses_configurable_per_million_prices():
    usage = ModelUsage(prompt_tokens=1_000_000, completion_tokens=500_000)

    assert (
        calculate_estimated_cost(
            usage,
            CostPolicy(
                prompt_per_million=0.50,
                completion_per_million=1.50,
            ),
        )
        == 1.25
    )


@pytest.mark.parametrize(
    "value",
    ["-0.1", "nan", "inf"],
)
def test_pricing_environment_rejects_invalid_values(value):
    with pytest.raises(ValueError, match="finite non-negative"):
        Settings.from_env({"AGENT_PROMPT_COST_PER_MILLION": value})
    with pytest.raises(ValueError, match="finite non-negative"):
        Settings.from_env({"AGENT_COMPLETION_COST_PER_MILLION": value})


def test_successful_task_trace_includes_lifecycle_tools_usage_and_cost(tmp_path):
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "trace-success.db"),
            prompt_cost_per_million=2.0,
            completion_cost_per_million=4.0,
        )
    )

    with TestClient(application) as client:
        run = client.post(
            "/agent",
            headers={"X-Request-ID": "trace-success-request"},
            json={"text": "calc 6*7"},
        ).json()
        response = client.get(f"/tasks/{run['task_id']}/trace")

    assert response.status_code == 200
    trace = response.json()
    assert trace["request_id"] == "trace-success-request"
    assert trace["status"] == "completed"
    assert trace["failure_class"] == "none"
    assert trace["model_calls"] == 2
    assert trace["usage"]["total_tokens"] > 0
    assert trace["cost"]["prompt_per_million"] == 2.0
    assert trace["cost"]["completion_per_million"] == 4.0
    assert trace["cost"]["estimated_cost_usd"] > 0
    assert [event["name"] for event in trace["events"]] == [
        "task.created",
        "execution.started",
        "model.call",
        "model.call",
        "tool.calculator",
        "task.completed",
    ]
    tool_event = next(
        event for event in trace["events"] if event["name"] == "tool.calculator"
    )
    assert tool_event["status"] == "completed"
    assert tool_event["details"] == {
        "argument_keys": ["expr"],
        "result_present": True,
    }


def test_approval_pause_trace_is_derived_from_awaiting_task(tmp_path):
    application = create_app(
        Settings(
            model_mode="mock",
            database_path=str(tmp_path / "trace-approval.db"),
        )
    )

    with TestClient(application) as client:
        run = client.post(
            "/agent",
            json={"text": "delete record-trace"},
        ).json()
        trace = client.get(f"/tasks/{run['task_id']}/trace").json()

    assert trace["status"] == "awaiting_approval"
    assert trace["failure_class"] == "approval_required"
    assert trace["events"][-1]["name"] == "approval.requested"
    assert trace["events"][-1]["status"] == "awaiting_approval"


def test_failed_task_trace_survives_restart_without_private_error_text(tmp_path):
    database = str(tmp_path / "trace-restart.db")
    settings = Settings(model_mode="mock", database_path=database)

    with TestClient(create_app(settings, model_client=SecretTimeoutModel())) as first:
        response = first.post(
            "/agent",
            headers={"X-Request-ID": "trace-failed-request"},
            json={"text": "timeout"},
        )
        conversation = first.get("/conversations").json()[0]
        detail = first.get(f"/conversations/{conversation['id']}").json()
        task_id = detail["tasks"][0]["id"]

    with TestClient(create_app(settings)) as restarted:
        trace_response = restarted.get(f"/tasks/{task_id}/trace")

    assert response.status_code == 504
    assert trace_response.status_code == 200
    trace = trace_response.json()
    assert trace["status"] == "failed"
    assert trace["failure_class"] == "model_timeout"
    assert trace["failure_code"] == "MODEL_TIMEOUT"
    assert trace["request_id"] == "trace-failed-request"
    assert trace["events"][-1]["name"] == "task.failed"
    assert "secret-token" not in trace_response.text


def test_missing_task_trace_uses_uniform_404(tmp_path):
    with TestClient(
        create_app(
            Settings(
                model_mode="mock",
                database_path=str(tmp_path / "trace-missing.db"),
            )
        )
    ) as client:
        response = client.get(
            "/tasks/missing/trace",
            headers={"X-Request-ID": "missing-trace-request"},
        )

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "TASK_NOT_FOUND",
            "message": "任务不存在",
            "request_id": "missing-trace-request",
        }
    }


def test_cost_estimate_overflow_raises_instead_of_returning_inf():
    # Finite pricing can still overflow the float range; the
    # estimate must fail loudly, not render as JSON Infinity.
    with pytest.raises(ValueError, match="finite float range"):
        calculate_estimated_cost(
            ModelUsage(prompt_tokens=1_000_000_000),
            CostPolicy(prompt_per_million=1e308, completion_per_million=0),
        )
    with pytest.raises(ValueError, match="finite float range"):
        calculate_estimated_cost(
            ModelUsage(completion_tokens=1_000_000_000),
            CostPolicy(prompt_per_million=0, completion_per_million=1e308),
        )


def test_cost_estimate_huge_token_count_is_classified_not_overflow_error():
    with pytest.raises(ValueError, match="finite float range"):
        calculate_estimated_cost(
            ModelUsage(prompt_tokens=10**400),
            CostPolicy(prompt_per_million=1.0, completion_per_million=0),
        )
    # A zero rate makes the true cost exactly zero, however
    # large the stored token count is.
    assert (
        calculate_estimated_cost(
            ModelUsage(prompt_tokens=10**400, completion_tokens=10**400),
            CostPolicy(prompt_per_million=0, completion_per_million=0),
        )
        == 0.0
    )


def test_cost_estimate_finite_huge_cost_survives_intermediate_scaling():
    # 10 tokens at 1e308 per million costs a finite 1e303; the
    # unscaled product 10 * 1e308 overflowed to inf first.
    assert calculate_estimated_cost(
        ModelUsage(prompt_tokens=10),
        CostPolicy(prompt_per_million=1e308, completion_per_million=0),
    ) == pytest.approx(1e303)


@pytest.mark.parametrize("value", [float("inf"), float("-inf"), float("nan")])
def test_trace_models_reject_non_finite_floats(value):
    with pytest.raises(ValueError):
        CostEstimate(
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0,
            prompt_per_million=value,
            completion_per_million=0,
            estimated_cost_usd=0,
        )
    with pytest.raises(ValueError):
        CostEstimate(
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0,
            prompt_per_million=0,
            completion_per_million=0,
            estimated_cost_usd=value,
        )
    with pytest.raises(ValueError):
        TraceEvent(
            kind="tool",
            name="tool.calculator",
            status="completed",
            duration_ms=value,
        )
    with pytest.raises(ValueError):
        TaskTrace.model_validate(
            {
                "task_id": "task-1",
                "conversation_id": "conversation-1",
                "request_id": "request-1",
                "status": "completed",
                "failure_class": "none",
                "created_at": "2026-12-20T00:00:00Z",
                "total_duration_ms": value,
                "model_calls": 0,
                "usage": {},
                "cost": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "prompt_per_million": 0,
                    "completion_per_million": 0,
                    "estimated_cost_usd": 0,
                },
                "events": [],
            }
        )
