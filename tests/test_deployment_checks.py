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


def copy_repository_deployment(root: Path) -> Path:
    for name in ("Dockerfile", "compose.yaml", ".dockerignore"):
        (root / name).write_text(
            Path(name).read_text(encoding="utf-8"), encoding="utf-8"
        )
    return root


def check_passed(root: Path, name: str) -> bool:
    report = validate_deployment_files(root)
    return {check.name: check.passed for check in report.checks}[name]


def mutate_compose(root: Path, old: str, new: str) -> None:
    path = root / "compose.yaml"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


_LOCALHOST_PORT = '- "127.0.0.1:8000:8000"'


def test_compose_non_localhost_bindings_fail_despite_comments(tmp_path):
    mutations = [
        # The localhost string only survives inside a comment.
        '- "0.0.0.0:8000:8000" # "127.0.0.1:8000:8000"',
        '- "8000:8000" # "127.0.0.1:8000:8000"',
        # An extra public port next to the required localhost one.
        _LOCALHOST_PORT + '\n      - "0.0.0.0:9000:8000"',
        # Long syntax publishing on all interfaces.
        '- target: 8000\n        published: "8000"\n'
        '        host_ip: 0.0.0.0 # "127.0.0.1:8000:8000"',
        '- target: 8000\n        published: "8000"',
    ]
    for index, replacement in enumerate(mutations):
        root = tmp_path / str(index)
        root.mkdir()
        copy_repository_deployment(root)
        mutate_compose(root, _LOCALHOST_PORT, replacement)
        assert check_passed(root, "compose.localhost_binding") is False, index


def test_compose_localhost_binding_legitimate_forms_pass(tmp_path):
    mutations = [
        "- '127.0.0.1:8000:8000'",
        "- 127.0.0.1:8000:8000",
        '- target: 8000\n        published: "8000"\n'
        "        host_ip: 127.0.0.1",
        _LOCALHOST_PORT + '\n      - "127.0.0.1:9000:9000"',
    ]
    for index, replacement in enumerate(mutations):
        root = tmp_path / str(index)
        root.mkdir()
        copy_repository_deployment(root)
        mutate_compose(root, _LOCALHOST_PORT, replacement)
        assert check_passed(root, "compose.localhost_binding") is True, index

    flow_root = tmp_path / "flow"
    flow_root.mkdir()
    copy_repository_deployment(flow_root)
    mutate_compose(
        flow_root,
        'ports:\n      - "127.0.0.1:8000:8000"',
        'ports: ["127.0.0.1:8000:8000"]',
    )
    assert check_passed(flow_root, "compose.localhost_binding") is True

    host_root = tmp_path / "host-network"
    host_root.mkdir()
    copy_repository_deployment(host_root)
    mutate_compose(
        host_root,
        "read_only: true",
        "network_mode: host\n    read_only: true",
    )
    assert check_passed(host_root, "compose.localhost_binding") is False


def rewrite_environment_as_list(root: Path, api_key_entry: str | None) -> None:
    path = root / "compose.yaml"
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("AGENT_") and ":" in stripped:
            key, value = stripped.split(":", 1)
            if key == "AGENT_MODEL_API_KEY" and api_key_entry is not None:
                lines.append(f"      {api_key_entry}")
            else:
                lines.append(f"      - {key}={value.strip()}")
        else:
            lines.append(line)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_compose_list_form_environment_literal_key_fails(tmp_path):
    copy_repository_deployment(tmp_path)
    rewrite_environment_as_list(
        tmp_path, "- AGENT_MODEL_API_KEY=fixture-literal"
    )
    assert check_passed(tmp_path, "compose.runtime_environment") is False


def test_compose_list_form_environment_references_pass(tmp_path):
    copy_repository_deployment(tmp_path)
    rewrite_environment_as_list(tmp_path, None)
    assert check_passed(tmp_path, "compose.runtime_environment") is True
    assert validate_deployment_files(tmp_path).passed is True


def test_compose_list_form_environment_pass_through_key_passes(tmp_path):
    copy_repository_deployment(tmp_path)
    rewrite_environment_as_list(tmp_path, "- AGENT_MODEL_API_KEY")
    assert check_passed(tmp_path, "compose.runtime_environment") is True


def test_compose_mapping_literal_key_fails_despite_comment_reference(tmp_path):
    copy_repository_deployment(tmp_path)
    path = tmp_path / "compose.yaml"
    lines = [
        "      AGENT_MODEL_API_KEY: fixture-literal"
        " # ${AGENT_MODEL_API_KEY}"
        if line.strip().startswith("AGENT_MODEL_API_KEY:")
        else line
        for line in path.read_text(encoding="utf-8").splitlines()
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert check_passed(tmp_path, "compose.runtime_environment") is False


def test_dockerignore_negations_reincluding_sensitive_paths_fail(tmp_path):
    for index, negation in enumerate(
        ["!.env", "!.env.*", "!.env.local", "!**/.env", "!.git", "!data"]
    ):
        root = tmp_path / str(index)
        root.mkdir()
        copy_repository_deployment(root)
        path = root / ".dockerignore"
        path.write_text(
            path.read_text(encoding="utf-8") + negation + "\n",
            encoding="utf-8",
        )
        assert (
            check_passed(root, "dockerignore.sensitive_build_context")
            is False
        ), negation


def test_dockerignore_non_sensitive_negation_and_equivalents_pass(tmp_path):
    copy_repository_deployment(tmp_path)
    path = tmp_path / ".dockerignore"
    # Re-including only the example file keeps real env files excluded,
    # and a negation followed by a later exclusion stays excluded.
    path.write_text(
        path.read_text(encoding="utf-8") + "!.env.example\n!.env\n.env\n",
        encoding="utf-8",
    )
    assert check_passed(tmp_path, "dockerignore.sensitive_build_context") is True

    equivalent = tmp_path / "equivalent"
    equivalent.mkdir()
    copy_repository_deployment(equivalent)
    equivalent_path = equivalent / ".dockerignore"
    equivalent_path.write_text(
        equivalent_path.read_text(encoding="utf-8").replace(
            ".env\n.env.*\n", ".env*\n"
        ),
        encoding="utf-8",
    )
    assert (
        check_passed(equivalent, "dockerignore.sensitive_build_context")
        is True
    )


def test_dockerfile_space_form_and_continuation_secrets_fail(tmp_path):
    additions = [
        "ENV AGENT_MODEL_API_KEY fixture-literal",
        "env AGENT_MODEL_API_KEY fixture-literal",
        "ENV OTHER=1 \\\n    AGENT_MODEL_API_KEY=fixture-literal",
        "ARG OTHER=1 \\\n    AGENT_MODEL_TOKEN=fixture-literal",
        "ENV AGENT_MODEL_API_KEY = fixture-literal",
        "ENV AGENT_MODEL_API_KEY= fixture-literal",
    ]
    for index, addition in enumerate(additions):
        root = tmp_path / str(index)
        root.mkdir()
        copy_repository_deployment(root)
        path = root / "Dockerfile"
        path.write_text(
            path.read_text(encoding="utf-8") + "\n" + addition + "\n",
            encoding="utf-8",
        )
        assert check_passed(root, "dockerfile.no_secret_literals") is False, (
            addition
        )


def test_dockerfile_secret_variable_references_pass(tmp_path):
    additions = [
        "ENV AGENT_MODEL_API_KEY=${AGENT_MODEL_API_KEY}",
        "ENV AGENT_MODEL_API_KEY=$AGENT_MODEL_API_KEY",
        'ENV AGENT_MODEL_API_KEY="${AGENT_MODEL_API_KEY}"',
        "ENV AGENT_MODEL_API_KEY ${AGENT_MODEL_API_KEY}",
        "ARG AGENT_MODEL_API_KEY",
        "ENV AGENT_MODEL_API_KEY=",
        "# ENV AGENT_MODEL_API_KEY=fixture-literal",
    ]
    for index, addition in enumerate(additions):
        root = tmp_path / str(index)
        root.mkdir()
        copy_repository_deployment(root)
        path = root / "Dockerfile"
        path.write_text(
            path.read_text(encoding="utf-8") + "\n" + addition + "\n",
            encoding="utf-8",
        )
        assert check_passed(root, "dockerfile.no_secret_literals") is True, (
            addition
        )
