import math

import pytest

from app.core.config import Settings


def test_default_settings_are_offline():
    settings = Settings.from_env({})

    assert settings.model_mode == "auto"
    assert settings.orchestrator == "manual"
    assert settings.effective_model_mode == "mock"
    assert settings.fell_back_to_mock is True


def test_real_mode_uses_key_and_normalizes_provider_settings():
    settings = Settings.from_env(
        {
            "AGENT_MODEL_MODE": "REAL",
            "AGENT_MODEL_API_KEY": "  test-placeholder  ",
            "AGENT_MODEL_BASE_URL": "https://provider.example/v1/",
            "AGENT_MODEL_NAME": "example-model",
        }
    )

    assert settings.effective_model_mode == "real"
    assert settings.fell_back_to_mock is False
    assert settings.model_base_url == "https://provider.example/v1"
    assert settings.model_name == "example-model"


def test_real_mode_without_key_falls_back_to_mock():
    settings = Settings.from_env({"AGENT_MODEL_MODE": "real"})

    assert settings.effective_model_mode == "mock"
    assert settings.fell_back_to_mock is True


def test_auto_mode_with_key_selects_real():
    settings = Settings.from_env(
        {"AGENT_MODEL_MODE": "auto", "AGENT_MODEL_API_KEY": "test-placeholder"}
    )

    assert settings.effective_model_mode == "real"


def test_orchestrator_is_case_insensitive_and_manual_by_default():
    assert Settings.from_env({}).orchestrator == "manual"
    assert (
        Settings.from_env({"AGENT_ORCHESTRATOR": " LangGraph "}).orchestrator
        == "langgraph"
    )


@pytest.mark.parametrize(
    ("env", "message"),
    [
        ({"AGENT_MODEL_MODE": "invalid"}, "model_mode"),
        ({"AGENT_MODEL_TIMEOUT_SECONDS": "0"}, "greater than zero"),
        ({"AGENT_MODEL_MAX_ATTEMPTS": "0"}, "between 1 and 5"),
        ({"AGENT_MODEL_MAX_ATTEMPTS": "6"}, "between 1 and 5"),
        ({"AGENT_MODEL_RETRY_BACKOFF_SECONDS": "-1"}, "between 0 and 10"),
        ({"AGENT_AGENT_MAX_STEPS": "0"}, "between 1 and 20"),
        ({"AGENT_AGENT_MAX_STEPS": "21"}, "between 1 and 20"),
        ({"AGENT_MAX_TOOL_CALLS_PER_TURN": "0"}, "between 1 and 32"),
        ({"AGENT_MAX_TOOL_CALLS_PER_TURN": "33"}, "between 1 and 32"),
        ({"AGENT_ORCHESTRATOR": "other"}, "orchestrator"),
    ],
)
def test_invalid_environment_values_fail_fast(env, message):
    with pytest.raises(ValueError, match=message):
        Settings.from_env(env)


def test_settings_repr_never_contains_api_key():
    settings = Settings(model_api_key="do-not-expose")

    assert "do-not-expose" not in repr(settings)
    assert "model_api_key" not in repr(settings)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"model_timeout_seconds": math.inf},
        {"model_timeout_seconds": math.nan},
        {"tool_timeout_seconds": math.nan},
        {"model_max_attempts": 2.5},
        {"max_agent_steps": True},
        {"max_tool_calls_per_turn": True},
        {"max_tool_calls_per_turn": 2.5},
        {"model_base_url": "   "},
        {"model_name": "  "},
        {"database_path": " "},
    ],
)
def test_invalid_constructor_values_fail_fast(kwargs):
    with pytest.raises(ValueError):
        Settings(**kwargs)


@pytest.mark.parametrize("raw", ["inf", "-inf", "nan"])
def test_non_finite_timeout_environment_values_fail_fast(raw):
    with pytest.raises(ValueError, match="finite"):
        Settings.from_env({"AGENT_MODEL_TIMEOUT_SECONDS": raw})


def test_health_reports_effective_mode_without_configuration_values():
    from fastapi.testclient import TestClient

    from app.main import create_app

    client = TestClient(
        create_app(
            Settings(
                model_mode="real",
                model_api_key="do-not-expose",
                model_base_url="https://provider.example/v1",
                orchestrator="langgraph",
            )
        )
    )

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["mode"] == "real"
    assert response.json()["orchestrator"] == "langgraph"
    assert "do-not-expose" not in response.text
    assert "provider.example" not in response.text
