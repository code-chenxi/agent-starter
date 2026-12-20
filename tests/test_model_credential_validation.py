import pytest

from app.core.config import Settings
from app.models.base import ModelConfigurationError
from app.models.openai_compat import OpenAICompatibleClient

SECRET_MARKER = "s3cr3t-marker"
CONTROL_CHARS = ["\n", "\r", "\r\n", "\t", "\x00", "\x1b", "\x7f", "\x85"]


def build_client(**overrides):
    values = {
        "api_key": "test-placeholder",
        "base_url": "https://provider.example/v1",
        "model_name": "example-model",
    }
    values.update(overrides)
    return OpenAICompatibleClient(**values)


@pytest.mark.parametrize("control", CONTROL_CHARS)
def test_settings_rejects_control_characters_in_api_key(control):
    with pytest.raises(ValueError, match="control characters") as captured:
        Settings(model_api_key=f"ab{control}{SECRET_MARKER}")
    assert SECRET_MARKER not in str(captured.value)


@pytest.mark.parametrize("control", CONTROL_CHARS)
def test_settings_rejects_control_characters_in_model_name(control):
    with pytest.raises(ValueError, match="control characters") as captured:
        Settings(model_name=f"mo{control}del-{SECRET_MARKER}")
    assert SECRET_MARKER not in str(captured.value)


@pytest.mark.parametrize("control", CONTROL_CHARS)
def test_client_rejects_control_characters_in_api_key(control):
    with pytest.raises(
        ModelConfigurationError, match="control characters"
    ) as captured:
        build_client(api_key=f"ab{control}{SECRET_MARKER}")
    assert SECRET_MARKER not in str(captured.value)
    assert captured.value.code == "MODEL_CONFIGURATION_ERROR"


@pytest.mark.parametrize("control", CONTROL_CHARS)
def test_client_rejects_control_characters_in_model_name(control):
    with pytest.raises(
        ModelConfigurationError, match="control characters"
    ) as captured:
        build_client(model_name=f"mo{control}del-{SECRET_MARKER}")
    assert SECRET_MARKER not in str(captured.value)


def test_settings_from_env_rejects_control_characters():
    with pytest.raises(ValueError, match="control characters"):
        Settings.from_env(
            {"AGENT_MODEL_API_KEY": f"ab\n{SECRET_MARKER}"}
        )
    with pytest.raises(ValueError, match="control characters"):
        Settings.from_env({"AGENT_MODEL_NAME": "mo\ndel"})


def test_bad_key_is_rejected_even_in_mock_mode():
    with pytest.raises(ValueError, match="control characters"):
        Settings(model_mode="mock", model_api_key="ab\ncd")
    with pytest.raises(ValueError, match="control characters"):
        Settings(model_mode="mock", model_name="mo\tdel")


def test_surrounding_whitespace_is_stripped_consistently():
    settings = Settings(
        model_api_key="  test-placeholder\n",
        model_name="  example-model  ",
    )
    assert settings.model_api_key == "test-placeholder"
    assert settings.model_name == "example-model"

    client = build_client(
        api_key="  test-placeholder\n",
        model_name="  example-model  ",
    )
    assert client._api_key == "test-placeholder"
    assert client._model_name == "example-model"


def test_blank_key_still_means_no_key_in_settings():
    settings = Settings(model_api_key="  \n ")
    assert settings.model_api_key is None
    assert settings.effective_model_mode == "mock"


@pytest.mark.parametrize(
    "overrides",
    [{"api_key": "  "}, {"api_key": ""}, {"model_name": " \n "}],
)
def test_client_rejects_blank_key_or_model_name(overrides):
    with pytest.raises(ModelConfigurationError, match="must not be blank"):
        build_client(**overrides)


def test_normal_keys_and_model_names_are_accepted():
    settings = Settings(
        model_api_key="sk-abc_DEF.123~xyz",
        model_name="provider/model:v2.1-flash-1214",
    )
    assert settings.model_api_key == "sk-abc_DEF.123~xyz"
    assert settings.model_name == "provider/model:v2.1-flash-1214"

    client = build_client(
        api_key="sk-abc_DEF.123~xyz",
        model_name="provider/model:v2.1-flash-1214",
    )
    assert client._model_name == "provider/model:v2.1-flash-1214"
