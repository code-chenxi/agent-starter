import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.workbench import (
    WorkbenchData,
    build_workbench_html,
    load_workbench_data,
)
from app.workbench.__main__ import main

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "docs/workbench/progress.json"


def test_progress_data_covers_all_weeks_tasks_and_weekly_docs():
    data = load_workbench_data(DATA_PATH)
    tasks = [task for week in data.weeks for task in week.tasks]

    assert [week.number for week in data.weeks] == list(range(1, 13))
    assert len(tasks) == 62
    assert all((ROOT / week.doc).exists() for week in data.weeks)
    assert all(task.issue is not None for task in tasks)
    assert data.project.repository == "code-chenxi/agent-starter"


def test_generated_html_is_deterministic_and_contains_the_complete_plan():
    data = load_workbench_data(DATA_PATH)

    first = build_workbench_html(data)
    second = build_workbench_html(data)

    assert first == second
    for number in range(1, 13):
        assert f"Week {number}" in first
    assert "W01-T01" in first
    assert "W12-T05" in first
    assert "Issue #169" in first
    assert "PR #173" in first
    assert 'href="./styles.css"' in first
    assert '<script src="./app.js" defer></script>' in first
    assert "<script src=\"http" not in first
    assert "<link rel=\"stylesheet\" href=\"http" not in first


def test_generated_summary_counts_tasks_completion_and_latest_tests():
    rendered = build_workbench_html(load_workbench_data(DATA_PATH))

    assert "61/62 tasks complete" in rendered
    assert "98%" in rendered
    assert "11/12" in rendered
    assert ">248<" in rendered
    assert "Docker build and restart remain pending" in rendered


def test_generated_html_escapes_repository_text():
    payload = load_workbench_data(DATA_PATH).model_dump(mode="json")
    payload["project"]["name"] = '<script>alert("project")</script>'
    payload["weeks"][0]["title"] = '<img src=x onerror="alert(1)">'
    payload["weeks"][0]["tasks"][0]["title"] = "<b>unsafe</b>"
    data = WorkbenchData.model_validate(payload)

    rendered = build_workbench_html(data)

    assert '<script>alert("project")</script>' not in rendered
    assert '<img src=x onerror="alert(1)">' not in rendered
    assert "<b>unsafe</b>" not in rendered
    assert "&lt;script&gt;alert(" in rendered
    assert "&lt;img src=x" in rendered
    assert "&lt;b&gt;unsafe&lt;/b&gt;" in rendered


def test_schema_rejects_missing_week_and_cross_week_task_ids():
    payload = load_workbench_data(DATA_PATH).model_dump(mode="json")
    payload["weeks"] = payload["weeks"][:-1]

    with pytest.raises(ValidationError, match="12"):
        WorkbenchData.model_validate(payload)

    payload = load_workbench_data(DATA_PATH).model_dump(mode="json")
    payload["weeks"][0]["tasks"][0]["id"] = "W02-T01"
    with pytest.raises(ValidationError):
        WorkbenchData.model_validate(payload)


def test_cli_generation_and_staleness_check(tmp_path, capsys):
    output = tmp_path / "index.html"

    assert main(
        [
            "--data",
            str(DATA_PATH),
            "--output",
            str(output),
        ]
    ) == 0
    assert output.exists()
    assert "generated" in capsys.readouterr().out

    assert main(
        [
            "--data",
            str(DATA_PATH),
            "--output",
            str(output),
            "--check",
        ]
    ) == 0
    assert "is current" in capsys.readouterr().out

    output.write_text("<html>stale</html>", encoding="utf-8")
    assert main(
        [
            "--data",
            str(DATA_PATH),
            "--output",
            str(output),
            "--check",
        ]
    ) == 1
    assert "is stale" in capsys.readouterr().out
