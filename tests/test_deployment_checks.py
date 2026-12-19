import asyncio
import json
from pathlib import Path

import httpx

from app.deployment.__main__ import main
from app.deployment.checks import smoke_deployment, validate_deployment_files


def write_unsafe_deployment(root: Path) -> None:
    (root / "Dockerfile").write_text(
        "\n".join(
            [
                "FROM python:3.12-slim",
                "ENV AGENT_MODEL_API_KEY=fixture-placeholder",
                "USER root",
            ]
        ),
        encoding="utf-8",
    )
    (root / "compose.yaml").write_text(
        "\n".join(
            [
                "services:",
                "  agent:",
                "    ports:",
                '      - "0.0.0.0:8000:8000"',
                "    environment:",
                "      AGENT_MODEL_API_KEY: fixture-placeholder",
                "    read_only: false",
            ]
        ),
        encoding="utf-8",
    )
    (root / ".dockerignore").write_text(".git\n", encoding="utf-8")


def test_repository_deployment_files_pass_all_invariants():
    report = validate_deployment_files(".")
    checks = {check.name: check for check in report.checks}

    assert report.passed is True
    assert checks["dockerfile.non_root"].passed is True
    assert checks["dockerfile.healthcheck"].passed is True
    assert checks["dockerfile.no_secret_literals"].passed is True
    assert checks["compose.localhost_binding"].passed is True
    assert checks["compose.named_sqlite_volume"].passed is True
    assert checks["compose.read_only_root"].passed is True
    assert checks["compose.privilege_hardening"].passed is True
    assert checks["compose.runtime_environment"].passed is True
    assert checks["dockerignore.sensitive_build_context"].passed is True


def test_unsafe_deployment_fixture_fails_static_checks(tmp_path):
    write_unsafe_deployment(tmp_path)

    report = validate_deployment_files(tmp_path)
    failed = {check.name for check in report.checks if not check.passed}

    assert report.passed is False
    assert {
        "dockerfile.non_root",
        "dockerfile.healthcheck",
        "dockerfile.no_secret_literals",
        "compose.localhost_binding",
        "compose.named_sqlite_volume",
        "compose.read_only_root",
        "compose.privilege_hardening",
        "compose.healthcheck",
        "compose.runtime_environment",
        "dockerignore.sensitive_build_context",
    }.issubset(failed)


def test_files_only_cli_returns_structured_success_and_failure(
    tmp_path,
    capsys,
):
    assert main(["--files-only", "--root", "."]) == 0
    success = json.loads(capsys.readouterr().out)
    assert success["passed"] is True

    write_unsafe_deployment(tmp_path)
    assert main(["--files-only", "--root", str(tmp_path)]) == 1
    failure = json.loads(capsys.readouterr().out)
    assert failure["passed"] is False
    assert any(not check["passed"] for check in failure["checks"])


def test_smoke_probe_checks_health_and_offline_agent_result():
    requests: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append((request.method, request.url.path))
        if request.url.path == "/health":
            return httpx.Response(
                200,
                json={
                    "status": "ok",
                    "mode": "mock",
                    "tools": ["calculator"],
                },
            )
        assert request.url.path == "/agent"
        assert json.loads(request.content) == {"text": "calc 6*7"}
        return httpx.Response(200, json={"result": "42"})

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as client:
            return await smoke_deployment(
                "http://127.0.0.1:8000/",
                http_client=client,
                timeout_seconds=1,
            )

    report = asyncio.run(exercise())

    assert report.passed is True
    assert report.health_ok is True
    assert report.agent_ok is True
    assert report.mode == "mock"
    assert report.result == "42"
    assert requests == [
        ("GET", "/health"),
        ("POST", "/agent"),
    ]


def test_failed_health_skips_agent_and_never_echoes_response_body():
    requests: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request.url.path)
        return httpx.Response(
            503,
            json={"error": {"message": "private-secret-body"}},
        )

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as client:
            return await smoke_deployment(
                "http://127.0.0.1:8000",
                http_client=client,
            )

    report = asyncio.run(exercise())

    assert report.passed is False
    assert report.health_ok is False
    assert report.agent_ok is False
    assert requests == ["/health"]
    assert "private-secret-body" not in report.model_dump_json()


def test_agent_failure_is_reported_without_raw_response_body():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/health":
            return httpx.Response(
                200,
                json={"status": "ok", "tools": ["calculator"]},
            )
        return httpx.Response(
            500,
            json={"error": {"message": "private-agent-body"}},
        )

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as client:
            return await smoke_deployment(
                "http://127.0.0.1:8000",
                http_client=client,
            )

    report = asyncio.run(exercise())

    assert report.health_ok is True
    assert report.agent_ok is False
    assert report.passed is False
    assert "private-agent-body" not in report.model_dump_json()


def test_network_error_and_invalid_url_are_structured():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("private endpoint", request=request)

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(handler)
        ) as client:
            failed = await smoke_deployment(
                "http://127.0.0.1:8000",
                http_client=client,
            )
        invalid = await smoke_deployment("ftp://example.invalid")
        return failed, invalid

    failed, invalid = asyncio.run(exercise())

    assert failed.passed is False
    assert failed.checks[0].detail == "health request failed: ConnectError"
    assert invalid.passed is False
    assert invalid.checks[0].name == "base_url"
    assert invalid.checks[0].passed is False


def test_cli_rejects_non_positive_timeout():
    assert main(["--base-url", "http://127.0.0.1:8000", "--timeout", "0"]) == 2
