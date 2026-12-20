"""Optional per-client request rate limiting.

Rate limiting is off unless ``Settings.rate_limit_per_minute`` is
positive.  When it is on, each client may make that many requests
per sliding 60-second window; further requests get ``429`` with
the uniform error envelope and a ``Retry-After`` header.  Exact
``/health`` is exempt so container health checks keep working.

Client identity is the ASGI client address plus the configured
API token fingerprint (``anonymous`` when authentication is
disabled), hashed with SHA-256 before storage: neither the IP
address nor any token is kept, logged, or echoed.  A presented
but unconfigured token is ignored, so rotating one cannot reset
a client's quota.  ``X-Forwarded-For`` is deliberately not
trusted -- it is client-spoofable without a known proxy chain --
so behind a reverse proxy every caller shares the proxy's
address and therefore one bucket.

Boundary: counters live in this process's memory.  They reset on
restart and are not shared across workers or replicas, so the
effective limit multiplies by the process count; a deployment
that needs a global limit should enforce it at the proxy or with
a shared store.  Tracked clients are capped (least recently
active evicted) so address churn cannot grow memory without
bound.  Rejected requests are not recorded, so retrying early
does not extend the wait.
"""

from __future__ import annotations

from collections import OrderedDict, deque
import hashlib
import json
import logging
import math
import threading
import time
from collections.abc import Callable

from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.auth import PUBLIC_PATHS, decision_principal
from app.core.config import validate_rate_limit_per_minute
from app.core.errors import RATE_LIMITED
from app.observability.context import (
    REQUEST_ID_HEADER,
    normalize_request_id,
    reset_request_id,
    set_request_id,
)
from app.observability.logging import log_event

logger = logging.getLogger(__name__)

WINDOW_SECONDS = 60.0
MAX_TRACKED_CLIENTS = 10_000


class RateLimitMiddleware:
    """Pure ASGI sliding-window limiter checked before the body.

    Installed inside ``ApiTokenAuthMiddleware`` (and inside
    CORS when configured, so preflights consume no quota), so
    an unauthenticated request is rejected with 401 before it
    can consume any quota, and outside
    ``RequestContextMiddleware``, so an over-limit request is
    rejected before its body is buffered.  For the 429 it
    establishes the request id itself (the inner middleware never
    runs), mirroring the auth gate, so the envelope, header, and
    log line correlate exactly like every other response.
    """

    def __init__(
        self,
        app: ASGIApp,
        *,
        limit_per_minute: int,
        api_token: str | None = None,
        window_seconds: float = WINDOW_SECONDS,
        max_tracked_clients: int = MAX_TRACKED_CLIENTS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        limit = validate_rate_limit_per_minute(limit_per_minute)
        if limit < 1:
            raise ValueError(
                "limit_per_minute must be positive; a limit of 0 "
                "means rate limiting is disabled and this "
                "middleware should not be installed"
            )
        if (
            isinstance(window_seconds, bool)
            or not isinstance(window_seconds, (int, float))
            or not math.isfinite(window_seconds)
            or window_seconds <= 0
        ):
            raise ValueError(
                "window_seconds must be a finite number "
                "greater than zero"
            )
        if (
            isinstance(max_tracked_clients, bool)
            or not isinstance(max_tracked_clients, int)
            or max_tracked_clients < 1
        ):
            raise ValueError(
                "max_tracked_clients must be a positive integer"
            )
        self.app = app
        self.limit_per_minute = limit
        self.window_seconds = float(window_seconds)
        self.max_tracked_clients = max_tracked_clients
        self._clock = clock
        # Only the fingerprint principal is kept, never the token.
        self._principal = decision_principal(api_token)
        self._buckets: OrderedDict[str, deque[float]] = OrderedDict()
        # The check-and-record step holds no await, so it is
        # atomic on one event loop; the lock also keeps it correct
        # if the app is ever served from several loops/threads in
        # one process.
        self._lock = threading.Lock()

    def _client_key(self, scope: Scope) -> str:
        client = scope.get("client")
        host = ""
        if isinstance(client, (tuple, list)) and client:
            host = str(client[0])
        # The port is ephemeral per connection and not part of
        # the identity.  A missing address (some test transports)
        # shares one "unknown" bucket rather than bypassing.
        material = f"{self._principal}\n{host or 'unknown'}"
        return hashlib.sha256(material.encode("utf-8")).hexdigest()

    def _retry_after(self, key: str, now: float) -> int | None:
        """Record one request, or return seconds to wait.

        ``None`` means the request is within quota and has been
        recorded; an integer is the ``Retry-After`` value for a
        rejected request, which is not recorded.
        """
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is not None:
                while bucket and bucket[0] <= cutoff:
                    bucket.popleft()
                if not bucket:
                    del self._buckets[key]
                    bucket = None
            if bucket is not None and len(bucket) >= self.limit_per_minute:
                self._buckets.move_to_end(key)
                wait = bucket[0] + self.window_seconds - now
                return min(
                    max(1, math.ceil(wait)),
                    math.ceil(self.window_seconds),
                )
            if bucket is None:
                bucket = deque()
                self._buckets[key] = bucket
            bucket.append(now)
            self._buckets.move_to_end(key)
            if len(self._buckets) > self.max_tracked_clients:
                # Bound memory under address churn: drop clients
                # whose window has fully expired first, then the
                # least recently active.
                expired = [
                    tracked
                    for tracked, stamps in self._buckets.items()
                    if not stamps or stamps[-1] <= cutoff
                ]
                for tracked in expired:
                    del self._buckets[tracked]
                while len(self._buckets) > self.max_tracked_clients:
                    self._buckets.popitem(last=False)
            return None

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http" or scope.get("path") in PUBLIC_PATHS:
            await self.app(scope, receive, send)
            return
        retry_after = self._retry_after(
            self._client_key(scope), self._clock()
        )
        if retry_after is None:
            await self.app(scope, receive, send)
            return

        headers = scope.get("headers", [])
        client_request_id = next(
            (
                value.decode("latin-1")
                for name, value in headers
                if name.lower() == REQUEST_ID_HEADER.lower().encode("ascii")
            ),
            None,
        )
        request_id = normalize_request_id(client_request_id)
        context_token = set_request_id(request_id)
        try:
            # No client address, token, or fingerprint in the log:
            # method/path/limit/retry are enough to operate on.
            log_event(
                logger,
                logging.WARNING,
                "http.request.rate_limited",
                method=scope.get("method", ""),
                path=scope.get("path", ""),
                limit_per_minute=self.limit_per_minute,
                retry_after_seconds=retry_after,
                request_id=request_id,
            )
            body = json.dumps(
                RATE_LIMITED.to_envelope(request_id),
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
            await send(
                {
                    "type": "http.response.start",
                    "status": RATE_LIMITED.status_code,
                    "headers": [
                        (
                            b"content-type",
                            b"application/json; charset=utf-8",
                        ),
                        (b"content-length", str(len(body)).encode("ascii")),
                        (
                            b"retry-after",
                            str(retry_after).encode("ascii"),
                        ),
                        (
                            REQUEST_ID_HEADER.lower().encode("ascii"),
                            request_id.encode("ascii"),
                        ),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})
        finally:
            reset_request_id(context_token)
