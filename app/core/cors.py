"""Optional CORS allowlist for browser clients.

CORS is off unless ``Settings.cors_origins`` is non-empty
(``AGENT_CORS_ORIGINS``); with no allowlist configured no
middleware is installed and responses carry no
``Access-Control-*`` headers at all, preserving the zero-config
local workflow.

When it is on, only the exact allowlisted origins may read
responses from a browser.  Responses are credentialed
(``Access-Control-Allow-Credentials: true`` with the request
origin echoed exactly, never ``*``) so an authenticated browser
client can use ``fetch(..., {credentials: "include"})`` and the
``Authorization`` header; that is also why the configuration
validator rejects wildcards and the opaque ``null`` origin --
neither can ever be combined with credentialed responses, and
there is deliberately no wildcard mode to misconfigure.

Middleware order (see ``create_app``): metrics outermost, then
CORS, then API-token auth, then rate limiting, then request
context/body limiting, then the router.  Two consequences are
load-bearing:

- Preflight (``OPTIONS`` with ``Origin`` and
  ``Access-Control-Request-Method``) is answered here, before
  auth and rate limiting: browsers never send ``Authorization``
  on a preflight, so gating it would break every browser
  client, and a preflight must not consume rate-limit quota.
  Metrics still counts it, like any other response.
- Actual requests continue into auth and rate limiting
  unchanged, and because CORS wraps them, their ``401``/``429``
  rejections carry CORS headers too, so browser clients can
  read the uniform error envelope instead of an opaque network
  failure.

Boundary: CORS is not authorization.  A request from a
disallowed origin still executes server-side (side effects
included); the browser merely refuses to expose the response
to the calling page.  Non-browser clients are unaffected.
Access control remains ``AGENT_API_TOKEN`` (and the network
boundary); the allowlist only decides which web origins may
read responses in a browser.
"""

from __future__ import annotations

from collections.abc import Iterable

from starlette.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp

from app.core.config import validate_cors_origins

# The methods the API actually serves (HEAD rides along with
# GET routes); anything else fails preflight instead of being
# advertised.
CORS_ALLOW_METHODS = ("GET", "HEAD", "POST", "PATCH", "DELETE")
# Request headers a browser client needs beyond the CORS-safelisted
# ones: the bearer token, JSON bodies, and the correlation id.
CORS_ALLOW_HEADERS = ("Authorization", "Content-Type", "X-Request-ID")
# Response headers browser JavaScript may read: the correlation
# id, the rate-limit wait, and the export download filename.
CORS_EXPOSE_HEADERS = (
    "X-Request-ID",
    "Retry-After",
    "Content-Disposition",
)
CORS_MAX_AGE_SECONDS = 600


class CorsMiddleware(CORSMiddleware):
    """Starlette CORS pinned to this API's exact-origin policy.

    Origins pass through the same validator ``Settings`` uses,
    so direct construction cannot smuggle in a wildcard either,
    and credentials/methods/headers are fixed rather than
    caller-chosen: the dangerous combinations (wildcard origin
    with credentials, reflecting arbitrary request headers) are
    unrepresentable instead of merely discouraged.
    """

    def __init__(
        self,
        app: ASGIApp,
        *,
        allow_origins: str | Iterable[str],
    ) -> None:
        if isinstance(allow_origins, (str, tuple, list)):
            candidates: str | tuple[str, ...] | list[str] = (
                allow_origins
            )
        else:
            try:
                candidates = tuple(allow_origins)
            except TypeError:
                raise ValueError(
                    "allow_origins must be a comma-separated "
                    "string or a list of exact origins"
                ) from None
        origins = validate_cors_origins(candidates)
        if not origins:
            raise ValueError(
                "allow_origins must list at least one exact "
                "origin; an empty allowlist means CORS is "
                "disabled and this middleware should not be "
                "installed"
            )
        self.allowlisted_origins = origins
        super().__init__(
            app,
            allow_origins=list(origins),
            allow_credentials=True,
            allow_methods=list(CORS_ALLOW_METHODS),
            allow_headers=list(CORS_ALLOW_HEADERS),
            expose_headers=list(CORS_EXPOSE_HEADERS),
            max_age=CORS_MAX_AGE_SECONDS,
        )
