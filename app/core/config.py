"""Typed environment configuration with an offline-first fallback."""

from __future__ import annotations

import ipaddress
import math
from numbers import Integral, Real
import os
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

VALID_MODEL_MODES = frozenset({"auto", "mock", "real"})
VALID_ORCHESTRATORS = frozenset({"manual", "langgraph"})
DEFAULT_MODEL_BASE_URL = "https://open.cdn01.cn/v1"
DEFAULT_MODEL_NAME = "deepseek-v4.1-flash-1214"
MAX_RATE_LIMIT_PER_MINUTE = 100_000
# Sanity cap for AGENT_CORS_ORIGINS: a browser frontend allowlist
# names a handful of exact origins, never hundreds.
MAX_CORS_ORIGINS = 32
# Sanity cap for AGENT_RETENTION_DAYS; mirrors
# app.persistence.repository.MAX_RETENTION_DAYS (config does not
# import the persistence layer, and a test pins the two equal).
MAX_RETENTION_DAYS = 3650


def _is_loopback_host(hostname: str) -> bool:
    host = hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith(".localhost"):
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def validate_model_base_url(value: str) -> str:
    """Return the normalized model base URL or raise ``ValueError``.

    The API key is sent to this URL as a Bearer token, so anything
    that would leak it or misdirect the request is rejected:
    non-HTTP(S) schemes, a missing host, embedded userinfo, a
    query/fragment (the client appends ``/chat/completions``), an
    invalid port, whitespace/control characters, and plaintext
    ``http`` to a non-loopback host.  ``http`` stays allowed for
    loopback hosts so local model servers keep working.

    Error messages never echo the configured value: userinfo or a
    query string could contain secrets.
    """
    candidate = value.strip()
    if not candidate:
        raise ValueError("model_base_url must not be blank")
    if any(char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F
           for char in candidate) or "\\" in candidate:
        raise ValueError(
            "model_base_url must be a valid http(s) URL without "
            "whitespace or control characters"
        )
    try:
        parts = urlsplit(candidate)
        # Accessing .port raises for an out-of-range/invalid port.
        _ = parts.port
        hostname = parts.hostname
    except ValueError:
        raise ValueError(
            "model_base_url must be a valid http(s) URL with a host "
            "and a valid port"
        ) from None
    if parts.scheme.lower() not in {"http", "https"}:
        raise ValueError("model_base_url must use http or https")
    if not hostname:
        raise ValueError("model_base_url must include a host")
    if parts.username is not None or parts.password is not None:
        raise ValueError(
            "model_base_url must not contain embedded credentials"
        )
    if parts.query or parts.fragment:
        raise ValueError(
            "model_base_url must not contain a query string or fragment"
        )
    if parts.scheme.lower() == "http" and not _is_loopback_host(hostname):
        raise ValueError(
            "model_base_url must use https for non-localhost hosts; "
            "plaintext http would expose the API key"
        )
    return candidate.rstrip("/")


def _validate_model_text(value: str, field: str) -> str:
    """Strip surrounding whitespace and reject control characters.

    Shared by ``Settings`` and direct client construction so both
    paths accept exactly the same values.  Surrounding whitespace
    (e.g. a trailing newline from an env file) is stripped first;
    any control character left inside the value (C0, DEL, or C1,
    including CR/LF/NUL/tab) is rejected: the API key ends up in
    an ``Authorization`` header and the model name in request
    payloads and logs, where embedded controls can break header
    framing or corrupt output.  Error messages never echo the
    configured value.
    """
    candidate = value.strip()
    if not candidate:
        raise ValueError(f"{field} must not be blank")
    if any(unicodedata.category(char) == "Cc" for char in candidate):
        raise ValueError(f"{field} must not contain control characters")
    return candidate


def validate_model_api_key(value: str) -> str:
    """Return the normalized model API key or raise ``ValueError``."""
    return _validate_model_text(value, "model_api_key")


def validate_model_name(value: str) -> str:
    """Return the normalized model name or raise ``ValueError``."""
    return _validate_model_text(value, "model_name")


def validate_api_token(value: str) -> str:
    """Return the normalized API token or raise ``ValueError``.

    The token travels in an ``Authorization: Bearer`` header, so it
    must be visible ASCII (0x21-0x7E) with no whitespace or control
    characters: anything else cannot be presented back byte-for-byte
    by a client and would silently lock every caller out.  Error
    messages never echo the configured value.
    """
    candidate = value.strip()
    if not candidate:
        raise ValueError("api_token must not be blank")
    if any(not 0x21 <= ord(char) <= 0x7E for char in candidate):
        raise ValueError(
            "api_token must contain only visible ASCII characters "
            "without whitespace"
        )
    return candidate


def validate_rate_limit_per_minute(value: int) -> int:
    """Return the normalized rate limit or raise ``ValueError``.

    Shared by ``Settings`` and direct middleware construction:
    an integer between 0 and ``MAX_RATE_LIMIT_PER_MINUTE``, where
    0 disables rate limiting.  Bool and float values are rejected
    instead of slipping through a bare range comparison.
    """
    if (
        isinstance(value, bool)
        or not isinstance(value, Integral)
        or not 0 <= value <= MAX_RATE_LIMIT_PER_MINUTE
    ):
        raise ValueError(
            "rate_limit_per_minute must be an integer between 0 "
            f"and {MAX_RATE_LIMIT_PER_MINUTE}"
        )
    return int(value)


_CORS_HOST_LABEL = re.compile(r"[a-z0-9_](?:[a-z0-9_-]*[a-z0-9_])?\Z")


def _validate_cors_origin(entry: str) -> str:
    """Return one normalized exact origin or raise ``ValueError``.

    An origin is ``scheme://host[:port]`` and nothing else: no
    userinfo, path (a lone ``/`` is normalized away), query, or
    fragment, because none of those can appear in the serialized
    ``Origin`` header a browser sends, so an entry carrying them
    would silently never match.  Scheme and host are lowercased,
    internationalized labels are punycoded, IP literals are
    canonicalized, and a default port (80/443) is dropped, all so
    the stored entry byte-matches what browsers send.

    Wildcards are rejected outright: CORS responses here are
    credentialed (see app.core.cors), and ``*`` -- or a wildcard
    subdomain -- can never be combined with credentialed
    responses.  The serialized ``null`` origin (sandboxed frames,
    ``file://`` pages) is rejected for the same reason: allowing
    it would credential any opaque-origin document.  Error
    messages never echo the configured value: a mistaken entry
    could contain embedded credentials.
    """
    candidate = entry.strip()
    if not candidate:
        raise ValueError("cors_origins must not contain empty entries")
    if any(
        char.isspace() or unicodedata.category(char) == "Cc"
        for char in candidate
    ) or "\\" in candidate:
        raise ValueError(
            "cors_origins entries must be exact origins without "
            "whitespace or control characters"
        )
    if "*" in candidate:
        raise ValueError(
            "cors_origins must list exact origins; wildcards "
            "cannot be combined with credentialed CORS responses"
        )
    if candidate.lower() == "null":
        raise ValueError(
            "cors_origins must list exact origins; the opaque "
            "'null' origin cannot be allowlisted"
        )
    try:
        parts = urlsplit(candidate)
        # Accessing .port raises for an out-of-range/invalid port.
        port = parts.port
        hostname = parts.hostname
    except ValueError:
        raise ValueError(
            "cors_origins entries must be exact http(s) origins "
            "with a host and a valid port"
        ) from None
    scheme = parts.scheme.lower()
    if scheme not in {"http", "https"}:
        raise ValueError(
            "cors_origins entries must use http or https"
        )
    if not hostname:
        raise ValueError("cors_origins entries must include a host")
    if parts.username is not None or parts.password is not None:
        raise ValueError(
            "cors_origins entries must not contain embedded "
            "credentials"
        )
    if parts.path not in {"", "/"} or parts.query or parts.fragment:
        raise ValueError(
            "cors_origins entries must be origins only, without "
            "a path, query string, or fragment"
        )
    if port is not None and not 1 <= port <= 65_535:
        raise ValueError(
            "cors_origins entries must use a port between 1 "
            "and 65535"
        )
    host = hostname.lower()
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None:
        if "%" in host:
            # A zone id (fe80::1%25eth0) is interface-local and
            # never appears in a serialized Origin.
            raise ValueError(
                "cors_origins entries must include a valid host"
            )
        # IPv6 literals must be bracketed in the entry, exactly
        # as in a serialized Origin; urlsplit also accepts some
        # unbracketed forms that would never match a browser.
        if isinstance(address, ipaddress.IPv6Address) and not (
            parts.netloc.startswith("[")
        ):
            raise ValueError(
                "cors_origins IPv6 origins must use [address] "
                "bracket notation"
            )
        normalized_host = (
            f"[{address.compressed}]"
            if isinstance(address, ipaddress.IPv6Address)
            else str(address)
        )
    elif ":" in host or len(host) > 253:
        raise ValueError(
            "cors_origins entries must include a valid host"
        )
    else:
        trailing_dot = host.endswith(".")
        labels = (host[:-1] if trailing_dot else host).split(".")
        if any(
            re.fullmatch(r"0x[0-9a-f]+", label) for label in labels
        ):
            # Hexadecimal IP forms (0x7f.1) are normalized by
            # browsers to dotted decimal, so this spelling would
            # never match a serialized Origin.
            raise ValueError(
                "cors_origins entries must include a valid host"
            )
        if all(label.isdigit() for label in labels):
            # Dotted all-numeric but not a valid IPv4 address:
            # a typo'd IP, not a hostname browsers would send.
            raise ValueError(
                "cors_origins entries must include a valid host"
            )
        normalized_labels = []
        for label in labels:
            try:
                ascii_label = label.encode("idna").decode("ascii")
            except (UnicodeError, ValueError):
                raise ValueError(
                    "cors_origins entries must include a valid host"
                ) from None
            if not _CORS_HOST_LABEL.match(ascii_label) or (
                len(ascii_label) > 63
            ):
                raise ValueError(
                    "cors_origins entries must include a valid host"
                )
            normalized_labels.append(ascii_label)
        normalized_host = ".".join(normalized_labels)
        if trailing_dot:
            normalized_host += "."
    if (scheme, port) in {("http", 80), ("https", 443)}:
        # Browsers omit the default port from Origin, so an
        # entry spelling it out would never match.
        port = None
    origin = f"{scheme}://{normalized_host}"
    if port is not None:
        origin += f":{port}"
    return origin


def validate_cors_origins(
    value: str | tuple[str, ...] | list[str] | None,
) -> tuple[str, ...]:
    """Return the normalized CORS allowlist or raise ``ValueError``.

    Shared by ``Settings`` and direct middleware construction so
    both paths accept exactly the same values.  ``None``, a blank
    string, and an empty collection all mean CORS is disabled.
    A string is the comma-separated ``AGENT_CORS_ORIGINS`` form;
    a tuple/list carries one exact origin per item.  Entries are
    normalized by :func:`_validate_cors_origin`, deduplicated in
    first-seen order, and capped at ``MAX_CORS_ORIGINS``.
    """
    if value is None:
        return ()
    if isinstance(value, str):
        if not value.strip():
            return ()
        entries: list[object] = list(value.split(","))
    elif isinstance(value, (tuple, list)):
        entries = list(value)
    else:
        raise ValueError(
            "cors_origins must be a comma-separated string or a "
            "list of exact origins"
        )
    if len(entries) > MAX_CORS_ORIGINS:
        raise ValueError(
            f"cors_origins must list at most {MAX_CORS_ORIGINS} "
            "origins"
        )
    origins: list[str] = []
    for entry in entries:
        if not isinstance(entry, str):
            raise ValueError(
                "cors_origins entries must be exact origin strings"
            )
        origin = _validate_cors_origin(entry)
        if origin not in origins:
            origins.append(origin)
    return tuple(origins)


def _finite_float(value: float) -> float | None:
    """Return ``value`` as a finite float, or None if it is not one.

    Booleans and non-numeric values are rejected even though some
    would survive a bare comparison, and integers too large for a
    float are rejected instead of overflowing during conversion.
    """
    if isinstance(value, bool) or not isinstance(value, Real):
        return None
    try:
        normalized = float(value)
    except (OverflowError, ValueError):
        return None
    return normalized if math.isfinite(normalized) else None


def validate_model_timeout_seconds(value: float) -> float:
    """Return the normalized model timeout or raise ``ValueError``.

    Shared by ``Settings`` and direct client construction so both
    paths accept exactly the same values: a finite, positive
    number of seconds (never bool, NaN, or infinity, which httpx
    would otherwise receive unchecked).
    """
    normalized = _finite_float(value)
    if normalized is None or normalized <= 0:
        raise ValueError(
            "model_timeout_seconds must be a finite number "
            "greater than zero"
        )
    return normalized


def validate_model_max_attempts(value: int) -> int:
    """Return the normalized attempt cap or raise ``ValueError``.

    Shared by ``Settings`` and direct client construction: an
    integer between 1 and 5, with bool and float values rejected
    instead of slipping through a bare range comparison.
    """
    if (
        isinstance(value, bool)
        or not isinstance(value, Integral)
        or not 1 <= value <= 5
    ):
        raise ValueError(
            "model_max_attempts must be an integer between 1 and 5"
        )
    return int(value)


def validate_model_retry_backoff_seconds(value: float) -> float:
    """Return the normalized retry backoff or raise ``ValueError``.

    Shared by ``Settings`` and direct client construction: a
    finite number of seconds between 0 and 10, never bool, NaN,
    or infinity.
    """
    normalized = _finite_float(value)
    if normalized is None or not 0 <= normalized <= 10:
        raise ValueError(
            "model_retry_backoff_seconds must be a finite number "
            "between 0 and 10"
        )
    return normalized


# Sanity cap for AGENT_SHUTDOWN_TIMEOUT_SECONDS: a grace period
# longer than any orchestrator's kill window (typically 30-120s)
# would only delay the inevitable SIGKILL.
MAX_SHUTDOWN_TIMEOUT_SECONDS = 300.0


def validate_shutdown_timeout_seconds(value: float) -> float:
    """Return the normalized shutdown grace period or raise.

    A finite number of seconds between 0 and
    ``MAX_SHUTDOWN_TIMEOUT_SECONDS``; 0 means in-flight agent
    runs are cancelled immediately at shutdown instead of being
    given time to finish.  Bool and non-numeric values are
    rejected instead of slipping through a bare comparison.
    """
    normalized = _finite_float(value)
    if normalized is None or not 0 <= normalized <= MAX_SHUTDOWN_TIMEOUT_SECONDS:
        raise ValueError(
            "shutdown_timeout_seconds must be a finite number "
            f"between 0 and {MAX_SHUTDOWN_TIMEOUT_SECONDS:g}"
        )
    return normalized


def _read_positive_float(
    source: Mapping[str, str], key: str, default: float
) -> float:
    raw = source.get(key)
    if raw is None or not raw.strip():
        return default
    value = float(raw)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{key} must be a finite number greater than zero")
    return value


def _read_bounded_int(
    source: Mapping[str, str], key: str, default: int, minimum: int, maximum: int
) -> int:
    raw = source.get(key)
    if raw is None or not raw.strip():
        return default
    value = int(raw)
    if not minimum <= value <= maximum:
        raise ValueError(f"{key} must be between {minimum} and {maximum}")
    return value


def _read_bounded_float(
    source: Mapping[str, str],
    key: str,
    default: float,
    minimum: float,
    maximum: float,
) -> float:
    raw = source.get(key)
    if raw is None or not raw.strip():
        return default
    value = float(raw)
    if not minimum <= value <= maximum:
        raise ValueError(
            f"{key} must be between {minimum} and {maximum}"
        )
    return value


def _read_nonnegative_float(
    source: Mapping[str, str],
    key: str,
    default: float,
) -> float:
    raw = source.get(key)
    if raw is None or not raw.strip():
        return default
    value = float(raw)
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{key} must be a finite non-negative number")
    return value


@dataclass(frozen=True, slots=True)
class Settings:
    model_mode: str = "auto"
    model_api_key: str | None = field(default=None, repr=False)
    model_base_url: str = DEFAULT_MODEL_BASE_URL
    model_name: str = DEFAULT_MODEL_NAME
    model_timeout_seconds: float = 30.0
    model_max_attempts: int = 3
    model_retry_backoff_seconds: float = 0.25
    tool_timeout_seconds: float = 10.0
    prompt_cost_per_million: float = 0.50
    completion_cost_per_million: float = 1.50
    max_agent_steps: int = 6
    max_tool_calls_per_turn: int = 8
    max_tool_result_chars: int = 20_000
    max_tool_argument_chars: int = 20_000
    approval_ttl_seconds: int = 86_400
    idempotency_retention_seconds: int = 2_592_000
    # Optional retention for terminal history (tasks, approvals,
    # messages).  0 (the default) disables the startup sweep
    # entirely, preserving the keep-everything behavior; a
    # positive value prunes terminal history strictly older
    # than that many days once at startup (see
    # SQLiteRepository.prune_terminal_history for the safety
    # boundaries).  The prune CLI takes its own explicit --days
    # and does not read this setting.
    retention_days: int = 0
    database_path: str = "data/agent.db"
    knowledge_dir: str = "docs/knowledge"
    orchestrator: str = "manual"
    # Optional single shared API token.  Unset (the default) means
    # no authentication, preserving the zero-config local workflow;
    # when set, every endpoint except /health requires it as a
    # Bearer token.  Never repr'd, logged, or returned.
    api_token: str | None = field(default=None, repr=False)
    # Optional per-client request rate limit (sliding 60-second
    # window).  0 (the default) disables it entirely, preserving
    # the zero-config local workflow; a positive value installs
    # the in-memory limiter (see app.core.rate_limit for the
    # single-process boundary).
    rate_limit_per_minute: int = 0
    # Optional CORS allowlist for browser clients.  Empty (the
    # default) installs no CORS middleware at all, preserving
    # the zero-config local workflow; a non-empty value is a
    # comma-separated string or a tuple/list of exact origins,
    # normalized to a tuple of exact origins in __post_init__
    # (wildcards rejected: responses are credentialed, see
    # app.core.cors).
    cors_origins: tuple[str, ...] | list[str] | str = ()
    # Grace period for in-flight agent runs at lifespan
    # shutdown: runs get this long to finish before they are
    # cancelled and resources (MCP, model client, repository)
    # close.  0 cancels immediately; the default 30s matches a
    # typical orchestrator termination grace window.
    shutdown_timeout_seconds: float = 30.0

    def __post_init__(self) -> None:
        normalized_mode = self.model_mode.strip().lower()
        if normalized_mode not in VALID_MODEL_MODES:
            raise ValueError(
                f"model_mode must be one of {sorted(VALID_MODEL_MODES)}"
            )
        # model_timeout_seconds, model_max_attempts, and
        # model_retry_backoff_seconds are validated and normalized
        # by the shared validate_model_* helpers below, the same
        # gates direct client construction uses.
        for name in (
            "tool_timeout_seconds",
            "prompt_cost_per_million",
            "completion_cost_per_million",
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not math.isfinite(value):
                raise ValueError(f"{name} must be a finite number")
        for name in (
            "max_agent_steps",
            "max_tool_calls_per_turn",
            "max_tool_result_chars",
            "max_tool_argument_chars",
            "approval_ttl_seconds",
            "idempotency_retention_seconds",
            "retention_days",
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{name} must be an integer")
        object.__setattr__(
            self,
            "model_timeout_seconds",
            validate_model_timeout_seconds(self.model_timeout_seconds),
        )
        object.__setattr__(
            self,
            "model_max_attempts",
            validate_model_max_attempts(self.model_max_attempts),
        )
        object.__setattr__(
            self,
            "model_retry_backoff_seconds",
            validate_model_retry_backoff_seconds(
                self.model_retry_backoff_seconds
            ),
        )
        object.__setattr__(
            self,
            "rate_limit_per_minute",
            validate_rate_limit_per_minute(self.rate_limit_per_minute),
        )
        object.__setattr__(
            self,
            "cors_origins",
            validate_cors_origins(self.cors_origins),
        )
        object.__setattr__(
            self,
            "shutdown_timeout_seconds",
            validate_shutdown_timeout_seconds(
                self.shutdown_timeout_seconds
            ),
        )
        if not 0 < self.tool_timeout_seconds <= 300:
            raise ValueError("tool_timeout_seconds must be between 0 and 300")
        if not math.isfinite(self.prompt_cost_per_million) or (
            self.prompt_cost_per_million < 0
        ):
            raise ValueError(
                "prompt_cost_per_million must be a finite non-negative number"
            )
        if not math.isfinite(self.completion_cost_per_million) or (
            self.completion_cost_per_million < 0
        ):
            raise ValueError(
                "completion_cost_per_million must be a finite non-negative number"
            )
        if not 1 <= self.max_agent_steps <= 20:
            raise ValueError("max_agent_steps must be between 1 and 20")
        if not 1 <= self.max_tool_calls_per_turn <= 32:
            raise ValueError(
                "max_tool_calls_per_turn must be between 1 and 32"
            )
        if not 512 <= self.max_tool_result_chars <= 1_000_000:
            raise ValueError(
                "max_tool_result_chars must be between 512 and 1000000"
            )
        if not 512 <= self.max_tool_argument_chars <= 1_000_000:
            raise ValueError(
                "max_tool_argument_chars must be between 512 and 1000000"
            )
        if not 1 <= self.approval_ttl_seconds <= 2_592_000:
            raise ValueError(
                "approval_ttl_seconds must be between 1 and 2592000"
            )
        if not 1 <= self.idempotency_retention_seconds <= 31_536_000:
            raise ValueError(
                "idempotency_retention_seconds must be between 1 "
                "and 31536000"
            )
        if not 0 <= self.retention_days <= MAX_RETENTION_DAYS:
            raise ValueError(
                "retention_days must be between 0 and "
                f"{MAX_RETENTION_DAYS}"
            )
        normalized_orchestrator = self.orchestrator.strip().lower()
        if normalized_orchestrator not in VALID_ORCHESTRATORS:
            raise ValueError(
                "orchestrator must be one of "
                f"{sorted(VALID_ORCHESTRATORS)}"
            )
        object.__setattr__(self, "model_mode", normalized_mode)
        # A blank key means "no key configured" (mock fallback);
        # a present key must pass the same control-character gate
        # as direct client construction, in every mode, so a bad
        # value fails at configuration time instead of later in
        # header framing.
        object.__setattr__(
            self,
            "model_api_key",
            validate_model_api_key(self.model_api_key)
            if self.model_api_key and self.model_api_key.strip()
            else None,
        )
        # A blank token means "authentication disabled"; a present
        # one must be header-safe or every request would fail.
        object.__setattr__(
            self,
            "api_token",
            validate_api_token(self.api_token)
            if self.api_token and self.api_token.strip()
            else None,
        )
        for name in (
            "model_base_url",
            "model_name",
            "database_path",
            "knowledge_dir",
        ):
            value = getattr(self, name).strip()
            if not value:
                raise ValueError(f"{name} must not be blank")
            object.__setattr__(self, name, value)
        object.__setattr__(
            self, "model_name", validate_model_name(self.model_name)
        )
        object.__setattr__(
            self, "model_base_url", self.model_base_url.rstrip("/")
        )
        if not self.model_base_url:
            raise ValueError("model_base_url must not be blank")
        if self.effective_model_mode == "real":
            # A key is configured and will be sent to this URL:
            # reject anything that would leak or misdirect it
            # before real mode starts.  Mock mode and the no-key
            # fallback never send the key, so they stay permissive.
            object.__setattr__(
                self,
                "model_base_url",
                validate_model_base_url(self.model_base_url),
            )
        object.__setattr__(self, "orchestrator", normalized_orchestrator)

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        source = os.environ if env is None else env
        mode = source.get("AGENT_MODEL_MODE", "auto").strip().lower() or "auto"
        api_key = source.get("AGENT_MODEL_API_KEY") or None
        return cls(
            model_mode=mode,
            model_api_key=api_key,
            model_base_url=source.get("AGENT_MODEL_BASE_URL")
            or DEFAULT_MODEL_BASE_URL,
            model_name=source.get("AGENT_MODEL_NAME") or DEFAULT_MODEL_NAME,
            model_timeout_seconds=_read_positive_float(
                source, "AGENT_MODEL_TIMEOUT_SECONDS", 30.0
            ),
            model_max_attempts=_read_bounded_int(
                source, "AGENT_MODEL_MAX_ATTEMPTS", 3, 1, 5
            ),
            model_retry_backoff_seconds=_read_bounded_float(
                source,
                "AGENT_MODEL_RETRY_BACKOFF_SECONDS",
                0.25,
                0,
                10,
            ),
            tool_timeout_seconds=_read_positive_float(
                source,
                "AGENT_TOOL_TIMEOUT_SECONDS",
                10.0,
            ),
            prompt_cost_per_million=_read_nonnegative_float(
                source,
                "AGENT_PROMPT_COST_PER_MILLION",
                0.50,
            ),
            completion_cost_per_million=_read_nonnegative_float(
                source,
                "AGENT_COMPLETION_COST_PER_MILLION",
                1.50,
            ),
            max_agent_steps=_read_bounded_int(
                source, "AGENT_AGENT_MAX_STEPS", 6, 1, 20
            ),
            max_tool_calls_per_turn=_read_bounded_int(
                source, "AGENT_MAX_TOOL_CALLS_PER_TURN", 8, 1, 32
            ),
            max_tool_result_chars=_read_bounded_int(
                source,
                "AGENT_MAX_TOOL_RESULT_CHARS",
                20_000,
                512,
                1_000_000,
            ),
            max_tool_argument_chars=_read_bounded_int(
                source,
                "AGENT_MAX_TOOL_ARGUMENT_CHARS",
                20_000,
                512,
                1_000_000,
            ),
            approval_ttl_seconds=_read_bounded_int(
                source,
                "AGENT_APPROVAL_TTL_SECONDS",
                86_400,
                1,
                2_592_000,
            ),
            idempotency_retention_seconds=_read_bounded_int(
                source,
                "AGENT_IDEMPOTENCY_RETENTION_SECONDS",
                2_592_000,
                1,
                31_536_000,
            ),
            retention_days=_read_bounded_int(
                source,
                "AGENT_RETENTION_DAYS",
                0,
                0,
                MAX_RETENTION_DAYS,
            ),
            database_path=source.get("AGENT_DATABASE_PATH") or "data/agent.db",
            knowledge_dir=source.get("AGENT_KNOWLEDGE_DIR") or "docs/knowledge",
            orchestrator=source.get("AGENT_ORCHESTRATOR") or "manual",
            api_token=source.get("AGENT_API_TOKEN") or None,
            rate_limit_per_minute=_read_bounded_int(
                source,
                "AGENT_RATE_LIMIT_PER_MINUTE",
                0,
                0,
                MAX_RATE_LIMIT_PER_MINUTE,
            ),
            cors_origins=source.get("AGENT_CORS_ORIGINS") or "",
            shutdown_timeout_seconds=_read_bounded_float(
                source,
                "AGENT_SHUTDOWN_TIMEOUT_SECONDS",
                30.0,
                0,
                MAX_SHUTDOWN_TIMEOUT_SECONDS,
            ),
        )

    @property
    def effective_model_mode(self) -> str:
        if self.model_mode == "mock":
            return "mock"
        if self.model_api_key:
            return "real"
        return "mock"

    @property
    def fell_back_to_mock(self) -> bool:
        return self.model_mode in {"auto", "real"} and not self.model_api_key

    @property
    def database_file(self) -> Path:
        return Path(self.database_path)

    @property
    def knowledge_path(self) -> Path:
        return Path(self.knowledge_dir)
