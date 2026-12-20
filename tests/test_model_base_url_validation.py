"""model_base_url must be validated before the API key is sent.

Regression coverage for issue #249: plaintext http to a remote
host, non-http(s) schemes, embedded userinfo, a missing host, and
query/fragment shapes were all accepted in real mode.
"""

import pytest

from app.core.config import Settings
from app.models.base import ModelConfigurationError
from app.models.factory import build_model_client
from app.models.mock import MockModelClient
from app.models.openai_compat import OpenAICompatibleClient

KEY = "test-placeholder-key"

REJECTED_URLS = [
    "http://provider.example/v1",
    "http://192.168.1.10:11434/v1",
    "http://0.0.0.0:11434/v1",
    "http://localhost.evil.example/v1",
    "ftp://provider.example/v1",
    "ws://provider.example/v1",
    "https://user:pass@provider.example/v1",
    "https://user@provider.example/v1",
    "https:///v1",
    "provider.example/v1",
    "//provider.example/v1",
    "https://provider.example/v1?api_key=secret",
    "https://provider.example/v1#fragment",
    "https://provider.example:99999/v1",
    "https://provider.example:abc/v1",
    "https://pro vider.example/v1",
]

ACCEPTED_URLS = [
    "https://provider.example/v1",
    "https://provider.example:8443/v1",
    "http://localhost:11434/v1",
    "http://app.localhost:11434/v1",
    "http://127.0.0.1:11434/v1",
    "http://[::1]:11434/v1",
]


@pytest.mark.parametrize("url", REJECTED_URLS)
@pytest.mark.parametrize("mode", ["auto", "real"])
def test_settings_reject_unsafe_base_url_when_key_configured(url, mode):
    with pytest.raises(ValueError, match="model_base_url"):
        Settings(model_mode=mode, model_api_key=KEY, model_base_url=url)


@pytest.mark.parametrize("url", REJECTED_URLS)
def test_client_rejects_unsafe_base_url_on_direct_construction(url):
    with pytest.raises(ModelConfigurationError) as captured:
        OpenAICompatibleClient(
            api_key=KEY, base_url=url, model_name="example-model"
        )
    assert captured.value.code == "MODEL_CONFIGURATION_ERROR"


@pytest.mark.parametrize("url", ACCEPTED_URLS)
def test_https_and_loopback_http_are_accepted(url):
    settings = Settings(
        model_mode="real", model_api_key=KEY, model_base_url=url
    )
    assert settings.effective_model_mode == "real"
    assert settings.model_base_url == url
    client = OpenAICompatibleClient(
        api_key=KEY, base_url=url + "/", model_name="example-model"
    )
    assert client._base_url == url


def test_unsafe_url_is_tolerated_until_a_key_enters_real_mode():
    # Mock mode and the no-key fallback never send the key, so the
    # offline behavior is unchanged; adding a key is what gates it.
    mock = Settings(
        model_mode="mock",
        model_api_key=KEY,
        model_base_url="http://provider.example/v1",
    )
    assert mock.effective_model_mode == "mock"
    assert isinstance(build_model_client(mock), MockModelClient)

    no_key = Settings(
        model_mode="real", model_base_url="http://provider.example/v1"
    )
    assert no_key.effective_model_mode == "mock"
    assert isinstance(build_model_client(no_key), MockModelClient)


def test_error_messages_never_echo_key_or_url_secrets():
    url = "https://user:url-embedded-secret@provider.example/v1"
    with pytest.raises(ValueError) as settings_error:
        Settings(model_mode="real", model_api_key=KEY, model_base_url=url)
    assert KEY not in str(settings_error.value)
    assert "url-embedded-secret" not in str(settings_error.value)
    assert "provider.example" not in str(settings_error.value)

    with pytest.raises(ModelConfigurationError) as client_error:
        OpenAICompatibleClient(
            api_key=KEY, base_url=url, model_name="example-model"
        )
    assert KEY not in str(client_error.value)
    assert "url-embedded-secret" not in str(client_error.value)


def test_env_configuration_is_validated_the_same_way():
    with pytest.raises(ValueError, match="model_base_url"):
        Settings.from_env(
            {
                "AGENT_MODEL_API_KEY": KEY,
                "AGENT_MODEL_BASE_URL": "http://provider.example/v1",
            }
        )
    settings = Settings.from_env(
        {
            "AGENT_MODEL_API_KEY": KEY,
            "AGENT_MODEL_BASE_URL": "http://127.0.0.1:11434/v1/",
        }
    )
    assert settings.model_base_url == "http://127.0.0.1:11434/v1"
