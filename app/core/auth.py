"""Optional single-token API authentication.

Authentication is off unless ``Settings.api_token`` is configured.
When it is on, every HTTP endpoint except ``/health`` requires
``Authorization: Bearer <token>``.  This is one shared operator
token, not a multi-user identity system: there are no per-user
credentials, roles, or scopes, and approval audit records identify
the decider only by a token fingerprint (see
:func:`api_token_principal`), never by the plaintext token.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging

from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.errors import UNAUTHORIZED
from app.observability.context import (
    REQUEST_ID_HEADER,
    normalize_request_id,
    reset_request_id,
    set_request_id,
)
from app.observability.logging import log_event

logger = logging.getLogger(__name__)

# The one unauthenticated path, matched exactly: "/health/" or any
# other variant is an ordinary protected path.  Health carries no
# token and no configuration beyond mode/orchestrator/tool names,
# so load balancers and container health checks keep working.
PUBLIC_PATHS = frozenset({"/health"})

ANONYMOUS_PRINCIPAL = "anonymous"


def api_token_principal(api_token: str) -> str:
    """Return the audit principal for a configured token.

    A truncated SHA-256 fingerprint: stable for one token, distinct
    after rotation, and useless for reconstructing or presenting
    the token itself.
    """
    digest = hashlib.sha256(api_token.encode("utf-8")).hexdigest()
    return f"api-token:{digest[:12]}"


def decision_principal(api_token: str | None) -> str:
    """Principal recorded for approval decisions.

    The token fingerprint when authentication is enabled (a
    successful decision necessarily presented the token), otherwise
    ``anonymous``.
    """
    if api_token:
        return api_token_principal(api_token)
    return ANONYMOUS_PRINCIPAL


class ApiTokenAuthMiddleware:
    """Pure ASGI gate checked before the body is read.

    Installed outside ``RateLimitMiddleware`` and
    ``RequestContextMiddleware`` (inside metrics and, when
    configured, CORS -- preflights are answered there and never
    reach this gate): an unauthenticated actual request is
    rejected before its body is buffered and consumes no
    rate-limit quota.  For the 401 it establishes the request id itself
    (the inner middleware never runs) so the envelope, header, and
    log line correlate exactly like every other response.  Neither
    the presented nor the configured token is ever logged or
    echoed.
    """

    def __init__(self, app: ASGIApp, *, api_token: str) -> None:
        self.app = app
        # Only the digest is kept for comparison; the plaintext is
        # not retained on the middleware.
        self._token_digest = hashlib.sha256(
            api_token.encode("utf-8")
        ).digest()

    def _is_authorized(self, scope: Scope) -> bool:
        authorization_values = [
            value
            for name, value in scope.get("headers", [])
            if name.lower() == b"authorization"
        ]
        presented = b""
        well_formed = False
        if len(authorization_values) == 1:
            parts = authorization_values[0].split()
            if len(parts) == 2 and parts[0].lower() == b"bearer":
                presented = parts[1]
                well_formed = True
        # Always hash and compare, even for a missing or malformed
        # header, so the rejection path does the same work and the
        # comparison itself is constant-time over equal-length
        # digests (no length leak either).
        presented_digest = hashlib.sha256(presented).digest()
        matches = hmac.compare_digest(
            presented_digest, self._token_digest
        )
        return well_formed and matches

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:
        if scope["type"] != "http" or scope.get("path") in PUBLIC_PATHS:
            await self.app(scope, receive, send)
            return
        if self._is_authorized(scope):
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
            log_event(
                logger,
                logging.WARNING,
                "http.request.unauthorized",
                method=scope.get("method", ""),
                path=scope.get("path", ""),
                request_id=request_id,
            )
            body = json.dumps(
                UNAUTHORIZED.to_envelope(request_id),
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
            await send(
                {
                    "type": "http.response.start",
                    "status": UNAUTHORIZED.status_code,
                    "headers": [
                        (
                            b"content-type",
                            b"application/json; charset=utf-8",
                        ),
                        (b"content-length", str(len(body)).encode("ascii")),
                        (b"www-authenticate", b"Bearer"),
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
