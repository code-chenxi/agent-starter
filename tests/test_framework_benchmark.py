from app.frameworks.benchmark import (
    SCENARIOS,
    main,
    render_markdown,
    run_benchmark,
)


def test_parity_suite_covers_required_behaviors():
    report = run_benchmark(iterations=2)

    names = {scenario["name"] for scenario in report["scenarios"]}
    assert names == {
        scenario.name for scenario in SCENARIOS
    }
    assert {
        "multi_step",
        "disallowed_tool",
        "unknown_tool",
        "tool_failure",
        "approval_pause",
        "step_limit",
    }.issubset(names)
    assert report["parity_passed"] is True
    assert report["parity_matched"] == report["parity_total"] == 6
    assert all(scenario["matched"] for scenario in report["scenarios"])


def test_parity_observes_errors_approvals_and_limits():
    report = run_benchmark(iterations=1)
    scenarios = {
        scenario["name"]: scenario["manual"]
        for scenario in report["scenarios"]
    }

    multi = scenarios["multi_step"]
    assert multi["tools"] == ["calculator", "make_todo"]
    assert multi["step_statuses"] == ["completed", "completed"]
    assert multi["public_error"] is None

    assert scenarios["disallowed_tool"]["public_error"] == "TOOL_NOT_ALLOWED"
    assert scenarios["unknown_tool"]["public_error"] == "TOOL_NOT_FOUND"
    assert scenarios["tool_failure"]["public_error"] == "TOOL_EXECUTION_FAILED"

    approval = scenarios["approval_pause"]
    assert approval["stopped_reason"] == "approval_required"
    assert approval["step_statuses"] == ["pending_approval"]
    assert approval["public_error"] is None

    limit = scenarios["step_limit"]
    assert limit["stopped_reason"] == "max_steps"
    assert limit["model_calls"] == 2
    assert limit["public_error"] == "AGENT_MAX_STEPS_EXCEEDED"


def test_report_includes_code_surface_and_offline_latency():
    report = run_benchmark(iterations=2)

    surface = report["code_surface"]
    assert "app/agent/loop.py" in surface["files"]
    assert "app/frameworks/langgraph_adapter.py" in surface["files"]
    assert surface["manual"]["lines"] > 0
    assert surface["langgraph"]["lines"] > 0
    assert set(report["latency"]["manual"]) == {
        scenario.name for scenario in SCENARIOS
    }
    assert all(
        value["mean_ms"] >= 0
        for value in report["latency"]["manual"].values()
    )

    markdown = render_markdown(report)
    assert "# Week 9 Framework Comparison" in markdown
    assert "6/6 scenarios matched" in markdown
    assert "Network required: **no**" in markdown
    assert "## Code Surface" in markdown
    assert "## Offline Latency" in markdown


def test_cli_writes_json_and_markdown_reports(tmp_path, capsys):
    json_path = tmp_path / "comparison.json"
    markdown_path = tmp_path / "comparison.md"

    exit_code = main(
        [
            "--iterations",
            "1",
            "--json-output",
            str(json_path),
            "--markdown-output",
            str(markdown_path),
        ]
    )

    assert exit_code == 0
    assert '"parity_passed":true' in capsys.readouterr().out
    assert json_path.read_text(encoding="utf-8").startswith("{")
    assert markdown_path.read_text(encoding="utf-8").startswith(
        "# Week 9 Framework Comparison"
    )


def test_benchmark_rejects_invalid_iteration_counts():
    try:
        run_benchmark(iterations=0)
    except ValueError as exc:
        assert "between 1 and 1000" in str(exc)
    else:
        raise AssertionError("iterations=0 should fail")
