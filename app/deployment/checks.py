"""Offline deployment-invariant checks and HTTP smoke probes."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, Field

_DOCKER_ENV_SECRET = re.compile(
    r"(?im)^\s*(?:ENV|ARG)\s+[^\n]*"
    r"(?:API_KEY|PASSWORD|SECRET|TOKEN)\s*=\s*(?!\$\{)\S+"
)
_REQUIRED_DOCKERIGNORE = {
    ".git",
    ".env",
    ".env.*",
    ".venv",
    ".venv-learning",
    "data",
    "tests",
    "*.muse-github-snapshot-sync.json",
}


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


def validate_deployment_files(root: str | Path) -> ValidationReport:
    base = Path(root)
    dockerfile = _read_text(base / "Dockerfile")
    compose = _read_text(base / "compose.yaml")
    dockerignore = _read_text(base / ".dockerignore")
    checks: list[CheckResult] = []

    docker_text = dockerfile or ""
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
        and not _DOCKER_ENV_SECRET.search(docker_text),
        "no credential values are encoded in ENV or ARG",
        "credential-like literal found in ENV or ARG",
    )

    compose_text = compose or ""
    environment_lines = [
        line
        for line in compose_text.splitlines()
        if re.match(
            r"^\s+AGENT_(?:MODEL|TOOL|PROMPT|COMPLETION|ORCHESTRATOR)"
            r"[A-Z0-9_]*:",
            line,
        )
    ]
    _file_check(
        checks,
        "compose.localhost_binding",
        '"127.0.0.1:8000:8000"' in compose_text,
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
        bool(environment_lines)
        and all("${" in line for line in environment_lines),
        "application and model settings use runtime environment references",
        "one or more application settings are literals",
    )

    ignore_entries = {
        line.strip()
        for line in (dockerignore or "").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    _file_check(
        checks,
        "dockerignore.sensitive_build_context",
        dockerignore is not None
        and _REQUIRED_DOCKERIGNORE.issubset(ignore_entries),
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
        try:
            health_response = await client.get(
                f"{normalized}/health",
                timeout=timeout_seconds,
            )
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
        if health_response.status_code == 200:
            try:
                health = health_response.json()
            except ValueError:
                health = None
            if isinstance(health, dict):
                raw_mode = health.get("mode")
                mode = raw_mode if isinstance(raw_mode, str) else None
                tools = health.get("tools")
                health_ok = (
                    health.get("status") == "ok"
                    and isinstance(tools, list)
                    and "calculator" in tools
                )
        checks.append(
            CheckResult(
                name="health",
                passed=health_ok,
                detail=(
                    "health endpoint reports ok with calculator"
                    if health_ok
                    else "health endpoint returned an invalid response"
                ),
            )
        )

        agent_ok = False
        agent_detail = "Agent probe skipped after health failure"
        if health_ok:
            try:
                agent_response = await client.post(
                    f"{normalized}/agent",
                    json={"text": "calc 6*7"},
                    timeout=timeout_seconds,
                )
            except httpx.HTTPError as exc:
                agent_detail = f"agent request failed: {type(exc).__name__}"
            else:
                if agent_response.status_code == 200:
                    try:
                        payload = agent_response.json()
                    except ValueError:
                        payload = None
                    if isinstance(payload, dict) and payload.get("result") == "42":
                        agent_ok = True
                        result = "42"
                agent_detail = (
                    "Agent completed calc 6*7"
                    if agent_ok
                    else "agent endpoint did not return the expected result"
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
