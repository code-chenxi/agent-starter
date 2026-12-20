"""Typed environment configuration with an offline-first fallback."""

from __future__ import annotations

import ipaddress
import math
from numbers import Integral, Real
import os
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
    knowledge_dir: str = "knowledge"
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
            knowledge_dir=source.get("AGENT_KNOWLEDGE_DIR") or "knowledge",
            orchestrator=source.get("AGENT_ORCHESTRATOR") or "manual",
            api_token=source.get("AGENT_API_TOKEN") or None,
            rate_limit_per_minute=_read_bounded_int(
                source,
                "AGENT_RATE_LIMIT_PER_MINUTE",
                0,
                0,
                MAX_RATE_LIMIT_PER_MINUTE,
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
