"""Offline deployment-invariant checks and HTTP smoke probes."""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, Field

_SECRET_KEY = re.compile(r"(?:API_KEY|PASSWORD|SECRET|TOKEN)", re.IGNORECASE)
_VARIABLE_REFERENCE = re.compile(r"\$\{[^}]*\}|\$[A-Za-z_][A-Za-z0-9_]*")
# Representative sensitive paths that must stay out of the build context.
# Checking effective exclusion (in .dockerignore order, negations included)
# instead of literal required entries means equivalent patterns such as
# ".env*" pass while a later "!.env" correctly fails.
_SENSITIVE_BUILD_CONTEXT_PATHS = (
    ".git",
    ".git/config",
    ".env",
    ".env.local",
    ".env.production",
    ".venv",
    ".venv/bin/python",
    ".venv-learning",
    ".venv-learning/bin/python",
    "data",
    "data/agent.db",
    "tests",
    "tests/test_app.py",
    "snapshot.muse-github-snapshot-sync.json",
)
# Mapping form (KEY: value), list form (- KEY=value) and flow form
# ({KEY: value}) for the checked application settings. The lookbehind
# keeps the variable name inside a ${...} reference from matching as an
# assignment of its own.
_COMPOSE_ENV_SETTING = re.compile(
    r"(?<!\$\{)(?:^|[\s\-{,])[\"']?"
    r"(AGENT_(?:MODEL|TOOL|PROMPT|COMPLETION|ORCHESTRATOR)[A-Z0-9_]*)"
    r"[\"']?\s*[:=]\s*([^\n,}#]*)",
    re.MULTILINE,
)
_COMPOSE_ENV_PASS_THROUGH = re.compile(
    r"^\s*-\s*[\"']?"
    r"AGENT_(?:MODEL|TOOL|PROMPT|COMPLETION|ORCHESTRATOR)[A-Z0-9_]*"
    r"[\"']?\s*$",
    re.MULTILINE,
)
_LOCALHOST_IPS = {"127.0.0.1", "::1"}

# Hard ceiling on one smoke-probe response body.  The probe target
# is operator-supplied and may be misconfigured or hostile, so the
# body is streamed and counted as it arrives instead of being
# materialized whole by response.json().  64 KiB is far above the
# real health/agent payloads (a status, a tool list, "42").
MAX_SMOKE_RESPONSE_BYTES = 64 * 1024


class _SmokeResponseTooLarge(Exception):
    """A probe body exceeded MAX_SMOKE_RESPONSE_BYTES."""


async def _read_bounded_json(response: httpx.Response) -> Any:
    """Read and parse a probe body under the size limit.

    Decoded bytes are counted chunk by chunk (``aiter_bytes``
    undoes content-encoding), so compressed bodies are bounded by
    their expanded size and reading stops the moment the limit is
    exceeded.  Raises _SmokeResponseTooLarge past the limit;
    ValueError/RecursionError from parsing propagate to the caller
    for structured reporting.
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
            and declared_bytes > MAX_SMOKE_RESPONSE_BYTES
        ):
            raise _SmokeResponseTooLarge
    chunks: list[bytes] = []
    received = 0
    async for chunk in response.aiter_bytes():
        received += len(chunk)
        if received > MAX_SMOKE_RESPONSE_BYTES:
            raise _SmokeResponseTooLarge
        chunks.append(chunk)
    return json.loads(b"".join(chunks))


class CheckResult(BaseModel):
    name: str
    passed: bool
    detail: str


class ValidationReport(BaseModel):
    root: str
    passed: bool
    checks: list[CheckResult] = Field(default_factory=list)


class SmokeReport(BaseModel):
    base_url: str
    passed: bool
    health_ok: bool
    agent_ok: bool
    mode: str | None = None
    result: str | None = None
    checks: list[CheckResult] = Field(default_factory=list)


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def _file_check(
    checks: list[CheckResult],
    name: str,
    condition: bool,
    passed_detail: str,
    failed_detail: str,
) -> None:
    checks.append(
        CheckResult(
            name=name,
            passed=condition,
            detail=passed_detail if condition else failed_detail,
        )
    )


def _dockerfile_logical_lines(text: str) -> list[str]:
    """Join backslash continuations and drop comment/blank lines."""
    lines: list[str] = []
    buffer = ""
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        line = raw.rstrip()
        if line.endswith("\\") and not line.endswith("\\\\"):
            buffer += line[:-1] + " "
            continue
        buffer += line
        lines.append(buffer)
        buffer = ""
    if buffer:
        lines.append(buffer)
    return lines


def _is_literal_secret_value(value: str) -> bool:
    """True when a credential value has literal content beyond references."""
    without_references = _VARIABLE_REFERENCE.sub("", value)
    return bool(without_references.strip(" \t\"'"))


def _dockerfile_has_secret_literal(text: str) -> bool:
    for line in _dockerfile_logical_lines(text):
        match = re.match(r"^\s*(ENV|ARG)\b\s*(.*)$", line, re.IGNORECASE)
        if not match:
            continue
        instruction, rest = match.group(1).upper(), match.group(2)
        try:
            tokens = shlex.split(rest, posix=True)
        except ValueError:
            tokens = rest.split()
        if not tokens:
            continue
        assignments: list[list[str]] = []
        if instruction == "ENV" and "=" not in tokens[0]:
            # Legacy form: ENV KEY value with spaces (value may itself
            # contain spaces and runs to the end of the instruction).
            assignments.append([tokens[0], " ".join(tokens[1:])])
        else:
            for token in tokens:
                if "=" in token:
                    key, value = token.split("=", 1)
                    assignments.append([key, value])
                elif assignments:
                    # "KEY= value" style spacing: the stray token is the
                    # value of the preceding assignment, not a new key.
                    assignments[-1][1] = (
                        f"{assignments[-1][1]} {token}".strip()
                    )
                else:
                    assignments.append([token, ""])
        for key, value in assignments:
            if _SECRET_KEY.search(key) and _is_literal_secret_value(value):
                return True
    return False


def _strip_yaml_comment(line: str) -> str:
    """Remove a YAML comment, respecting quoted scalars."""
    in_single = False
    in_double = False
    index = 0
    while index < len(line):
        char = line[index]
        if in_single:
            if char == "'":
                if index + 1 < len(line) and line[index + 1] == "'":
                    index += 2
                    continue
                in_single = False
        elif in_double:
            if char == "\\":
                index += 2
                continue
            if char == '"':
                in_double = False
        elif char in "'\"" and (
            index == 0 or line[index - 1] in " \t:-[{,"
        ):
            if char == "'":
                in_single = True
            else:
                in_double = True
        elif char == "#" and (index == 0 or line[index - 1] in " \t"):
            return line[:index].rstrip()
        index += 1
    return line


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _parse_short_port(content: str) -> tuple[str | None, str | None, str | None]:
    """Parse a Compose short-syntax port into (host_ip, published, target)."""
    text = _unquote(content.strip())
    text = re.sub(r"/(?:tcp|udp|sctp)$", "", text, flags=re.IGNORECASE)
    if text.startswith("["):
        closing = text.find("]")
        if closing == -1:
            return (text, None, None)
        host_ip = text[1:closing]
        rest = text[closing + 1 :].lstrip(":").split(":")
        published = rest[0] if rest and rest[0] else None
        target = rest[1] if len(rest) > 1 else None
        return (host_ip, published, target)
    parts = text.split(":")
    if len(parts) == 1:
        return (None, None, parts[0])
    if len(parts) == 2:
        return (None, parts[0], parts[1])
    return (":".join(parts[:-2]), parts[-2], parts[-1])


def _compose_published_ports(
    text: str,
) -> list[tuple[str | None, str | None, str | None]]:
    """Collect published ports from short- and long-syntax ports blocks."""
    lines = text.splitlines()
    entries: list[tuple[str | None, str | None, str | None]] = []
    index = 0
    while index < len(lines):
        header = re.match(r"^(\s*)ports\s*:\s*(.*)$", lines[index])
        if not header:
            index += 1
            continue
        indent = len(header.group(1))
        rest = header.group(2).strip()
        index += 1
        if rest:
            # Flow form: ports: ["127.0.0.1:8000:8000"]
            for item in re.findall(r'"([^"]+)"|\'([^\']+)\'|([^,\[\]\s]+)', rest):
                entries.append(_parse_short_port(next(g for g in item if g)))
            continue
        current: dict[str, str] | None = None

        def flush() -> None:
            if current is not None:
                entries.append(
                    (
                        current.get("host_ip"),
                        current.get("published"),
                        current.get("target"),
                    )
                )

        while index < len(lines):
            line = lines[index]
            if not line.strip():
                index += 1
                continue
            if len(line) - len(line.lstrip()) <= indent:
                break
            item = re.match(r"^\s*-\s+(.*)$", line)
            if item:
                flush()
                current = None
                content = item.group(1).strip()
                key_value = re.match(
                    r"^(target|published|host_ip|protocol|mode)\s*:\s*(.*)$",
                    content,
                )
                if key_value:
                    current = {
                        key_value.group(1): _unquote(key_value.group(2))
                    }
                else:
                    entries.append(_parse_short_port(content))
            else:
                key_value = re.match(
                    r"^\s*(target|published|host_ip|protocol|mode)\s*:\s*(.*)$",
                    line,
                )
                if key_value and current is not None:
                    current[key_value.group(1)] = _unquote(key_value.group(2))
            index += 1
        flush()
    return entries


def _compose_localhost_binding_ok(text: str) -> bool:
    if re.search(r"(?m)^\s*network_mode\s*:\s*[\"']?host\b", text):
        return False
    entries = _compose_published_ports(text)
    if not entries:
        return False
    has_required = ("127.0.0.1", "8000", "8000") in entries
    all_localhost = all(host_ip in _LOCALHOST_IPS for host_ip, _, _ in entries)
    return has_required and all_localhost


def _compose_runtime_environment_ok(text: str) -> bool:
    values = [match.group(2).strip() for match in _COMPOSE_ENV_SETTING.finditer(text)]
    pass_through = _COMPOSE_ENV_PASS_THROUGH.findall(text)
    if not values and not pass_through:
        return False
    for value in values:
        unquoted = _unquote(value)
        if unquoted in {"", "null", "~"}:
            continue
        if "${" in unquoted or re.search(r"\$[A-Za-z_]", unquoted):
            continue
        return False
    return True


def _dockerignore_pattern_matches(pattern: str, path: str) -> bool:
    pattern = pattern.strip().lstrip("/").rstrip("/")
    if not pattern:
        return False
    regex_parts: list[str] = []
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            regex_parts.append("(?:.*/)?")
            index += 3
        elif pattern.startswith("/**", index) and index + 3 == len(pattern):
            regex_parts.append("(?:/.*)?")
            index += 3
        elif pattern.startswith("**", index):
            regex_parts.append(".*")
            index += 2
        elif pattern[index] == "*":
            regex_parts.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            regex_parts.append("[^/]")
            index += 1
        elif pattern[index] == "[":
            closing = pattern.find("]", index + 1)
            if closing == -1:
                regex_parts.append(re.escape(pattern[index]))
                index += 1
            else:
                inner = pattern[index + 1 : closing]
                if inner.startswith("!"):
                    inner = "^" + inner[1:]
                regex_parts.append(f"[{inner}]")
                index = closing + 1
        elif pattern[index] == "\\" and index + 1 < len(pattern):
            regex_parts.append(re.escape(pattern[index + 1]))
            index += 2
        else:
            regex_parts.append(re.escape(pattern[index]))
            index += 1
    regex = re.compile("^" + "".join(regex_parts) + "$")
    parts = path.split("/")
    # A pattern matching a parent directory excludes everything under it.
    return any(
        regex.match("/".join(parts[:count]))
        for count in range(1, len(parts) + 1)
    )


def _dockerignore_excludes_sensitive(text: str | None) -> bool:
    if text is None:
        return False
    rules: list[tuple[bool, str]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        negated = False
        if line.startswith("!"):
            negated = True
            line = line[1:].strip()
        elif line.startswith(("\\!", "\\#")):
            line = line[1:]
        if line:
            rules.append((negated, line))
    for path in _SENSITIVE_BUILD_CONTEXT_PATHS:
        excluded = False
        for negated, pattern in rules:
            if _dockerignore_pattern_matches(pattern, path):
                excluded = not negated
        if not excluded:
            return False
    return True


def validate_deployment_files(root: str | Path) -> ValidationReport:
    base = Path(root)
    dockerfile = _read_text(base / "Dockerfile")
    compose = _read_text(base / "compose.yaml")
    dockerignore = _read_text(base / ".dockerignore")
    checks: list[CheckResult] = []

    docker_text = "\n".join(_dockerfile_logical_lines(dockerfile or ""))
    users = re.findall(r"(?im)^\s*USER\s+(\S+)\s*$", docker_text)
    _file_check(
        checks,
        "dockerfile.base",
        bool(re.search(r"(?im)^FROM\s+python:3\.12-slim", docker_text)),
        "Python 3.12 slim base is explicit",
        "missing explicit Python 3.12 slim base",
    )
    _file_check(
        checks,
        "dockerfile.non_root",
        bool(users) and users[-1].lower() not in {"root", "0"},
        "final image process runs as a non-root user",
        "final image user is root or missing",
    )
    _file_check(
        checks,
        "dockerfile.healthcheck",
        bool(re.search(r"(?im)^HEALTHCHECK\b", docker_text)),
        "image health check is defined",
        "image health check is missing",
    )
    _file_check(
        checks,
        "dockerfile.no_secret_literals",
        dockerfile is not None
        and not _dockerfile_has_secret_literal(dockerfile),
        "no credential values are encoded in ENV or ARG",
        "credential-like literal found in ENV or ARG",
    )

    compose_text = "\n".join(
        _strip_yaml_comment(line) for line in (compose or "").splitlines()
    )
    _file_check(
        checks,
        "compose.localhost_binding",
        _compose_localhost_binding_ok(compose_text),
        "published Agent port is bound to 127.0.0.1",
        "Agent port is not explicitly bound to 127.0.0.1",
    )
    _file_check(
        checks,
        "compose.named_sqlite_volume",
        "agent-data:/data" in compose_text
        and bool(re.search(r"(?m)^\s{2}agent-data:\s*$", compose_text)),
        "named agent-data volume persists /data",
        "named SQLite volume mapping is incomplete",
    )
    _file_check(
        checks,
        "compose.read_only_root",
        bool(re.search(r"(?m)^\s+read_only:\s*true\s*$", compose_text)),
        "container root filesystem is read-only",
        "container root filesystem is not read-only",
    )
    _file_check(
        checks,
        "compose.privilege_hardening",
        "no-new-privileges:true" in compose_text
        and bool(re.search(r"(?m)^\s+cap_drop:\s*$", compose_text))
        and bool(re.search(r"(?m)^\s+-\s+ALL\s*$", compose_text)),
        "privilege escalation and Linux capabilities are removed",
        "privilege hardening is incomplete",
    )
    _file_check(
        checks,
        "compose.healthcheck",
        "healthcheck:" in compose_text and "/health" in compose_text,
        "Compose health check targets /health",
        "Compose health check is missing",
    )
    _file_check(
        checks,
        "compose.runtime_environment",
        _compose_runtime_environment_ok(compose_text),
        "application and model settings use runtime environment references",
        "one or more application settings are literals",
    )

    _file_check(
        checks,
        "dockerignore.sensitive_build_context",
        _dockerignore_excludes_sensitive(dockerignore),
        "local secrets, environments, databases, and tests are excluded",
        "required sensitive or local paths are not excluded",
    )

    return ValidationReport(
        root=str(base),
        passed=all(check.passed for check in checks),
        checks=checks,
    )


def _failed_smoke(
    base_url: str,
    checks: list[CheckResult],
    *,
    mode: str | None = None,
    result: str | None = None,
) -> SmokeReport:
    health_ok = next(
        (check.passed for check in checks if check.name == "health"),
        False,
    )
    agent_ok = next(
        (check.passed for check in checks if check.name == "agent"),
        False,
    )
    return SmokeReport(
        base_url=base_url,
        passed=health_ok and agent_ok,
        health_ok=health_ok,
        agent_ok=agent_ok,
        mode=mode,
        result=result,
        checks=checks,
    )


async def smoke_deployment(
    base_url: str,
    *,
    http_client: httpx.AsyncClient | None = None,
    timeout_seconds: float = 10.0,
) -> SmokeReport:
    normalized = base_url.rstrip("/")
    parsed = urlparse(normalized)
    checks: list[CheckResult] = []
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        checks.append(
            CheckResult(
                name="base_url",
                passed=False,
                detail="base URL must use http or https with a host",
            )
        )
        return _failed_smoke(normalized, checks)

    owns_client = http_client is None
    client = http_client or httpx.AsyncClient(timeout=timeout_seconds)
    mode: str | None = None
    result: str | None = None
    try:
        health: Any = None
        health_too_large = False
        try:
            # Stream instead of get(): the body is counted as it
            # arrives under MAX_SMOKE_RESPONSE_BYTES, and a
            # non-200 body is never read at all.
            async with client.stream(
                "GET",
                f"{normalized}/health",
                timeout=timeout_seconds,
            ) as health_response:
                if health_response.status_code == 200:
                    try:
                        health = await _read_bounded_json(health_response)
                    except _SmokeResponseTooLarge:
                        health_too_large = True
                    except (ValueError, RecursionError):
                        health = None
        except httpx.HTTPError as exc:
            checks.append(
                CheckResult(
                    name="health",
                    passed=False,
                    detail=f"health request failed: {type(exc).__name__}",
                )
            )
            checks.append(
                CheckResult(
                    name="agent",
                    passed=False,
                    detail="Agent probe skipped after health failure",
                )
            )
            return _failed_smoke(normalized, checks)

        health_ok = False
        if isinstance(health, dict):
            raw_mode = health.get("mode")
            mode = raw_mode if isinstance(raw_mode, str) else None
            tools = health.get("tools")
            health_ok = (
                health.get("status") == "ok"
                and isinstance(tools, list)
                and "calculator" in tools
            )
        if health_ok:
            health_detail = "health endpoint reports ok with calculator"
        elif health_too_large:
            health_detail = (
                "health endpoint response exceeded the "
                f"{MAX_SMOKE_RESPONSE_BYTES}-byte limit"
            )
        else:
            health_detail = "health endpoint returned an invalid response"
        checks.append(
            CheckResult(
                name="health",
                passed=health_ok,
                detail=health_detail,
            )
        )

        agent_ok = False
        agent_detail = "Agent probe skipped after health failure"
        if health_ok:
            payload: Any = None
            agent_too_large = False
            try:
                async with client.stream(
                    "POST",
                    f"{normalized}/agent",
                    json={"text": "calc 6*7"},
                    timeout=timeout_seconds,
                ) as agent_response:
                    if agent_response.status_code == 200:
                        try:
                            payload = await _read_bounded_json(
                                agent_response
                            )
                        except _SmokeResponseTooLarge:
                            agent_too_large = True
                        except (ValueError, RecursionError):
                            payload = None
            except httpx.HTTPError as exc:
                agent_detail = f"agent request failed: {type(exc).__name__}"
            else:
                if isinstance(payload, dict) and payload.get("result") == "42":
                    agent_ok = True
                    result = "42"
                if agent_ok:
                    agent_detail = "Agent completed calc 6*7"
                elif agent_too_large:
                    agent_detail = (
                        "agent endpoint response exceeded the "
                        f"{MAX_SMOKE_RESPONSE_BYTES}-byte limit"
                    )
                else:
                    agent_detail = (
                        "agent endpoint did not return the expected result"
                    )
        checks.append(
            CheckResult(
                name="agent",
                passed=agent_ok,
                detail=agent_detail,
            )
        )
    finally:
        if owns_client:
            await client.aclose()

    return _failed_smoke(
        normalized,
        checks,
        mode=mode,
        result=result,
    )
