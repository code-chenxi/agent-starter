import asyncio
import gzip
import json

import httpx
import pytest

from app.core.errors import model_error_spec
from app.models.base import (
    Message,
    ModelConfigurationError,
    ModelProviderError,
    ModelResponseError,
    ModelResponseTooLargeError,
    ModelTimeoutError,
    ModelTransientError,
)
from app.models.openai_compat import (
    MAX_PROVIDER_RESPONSE_BYTES,
    OpenAICompatibleClient,
)

LIMIT = 2048


def run(coroutine):
    return asyncio.run(coroutine)


def completion_body(content="hello"):
    return json.dumps(
        {
            "choices": [
                {
                    "message": {"role": "assistant", "content": content},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 3,
                "completion_tokens": 2,
                "total_tokens": 5,
            },
        }
    ).encode()


def generate(handler, **client_kwargs):
    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as http_client:
            client = OpenAICompatibleClient(
                api_key="test-placeholder",
                base_url="https://provider.example/v1",
                model_name="example-model",
                max_response_bytes=LIMIT,
                http_client=http_client,
                **client_kwargs,
            )
            return await client.generate(
                [Message(role="user", content="hello")]
            )

    return run(exercise())


class CountingStream(httpx.AsyncByteStream):
    """Yield fixed chunks, remembering how many were consumed."""

    def __init__(self, chunks):
        self.chunks = chunks
        self.yielded = 0
        self.closed = False

    async def __aiter__(self):
        for chunk in self.chunks:
            self.yielded += 1
            yield chunk

    async def aclose(self):
        self.closed = True


def test_default_limit_is_four_mebibytes():
    assert MAX_PROVIDER_RESPONSE_BYTES == 4 * 1024 * 1024


def test_oversized_success_body_is_rejected_with_distinct_code():
    marker = "oversized-marker"
    body = completion_body(marker + "x" * LIMIT)

    def handler(request):
        return httpx.Response(200, content=body)

    with pytest.raises(ModelResponseTooLargeError) as captured:
        generate(handler)
    assert captured.value.code == "MODEL_RESPONSE_TOO_LARGE"
    assert captured.value.retryable is False
    assert marker not in str(captured.value)
    assert model_error_spec(captured.value).code == "MODEL_RESPONSE_TOO_LARGE"
    assert model_error_spec(captured.value).status_code == 502


def test_oversized_body_is_not_retried():
    calls = 0

    def handler(request):
        nonlocal calls
        calls += 1
        return httpx.Response(200, content=completion_body("x" * LIMIT))

    with pytest.raises(ModelResponseTooLargeError):
        generate(handler, max_attempts=3)
    assert calls == 1


def test_streaming_read_stops_once_limit_is_exceeded():
    stream = CountingStream([b"x" * 512] * 100)

    def handler(request):
        return httpx.Response(200, stream=stream)

    with pytest.raises(ModelResponseTooLargeError):
        generate(handler)
    # 4 chunks fill the 2048-byte limit; the 5th crosses it and
    # reading stops instead of draining all 100 chunks.
    assert stream.yielded == 5
    assert stream.closed is True


def test_declared_content_length_over_limit_rejected_before_reading():
    stream = CountingStream([completion_body()])

    def handler(request):
        return httpx.Response(
            200,
            stream=stream,
            headers={"content-length": str(LIMIT + 1)},
        )

    with pytest.raises(ModelResponseTooLargeError):
        generate(handler)
    assert stream.yielded == 0


def test_body_exactly_at_limit_is_accepted():
    empty = completion_body("")
    body = completion_body("x" * (LIMIT - len(empty)))
    assert len(body) == LIMIT

    def handler(request):
        return httpx.Response(200, content=body)

    response = generate(handler)
    assert response.content == "x" * (LIMIT - len(empty))
    assert response.usage.total_tokens == 5


def test_normal_and_multi_chunk_responses_are_unaffected():
    body = completion_body("hello world")
    stream = CountingStream(
        [body[index : index + 7] for index in range(0, len(body), 7)]
    )

    def handler(request):
        return httpx.Response(200, stream=stream)

    response = generate(handler)
    assert response.content == "hello world"
    assert response.finish_reason == "stop"


def test_compressed_body_is_bounded_by_expanded_size():
    body = completion_body("x" * (LIMIT * 4))
    compressed = gzip.compress(body)
    assert len(compressed) < LIMIT < len(body)

    def handler(request):
        return httpx.Response(
            200,
            content=compressed,
            headers={"content-encoding": "gzip"},
        )

    with pytest.raises(ModelResponseTooLargeError):
        generate(handler)


@pytest.mark.parametrize(
    ("status", "error_type"),
    [(503, ModelTransientError), (401, ModelProviderError)],
)
def test_oversized_error_body_is_classified_by_status_not_read(
    status, error_type
):
    stream = CountingStream([b"x" * 512] * 100)

    def handler(request):
        return httpx.Response(status, stream=stream)

    with pytest.raises(error_type, match=str(status)):
        generate(handler)
    assert stream.yielded == 0


def test_invalid_json_under_limit_keeps_invalid_code():
    def handler(request):
        return httpx.Response(200, content=b"not json")

    with pytest.raises(ModelResponseError) as captured:
        generate(handler)
    assert not isinstance(captured.value, ModelResponseTooLargeError)
    assert captured.value.code == "MODEL_OUTPUT_INVALID"


def test_timeout_during_body_read_keeps_timeout_code():
    class SlowStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield b'{"choices":'
            raise httpx.ReadTimeout("timed out")

    def handler(request):
        return httpx.Response(200, stream=SlowStream())

    with pytest.raises(ModelTimeoutError):
        generate(handler)


@pytest.mark.parametrize("value", [0, 1023, 64 * 1024 * 1024 + 1, True, "2048"])
def test_invalid_max_response_bytes_is_configuration_error(value):
    with pytest.raises(ModelConfigurationError):
        OpenAICompatibleClient(
            api_key="test-placeholder",
            base_url="https://provider.example/v1",
            model_name="example-model",
            max_response_bytes=value,
        )
