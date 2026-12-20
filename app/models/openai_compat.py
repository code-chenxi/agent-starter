"""Async OpenAI-compatible chat-completions client."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
import logging
import math
from typing import Any

import httpx
from pydantic import ValidationError

from app.core.config import (
    validate_model_api_key,
    validate_model_base_url,
    validate_model_max_attempts,
    validate_model_name,
    validate_model_retry_backoff_seconds,
    validate_model_timeout_seconds,
)
from app.models.base import (
    COMPLETE_FINISH_REASONS,
    Message,
    ModelClient,
    ModelConfigurationError,
    ModelContentFilteredError,
    ModelOutputTruncatedError,
    ModelProviderError,
    ModelResponse,
    ModelResponseError,
    ModelResponseTooLargeError,
    ModelTimeoutError,
    ModelTransientError,
    ModelUsage,
    ToolCall,
    ToolSchema,
)
from app.observability.logging import log_event

logger = logging.getLogger(__name__)

# Longest provider-requested wait (Retry-After) a single request will
# sleep through.  A longer ask is surfaced on the raised error instead
# of blocking the caller or retrying against explicit instructions.
MAX_RETRY_AFTER_SECONDS = 30.0

# Hard ceiling on a single provider response body.  The body is
# streamed and counted as it arrives; anything larger is rejected
# before it is fully materialized or parsed, so a misbehaving
# provider or proxy cannot exhaust process memory with one reply.
# 4 MiB is far above any legitimate chat-completion payload here
# (tool results and arguments are separately capped at 20k chars
# by default) while still bounding worst-case memory per call.
MAX_PROVIDER_RESPONSE_BYTES = 4 * 1024 * 1024

# Longest integer literal accepted anywhere in a provider payload.
# 1000 digits is far beyond any legitimate tool argument (64-bit
# ids, timestamps, 256-bit hashes) while keeping conversion cost
# and later re-serialization bounded.  The cap is enforced here
# rather than relying on the interpreter's int-string conversion
# limit, which is configurable and raises a plain ValueError that
# is not a JSONDecodeError.
MAX_JSON_INTEGER_DIGITS = 1000


def _reject_json_constant(value: str) -> Any:
    # Python's json accepts NaN/Infinity/-Infinity even though they
    # are not JSON; a non-finite float must never reach tool
    # arguments or usage accounting.
    raise ValueError(f"non-finite JSON number: {value}")


def _parse_json_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        # A legal literal such as 1e999 overflows to infinity.
        raise ValueError("JSON number is outside the finite float range")
    return value


def _parse_json_int(text: str) -> int:
    if len(text.lstrip("-")) > MAX_JSON_INTEGER_DIGITS:
        raise ValueError("JSON integer literal is too large")
    return int(text)


def _loads_strict_json(raw: str | bytes) -> Any:
    """Parse provider JSON, rejecting non-finite/oversized numbers.

    Every rejection is a ValueError so callers classify it with the
    rest of malformed provider output.
    """
    return json.loads(
        raw,
        parse_constant=_reject_json_constant,
        parse_float=_parse_json_float,
        parse_int=_parse_json_int,
    )


def parse_retry_after(value: str | None) -> float | None:
    """Parse a Retry-After header into seconds to wait, or None.

    Supports both RFC 9110 forms (delay-seconds and HTTP-date).
    Invalid, negative, or already-past values return None so the
    caller falls back to its configured backoff.
    """
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    try:
        seconds = float(text)
    except ValueError:
        seconds = None
    if seconds is not None:
        if math.isfinite(seconds) and seconds >= 0:
            return seconds
        return None
    try:
        moment = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if moment is None:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    delay = (moment - datetime.now(timezone.utc)).total_seconds()
    return delay if delay > 0 else None


class OpenAICompatibleClient(ModelClient):
    mode = "real"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model_name: str,
        timeout_seconds: float = 30.0,
        max_attempts: int = 1,
        retry_backoff_seconds: float = 0.0,
        max_response_bytes: int = MAX_PROVIDER_RESPONSE_BYTES,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        try:
            # Same gates as Settings, for direct construction:
            # no control characters in the key (it becomes an
            # Authorization header) or model name, and the key
            # must never be sent over plaintext http to a remote
            # host or to a malformed/credential-bearing URL.  The
            # validators strip surrounding whitespace and their
            # messages never echo the configured values.
            normalized_api_key = validate_model_api_key(api_key)
            normalized_base_url = validate_model_base_url(base_url)
            normalized_model_name = validate_model_name(model_name)
            # The numeric parameters share the Settings gates
            # too: a finite positive timeout (never negative,
            # NaN, or infinity handed to httpx), an integer
            # attempt cap (bool/float rejected), and a finite
            # bounded backoff.  Non-numeric values are classified
            # here instead of leaking a bare TypeError from a
            # comparison.
            normalized_timeout = validate_model_timeout_seconds(
                timeout_seconds
            )
            normalized_max_attempts = validate_model_max_attempts(
                max_attempts
            )
            normalized_backoff = (
                validate_model_retry_backoff_seconds(
                    retry_backoff_seconds
                )
            )
        except ValueError as exc:
            raise ModelConfigurationError(str(exc)) from None
        if (
            isinstance(max_response_bytes, bool)
            or not isinstance(max_response_bytes, int)
            or not 1024 <= max_response_bytes <= 64 * 1024 * 1024
        ):
            raise ModelConfigurationError(
                "max_response_bytes must be between 1024 and 67108864"
            )
        self._api_key = normalized_api_key
        self._base_url = normalized_base_url
        self._model_name = normalized_model_name
        self._timeout_seconds = normalized_timeout
        self._max_attempts = normalized_max_attempts
        self._retry_backoff_seconds = normalized_backoff
        self._max_response_bytes = max_response_bytes
        # An injected client stays caller-owned: aclose() never
        # closes it.  Without one, a shared client is created
        # lazily on first use (connection reuse across calls,
        # instead of a throwaway pool per request) and owned by
        # this instance until aclose().
        self._injected_http_client = http_client
        self._owned_http_client: httpx.AsyncClient | None = None
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    async def aclose(self) -> None:
        """Close the owned HTTP client, if one was created.

        Idempotent.  An injected ``http_client`` is caller-owned
        and is left open.  After close, ``generate`` fails with
        a classified configuration error instead of silently
        reopening a pool during shutdown.
        """
        self._closed = True
        client = self._owned_http_client
        self._owned_http_client = None
        if client is not None:
            await client.aclose()

    def _client(self) -> httpx.AsyncClient:
        if self._closed:
            raise ModelConfigurationError(
                "model client is closed (application shutdown)"
            )
        if self._injected_http_client is not None:
            return self._injected_http_client
        if self._owned_http_client is None:
            # No await between check and set, so concurrent
            # generate() calls on one loop share one pool.
            self._owned_http_client = httpx.AsyncClient(
                timeout=self._timeout_seconds
            )
        return self._owned_http_client

    @property
    def max_attempts(self) -> int:
        return self._max_attempts

    @property
    def retry_backoff_seconds(self) -> float:
        return self._retry_backoff_seconds

    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        if self._closed:
            raise ModelConfigurationError(
                "model client is closed (application shutdown)"
            )
        for attempt in range(1, self._max_attempts + 1):
            try:
                return await self._generate_once(messages, tools)
            except (ModelTimeoutError, ModelTransientError) as exc:
                if attempt >= self._max_attempts or not exc.retryable:
                    raise
                if (
                    exc.retry_after_seconds is not None
                    and exc.retry_after_seconds > MAX_RETRY_AFTER_SECONDS
                ):
                    # The provider asked for a longer cool-down than
                    # one request may sleep through.  Surface the
                    # error (carrying the ask) instead of retrying
                    # early against explicit instructions.
                    log_event(
                        logger,
                        logging.WARNING,
                        "model.request.retry_after_too_long",
                        attempt=attempt,
                        max_attempts=self._max_attempts,
                        retry_after_seconds=exc.retry_after_seconds,
                        code=exc.code,
                    )
                    raise
                # Retry-After is a floor: never retry sooner than the
                # provider asked, even if the configured backoff is
                # smaller.
                delay = max(
                    self._retry_backoff_seconds * (2 ** (attempt - 1)),
                    exc.retry_after_seconds or 0.0,
                )
                log_event(
                    logger,
                    logging.WARNING,
                    "model.request.retrying",
                    attempt=attempt + 1,
                    max_attempts=self._max_attempts,
                    delay_seconds=delay,
                    code=exc.code,
                )
                if delay:
                    await asyncio.sleep(delay)
        raise AssertionError("retry loop exited unexpectedly")

    async def _generate_once(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None,
    ) -> ModelResponse:
        payload: dict[str, Any] = {
            "model": self._model_name,
            "messages": [message.to_wire() for message in messages],
        }
        if tools:
            payload["tools"] = [tool.to_wire() for tool in tools]
            payload["tool_choice"] = "auto"

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self._base_url}/chat/completions"

        try:
            client = self._client()
            # Stream instead of post(): the body is counted
            # as it arrives and reading stops the moment the
            # limit is exceeded, so an oversized reply is
            # never fully loaded into memory.
            async with client.stream(
                "POST",
                url,
                json=payload,
                headers=headers,
                timeout=self._timeout_seconds,
            ) as response:
                if response.status_code >= 400:
                    # Error bodies are never read: classification
                    # needs only the status and Retry-After, and
                    # an oversized error page must not be loaded
                    # either.
                    self._raise_http_error(
                        response.status_code,
                        response.headers.get("retry-after"),
                    )
                raw_body = await self._read_bounded_body(response)
        except httpx.TimeoutException as exc:
            raise ModelTimeoutError("model request timed out") from exc
        except httpx.RequestError as exc:
            raise ModelTransientError("model provider is unreachable") from exc

        try:
            body = _loads_strict_json(raw_body)
        except RecursionError:
            # A body under the size limit can still nest deeply
            # enough to exhaust the parser stack.  That is invalid
            # provider output, not a crash: classify it like any
            # other malformed JSON (non-retryable) and drop the
            # huge recursion traceback instead of chaining it.
            raise ModelResponseError(
                "model provider returned JSON nested too deeply"
            ) from None
        except ValueError as exc:
            raise ModelResponseError("model provider returned invalid JSON") from exc
        return self._parse_response(body)

    async def _read_bounded_body(self, response: httpx.Response) -> bytes:
        """Read a success body, rejecting it past the size limit.

        Decoded bytes are counted chunk by chunk (``aiter_bytes``
        undoes content-encoding), so compressed bodies are bounded
        by their expanded size.  A truthful uncompressed
        Content-Length over the limit is rejected before reading
        anything; the streaming count still guards chunked or
        misdeclared bodies.
        """
        declared = response.headers.get("content-length")
        if declared is not None and not response.headers.get(
            "content-encoding"
        ):
            try:
                declared_bytes = int(declared)
            except ValueError:
                declared_bytes = None
            if (
                declared_bytes is not None
                and declared_bytes > self._max_response_bytes
            ):
                raise ModelResponseTooLargeError(
                    "model provider response exceeded the "
                    f"{self._max_response_bytes}-byte limit"
                )
        chunks: list[bytes] = []
        received = 0
        async for chunk in response.aiter_bytes():
            received += len(chunk)
            if received > self._max_response_bytes:
                # Stop reading here; exiting the stream context
                # closes the response instead of draining it.
                raise ModelResponseTooLargeError(
                    "model provider response exceeded the "
                    f"{self._max_response_bytes}-byte limit"
                )
            chunks.append(chunk)
        return b"".join(chunks)

    @staticmethod
    def _raise_http_error(
        status_code: int,
        retry_after: str | None = None,
    ) -> None:
        if status_code in {408, 409, 425, 429} or status_code >= 500:
            raise ModelTransientError(
                f"model provider returned HTTP {status_code}",
                status_code=status_code,
                retry_after_seconds=parse_retry_after(retry_after),
            )
        raise ModelProviderError(
            f"model provider returned HTTP {status_code}",
            status_code=status_code,
        )

    @staticmethod
    def _parse_usage(body: dict[str, Any]) -> ModelUsage:
        usage_data = body.get("usage") or {}
        if not isinstance(usage_data, dict):
            raise ModelResponseError("model usage must be an object")
        try:
            return ModelUsage(
                prompt_tokens=usage_data.get("prompt_tokens", 0),
                completion_tokens=usage_data.get("completion_tokens", 0),
                total_tokens=usage_data.get("total_tokens", 0),
            )
        except ValidationError as exc:
            raise ModelResponseError(
                "model response validation failed"
            ) from exc

    @classmethod
    def _best_effort_usage(cls, body: dict[str, Any]) -> ModelUsage | None:
        try:
            return cls._parse_usage(body)
        except ModelResponseError:
            # Malformed usage must never mask the real failure
            # (truncation/filtering) being reported.
            return None

    @classmethod
    def _parse_response(cls, body: Any) -> ModelResponse:
        if not isinstance(body, dict):
            raise ModelResponseError("model response must be an object")
        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise ModelResponseError("model response has no choices")
        first = choices[0]
        if not isinstance(first, dict):
            raise ModelResponseError("model response has no message")
        # finish_reason decides whether the payload may be treated
        # as complete at all, so it is checked before content and
        # tool calls: a filtered empty message or truncated
        # tool-call arguments must report the real cause, and
        # partial output must never pass as a final answer.
        finish_reason = first.get("finish_reason")
        if finish_reason is not None and not isinstance(finish_reason, str):
            raise ModelResponseError(
                "model finish_reason must be a string"
            )
        if finish_reason == "length":
            raise ModelOutputTruncatedError(
                "model output was truncated (finish_reason=length)",
                usage=cls._best_effort_usage(body),
                finish_reason=finish_reason,
            )
        if finish_reason == "content_filter":
            raise ModelContentFilteredError(
                "model output was withheld by the provider "
                "content filter (finish_reason=content_filter)",
                usage=cls._best_effort_usage(body),
                finish_reason=finish_reason,
            )
        if (
            finish_reason is not None
            and finish_reason not in COMPLETE_FINISH_REASONS
        ):
            raise ModelResponseError(
                "model response ended with an unrecognized "
                "finish_reason",
                usage=cls._best_effort_usage(body),
                finish_reason=finish_reason,
            )
        if not isinstance(first.get("message"), dict):
            raise ModelResponseError("model response has no message")

        message = first["message"]
        content = message.get("content")
        if content is not None and not isinstance(content, str):
            raise ModelResponseError("model message content must be a string")

        raw_tool_calls = message.get("tool_calls") or []
        if not isinstance(raw_tool_calls, list):
            raise ModelResponseError("model tool_calls must be a list")

        tool_calls: list[ToolCall] = []
        for raw_call in raw_tool_calls:
            if not isinstance(raw_call, dict):
                raise ModelResponseError("tool call must be an object")
            function = raw_call.get("function")
            if not isinstance(function, dict):
                raise ModelResponseError("tool call is missing function data")
            raw_arguments = function.get("arguments", "{}")
            if isinstance(raw_arguments, str):
                try:
                    arguments = _loads_strict_json(raw_arguments or "{}")
                except RecursionError:
                    # Same parser-stack exhaustion as the body
                    # parse, one level down: classify as invalid
                    # model output instead of leaking a bare
                    # RecursionError, and do not chain its
                    # traceback.
                    raise ModelResponseError(
                        "tool call arguments are nested too deeply"
                    ) from None
                except ValueError as exc:
                    # ValueError, not just JSONDecodeError: strict
                    # number rejection (non-finite literals,
                    # oversized integers) raises plain ValueError
                    # and must be classified the same way instead
                    # of escaping as a bare crash.
                    raise ModelResponseError(
                        "tool call arguments are not valid JSON"
                    ) from exc
            elif isinstance(raw_arguments, dict):
                arguments = raw_arguments
            else:
                raise ModelResponseError("tool call arguments must be an object")
            if not isinstance(arguments, dict):
                raise ModelResponseError("tool call arguments must be an object")
            try:
                tool_calls.append(
                    ToolCall(
                        id=raw_call.get("id"),
                        name=function.get("name"),
                        arguments=arguments,
                    )
                )
            except ValidationError as exc:
                raise ModelResponseError("tool call validation failed") from exc

        usage = cls._parse_usage(body)
        try:
            return ModelResponse(
                content=content,
                tool_calls=tool_calls,
                usage=usage,
                finish_reason=finish_reason,
            )
        except ValidationError as exc:
            raise ModelResponseError("model response validation failed") from exc
