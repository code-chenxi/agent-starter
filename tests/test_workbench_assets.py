from pathlib import Path

from app.workbench import build_workbench_html, load_workbench_data

ROOT = Path(__file__).resolve().parents[1]
WORKBENCH = ROOT / "docs/workbench"


def test_workbench_styles_are_responsive_accessible_and_local():
    css = (WORKBENCH / "styles.css").read_text(encoding="utf-8")

    assert "@media (max-width: 620px)" in css
    assert "@media (prefers-color-scheme: dark)" in css
    assert "@media (prefers-reduced-motion: reduce)" in css
    assert ":focus-visible" in css
    assert "@import" not in css
    assert "http://" not in css
    assert "https://" not in css


def test_workbench_javascript_filters_without_unsafe_html_or_network():
    script = (WORKBENCH / "app.js").read_text(encoding="utf-8")
    search = (WORKBENCH / "search.js").read_text(encoding="utf-8")

    for token in (
        "#workbench-status",
        "weekStatus",
        "textContent",
        "addEventListener",
        "normalize",
    ):
        assert token in script
    for token in ("#site-search", "#search-index", "search-index.json"):
        assert token in search
    for unsafe in ("innerHTML", "eval(", "fetch(", "XMLHttpRequest"):
        assert unsafe not in script
    # Shared search may fetch only its own static index file.
    for unsafe in ("innerHTML", "eval(", "XMLHttpRequest"):
        assert unsafe not in search
    assert search.count("fetch(") == 1


def test_committed_workbench_html_matches_structured_source():
    expected = build_workbench_html(
        load_workbench_data(WORKBENCH / "progress.json")
    )
    committed = (WORKBENCH / "index.html").read_text(encoding="utf-8")

    assert committed == expected


def test_pages_workflow_runs_tests_builds_and_deploys_the_workbench():
    workflow = (
        ROOT / ".github/workflows/pages.yml"
    ).read_text(encoding="utf-8")

    for token in (
        "branches:",
        "main",
        "contents: read",
        "pages: write",
        "id-token: write",
        "python -m pytest -q",
        "python -m app.workbench",
        "actions/configure-pages@v5",
        "actions/upload-pages-artifact@v3",
        "path: docs/workbench",
        "actions/deploy-pages@v4",
        "environment:",
        "github-pages",
    ):
        assert token in workflow
