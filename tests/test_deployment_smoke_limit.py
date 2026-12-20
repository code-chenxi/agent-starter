import asyncio
import gzip
import json

import httpx

from app.deployment.checks import MAX_SMOKE_RESPONSE_BYTES, smoke_deployment

HEALTH_OK = {"status": "ok", "mode": "mock", "tools": ["calculator"]}


class CountingStream(httpx.AsyncByteStream):
    """Byte stream that records how many chunks were consumed."""

    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = chunks
        self.yielded = 0

    async def __aiter__(self):
        for chunk in self._chunks:
            self.yielded += 1
            yield chunk

    async def aclose(self) -> None:
        pass


def chunked(body: bytes, size: int = 8192) -> list[bytes]:
    return [body[index : index + size] for index in range(0, len(body), size)]


def padded_health_body(total_bytes: int) -> bytes:
    skeleton = json.dumps({**HEALTH_OK, "pad": ""}).encode()
    padding = total_bytes - len(skeleton)
    assert padding >= 0
    return json.dumps({**HEALTH_OK, "pad": "x" * padding}).encode()


def run_smoke(handler):
    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as client:
            return await smoke_deployment(
                "http://127.0.0.1:8000",
                http_client=client,
                timeout_seconds=1,
            )

    return asyncio.run(exercise())


def test_oversized_health_body_fails_and_stops_reading_early():
    body = padded_health_body(MAX_SMOKE_RESPONSE_BYTES * 4)
    stream = CountingStream(chunked(body))
    requests = []

    def handler(request):
        requests.append(request.url.path)
        return httpx.Response(
            200,
            stream=stream,
            headers={"content-type": "application/json"},
        )

    report = run_smoke(handler)

    assert report.passed is False
    assert report.health_ok is False
    assert report.agent_ok is False
    assert requests == ["/health"]
    assert str(MAX_SMOKE_RESPONSE_BYTES) in report.checks[0].detail
    # Reading stopped at the cap instead of draining the whole body.
    assert stream.yielded < len(chunked(body))


def test_health_body_exactly_at_limit_still_passes():
    body = padded_health_body(MAX_SMOKE_RESPONSE_BYTES)
    assert len(body) == MAX_SMOKE_RESPONSE_BYTES

    def handler(request):
        if request.url.path == "/health":
            return httpx.Response(
                200,
                content=body,
                headers={"content-type": "application/json"},
            )
        return httpx.Response(200, json={"result": "42"})

    report = run_smoke(handler)

    assert report.passed is True
    assert report.mode == "mock"


def test_gzip_expanded_health_body_is_bounded_by_decoded_size():
    body = padded_health_body(MAX_SMOKE_RESPONSE_BYTES * 4)
    compressed = gzip.compress(body)
    assert len(compressed) < MAX_SMOKE_RESPONSE_BYTES

    def handler(request):
        return httpx.Response(
            200,
            content=compressed,
            headers={
                "content-type": "application/json",
                "content-encoding": "gzip",
            },
        )

    report = run_smoke(handler)

    assert report.health_ok is False
    assert str(MAX_SMOKE_RESPONSE_BYTES) in report.checks[0].detail


def test_oversized_agent_body_fails_without_echoing_content():
    marker = "private-agent-padding"
    agent_body = json.dumps(
        {"result": "42", "pad": marker * 10000}
    ).encode()
    assert len(agent_body) > MAX_SMOKE_RESPONSE_BYTES

    def handler(request):
        if request.url.path == "/health":
            return httpx.Response(200, json=HEALTH_OK)
        return httpx.Response(
            200,
            content=agent_body,
            headers={"content-type": "application/json"},
        )

    report = run_smoke(handler)

    assert report.health_ok is True
    assert report.agent_ok is False
    assert report.result is None
    assert str(MAX_SMOKE_RESPONSE_BYTES) in report.checks[1].detail
    assert marker not in report.model_dump_json()


def test_non_200_health_body_is_not_consumed():
    stream = CountingStream(chunked(b"x" * (MAX_SMOKE_RESPONSE_BYTES * 4)))

    def handler(request):
        return httpx.Response(503, stream=stream)

    report = run_smoke(handler)

    assert report.passed is False
    assert report.health_ok is False
    assert stream.yielded == 0


def test_deeply_nested_health_body_is_a_structured_failure():
    body = ("[" * 30000 + "]" * 30000).encode()
    assert len(body) < MAX_SMOKE_RESPONSE_BYTES

    def handler(request):
        return httpx.Response(
            200,
            content=body,
            headers={"content-type": "application/json"},
        )

    report = run_smoke(handler)

    assert report.passed is False
    assert report.health_ok is False
