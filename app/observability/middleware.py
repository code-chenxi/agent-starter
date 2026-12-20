"""Pure ASGI middleware that correlates and logs every HTTP request."""

from __future__ import annotations

import asyncio
import json
import logging
from time import perf_counter

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.observability.context import (
    REQUEST_ID_HEADER,
    normalize_request_id,
    reset_request_id,
    set_request_id,
)
from app.observability.logging import log_event

logger = logging.getLogger(__name__)

# Largest legitimate payload is a 1000-char knowledge question
# (~6 KiB even fully \uXXXX-escaped); 64 KiB leaves generous
# headroom while bounding per-request memory before validation.
MAX_REQUEST_BODY_BYTES = 64 * 1024


class RequestContextMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        *,
        max_body_bytes: int = MAX_REQUEST_BODY_BYTES,
    ) -> None:
        if (
            isinstance(max_body_bytes, bool)
            or not isinstance(max_body_bytes, int)
            or max_body_bytes < 1
        ):
            raise ValueError("max_body_bytes must be a positive integer")
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = normalize_request_id(
            Headers(scope=scope).get(REQUEST_ID_HEADER)
        )
        token = set_request_id(request_id)
        method = scope.get("method", "")
        path = scope.get("path", "")
        started = perf_counter()
        status_code = 500
        cancelled = False
        response_started = False

        async def send_with_request_id(message: Message) -> None:
            nonlocal response_started, status_code
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                headers = [
                    (name, value)
                    for name, value in message.get("headers", [])
                    if name.lower() != b"x-request-id"
                ]
                headers.append(
                    (REQUEST_ID_HEADER.lower().encode("ascii"), request_id.encode("ascii"))
                )
                message = {**message, "headers": headers}
            await send(message)

        async def send_error(
            status: int,
            code: str,
            message_text: str,
        ) -> None:
            body = json.dumps(
                {
                    "error": {
                        "code": code,
                        "message": message_text,
                        "request_id": request_id,
                    }
                },
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
            await send_with_request_id(
                {
                    "type": "http.response.start",
                    "status": status,
                    "headers": [
                        (b"content-type", b"application/json; charset=utf-8"),
                        (b"content-length", str(len(body)).encode("ascii")),
                    ],
                }
            )
            await send_with_request_id(
                {"type": "http.response.body", "body": body}
            )

        log_event(
            logger,
            logging.INFO,
            "http.request.started",
            method=method,
            path=path,
            request_id=request_id,
        )
        try:
            # Read and bound the body before the application runs:
            # field-level limits only apply after the whole body is
            # already in memory, and unknown fields are ignored, so
            # an unbounded body is a memory-exhaustion vector.  The
            # buffered body is replayed to the application; later
            # receive() calls pass through so disconnect detection
            # during streaming responses keeps working.
            declared_length = Headers(scope=scope).get("content-length")
            try:
                declared_bytes = (
                    int(declared_length)
                    if declared_length is not None
                    else None
                )
            except ValueError:
                # A malformed length is rejected by the server
                # before ASGI in practice; the counting read below
                # still bounds memory if it reaches here.
                declared_bytes = None
            body_chunks: list[bytes] = []
            received_bytes = 0
            body_too_large = (
                declared_bytes is not None
                and declared_bytes > self.max_body_bytes
            )
            disconnected = False
            while not body_too_large:
                message = await receive()
                if message["type"] == "http.disconnect":
                    disconnected = True
                    break
                if message["type"] != "http.request":
                    continue
                chunk = message.get("body", b"")
                received_bytes += len(chunk)
                if received_bytes > self.max_body_bytes:
                    body_too_large = True
                    break
                body_chunks.append(chunk)
                if not message.get("more_body", False):
                    break
            if disconnected:
                cancelled = True
                return
            if body_too_large:
                log_event(
                    logger,
                    logging.WARNING,
                    "http.request.body_too_large",
                    method=method,
                    path=path,
                    limit_bytes=self.max_body_bytes,
                    declared_bytes=declared_bytes,
                    received_bytes=received_bytes,
                    request_id=request_id,
                )
                await send_error(
                    413,
                    "REQUEST_BODY_TOO_LARGE",
                    "请求体过大，请缩减后重试",
                )
                return

            buffered_body = b"".join(body_chunks)
            replayed = False

            async def receive_with_buffered_body() -> Message:
                nonlocal replayed
                if not replayed:
                    replayed = True
                    return {
                        "type": "http.request",
                        "body": buffered_body,
                        "more_body": False,
                    }
                return await receive()

            await self.app(
                scope,
                receive_with_buffered_body,
                send_with_request_id,
            )
        except asyncio.CancelledError:
            cancelled = True
            raise
        except Exception as exc:
            if response_started:
                raise
            status_code = 500
            logger.error(
                json.dumps(
                    {
                        "event": "http.request.failed",
                        "request_id": request_id,
                        "method": method,
                        "path": path,
                        "exception_type": type(exc).__name__,
                    },
                    ensure_ascii=False,
                    separators=(",", ":"),
                ),
                exc_info=(type(exc), exc, exc.__traceback__),
            )
            await send_error(
                500,
                "INTERNAL_ERROR",
                "服务内部错误，请稍后重试",
            )
        finally:
            log_event(
                logger,
                logging.INFO,
                "http.request.completed",
                method=method,
                path=path,
                status_code=status_code,
                duration_ms=round((perf_counter() - started) * 1000, 3),
                cancelled=cancelled,
                request_id=request_id,
            )
            reset_request_id(token)
