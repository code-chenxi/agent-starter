import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_readme_links_cover_final_project_entry_points():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    readme_zh = (ROOT / "README.zh-CN.md").read_text(encoding="utf-8")

    # English README is the default; the two cross-link at the top.
    assert "[中文](README.zh-CN.md)" in readme
    assert "[English](README.md)" in readme_zh
    for target in (
        "docs/architecture.md",
        "docs/demo.md",
        "docs/weekly/README.md",
        "docs/roadmap/03-python_agent_12_week_execution_plan.md",
    ):
        assert target in readme
        assert target in readme_zh
        assert (ROOT / target).exists()
    for term in (
        "Tech stack",
        "Current capabilities",
        "Running locally",
        "Docker Compose",
        "Testing and evaluation",
        "Known limitations",
    ):
        assert term in readme
    for term in (
        "技术栈",
        "当前能力",
        "本地启动",
        "Docker Compose",
        "测试与评估",
        "已知限制",
    ):
        assert term in readme_zh


def test_architecture_and_demo_cover_required_boundaries():
    architecture = (ROOT / "docs/architecture.md").read_text(encoding="utf-8")
    demo = (ROOT / "docs/demo.md").read_text(encoding="utf-8")

    assert "```mermaid" in architecture
    for boundary in ("ModelClient", "ToolRegistry", "SQLite", "RAG", "MCP"):
        assert boundary in architecture
    for surface in (
        "/health",
        "/agent",
        "/agent/stream",
        "approvals",
        "/knowledge/query",
        "app.mcp",
        "AGENT_ORCHESTRATOR=langgraph",
        "app.deployment",
    ):
        assert surface in demo


def test_week12_reports_match_current_fixed_evaluation_baselines():
    week6 = json.loads(
        (ROOT / "docs/reports/week6-baseline.json").read_text(encoding="utf-8")
    )["metrics"]
    week10 = json.loads(
        (ROOT / "docs/reports/week10-evaluation.json").read_text(encoding="utf-8")
    )["metrics"]
    week12 = json.loads(
        (
            ROOT / "docs/reports/week12-final-verification.json"
        ).read_text(encoding="utf-8")
    )
    final = week12["fixed_evaluation"]["metrics"]

    for metrics in (week6, week10, final):
        assert metrics["passed_tasks"] == 25
        assert metrics["failed_tasks"] == 0
        assert metrics["task_success_rate"] == 1.0
        assert metrics["tool_selection_accuracy"] == 1.0
        assert metrics["argument_accuracy"] == 1.0
        assert metrics["exception_pass_rate"] == 1.0
        assert metrics["total_tokens"] == 1540
        assert metrics["total_cost_usd"] == 0.001111
    assert week12["fixed_evaluation"]["regressions"] == 0


def test_rag_parity_and_deployment_baselines_remain_green():
    rag = json.loads(
        (
            ROOT / "docs/reports/week7-rag-baseline.json"
        ).read_text(encoding="utf-8")
    )
    framework = json.loads(
        (
            ROOT / "docs/reports/week9-framework-comparison.json"
        ).read_text(encoding="utf-8")
    )
    final = json.loads(
        (
            ROOT / "docs/reports/week12-final-verification.json"
        ).read_text(encoding="utf-8")
    )

    assert rag["metrics"]["passed_questions"] == 10
    assert rag["metrics"]["top_k_hits"] == 8
    assert rag["metrics"]["correct_abstentions"] == 10
    assert framework["parity_passed"] is True
    assert framework["parity_matched"] == 6
    assert framework["parity_total"] == 6
    assert final["rag_evaluation"]["metrics"]["passed_questions"] == 10
    assert final["framework_parity"]["scenarios_passed"] == 6
    assert final["deployment_files"]["passed"] is True


def test_release_manifest_records_completed_plan_and_live_pages():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    progress = json.loads(
        (ROOT / "docs/workbench/progress.json").read_text(encoding="utf-8")
    )
    report = json.loads(
        (
            ROOT / "docs/reports/week12-final-verification.json"
        ).read_text(encoding="utf-8")
    )
    tasks = [
        task for week in progress["weeks"] for task in week["tasks"]
    ]

    assert len(progress["weeks"]) == 12
    assert all(week["status"] == "completed" for week in progress["weeks"])
    assert len(tasks) == 62
    assert all(task["status"] == "completed" for task in tasks)
    assert progress["weeks"][-1]["tests_passed"] == 370
    assert report["pytest"]["tests_passed"] == 370
    assert report["pages"]["http_status"] == 200
    assert "https://code-chenxi.github.io/agent-starter/" in readme


def _documented_api_routes(readme: str) -> set[tuple[str, str]]:
    import re

    routes = set()
    for methods, path in re.findall(
        r"`((?:GET|POST|PATCH|DELETE)(?:/(?:GET|POST|PATCH|DELETE))*)"
        r" (/[^`\s]+)`",
        readme,
    ):
        normalized = re.sub(r"\{[^}]+\}", "{id}", path.split("?")[0])
        for method in methods.split("/"):
            routes.add((method, normalized))
    return routes


def test_readme_api_table_matches_application_routes():
    import ast
    import re

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    tree = ast.parse((ROOT / "app/main.py").read_text(encoding="utf-8"))
    actual = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            func = decorator.func
            if not isinstance(func, ast.Attribute):
                continue
            if func.attr not in {"get", "post", "patch", "delete"}:
                continue
            if not decorator.args or not isinstance(
                decorator.args[0], ast.Constant
            ):
                continue
            path = re.sub(r"\{[^}]+\}", "{id}", decorator.args[0].value)
            actual.add((func.attr.upper(), path))

    assert actual
    assert _documented_api_routes(readme) == actual


def test_documented_settings_match_config_and_compose_passthrough():
    import re

    config = (ROOT / "app/core/config.py").read_text(encoding="utf-8")
    settings_vars = set(re.findall(r'"(AGENT_[A-Z_]+)"', config))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    compose = (ROOT / "compose.yaml").read_text(encoding="utf-8")

    assert settings_vars
    for name in settings_vars:
        assert f"`{name}`" in readme, f"{name} missing from README"
    fixed_in_compose = {"AGENT_DATABASE_PATH", "AGENT_KNOWLEDGE_DIR"}
    for name in settings_vars - fixed_in_compose:
        assert f"{name}: ${{{name}:-}}" in compose, (
            f"{name} not passed through by compose.yaml"
        )


def test_readme_test_count_claims_agree():
    import re

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    capability = re.search(r"(\d+) offline pytest cases", readme)
    expected = re.search(r"Current expectation: `(\d+) passed`", readme)

    assert capability is not None
    assert expected is not None
    assert capability.group(1) == expected.group(1)

    readme_zh = (ROOT / "README.zh-CN.md").read_text(encoding="utf-8")
    capability_zh = re.search(r"(\d+) 个离线 pytest 用例", readme_zh)
    expected_zh = re.search(r"当前预期：`(\d+) passed`", readme_zh)

    assert capability_zh is not None
    assert expected_zh is not None
    assert capability_zh.group(1) == expected_zh.group(1)
    assert capability_zh.group(1) == capability.group(1)


def test_architecture_and_demo_cover_current_surfaces():
    architecture = (ROOT / "docs/architecture.md").read_text(encoding="utf-8")
    demo = (ROOT / "docs/demo.md").read_text(encoding="utf-8")

    for surface in (
        "/ready",
        "/metrics",
        "AGENT_API_TOKEN",
        "AGENT_RATE_LIMIT_PER_MINUTE",
        "app/workbench/",
        "64 KiB",
    ):
        assert surface in architecture
    for surface in ("/ready", "/metrics", "/approvals?status=", "/tasks?status="):
        assert surface in demo
