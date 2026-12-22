"""Render validated progress data into a backend-free HTML workbench."""

from __future__ import annotations

import html
from pathlib import Path

from pydantic import ValidationError

from app.core.bounded_json import BoundedJsonError, read_bounded_json
from app.workbench.models import (
    TaskProgress,
    WeekProgress,
    WorkbenchData,
)

# The schema caps every string and list (12 weeks, at most 12 tasks
# each), so legitimate progress data is far below this cap; the
# shipped file is 13 KiB.  Same 1 MiB bound as the evaluation
# dataset loaders.
MAX_WORKBENCH_DATA_BYTES = 1024 * 1024


class WorkbenchDataError(Exception):
    """The workbench progress file could not be loaded or validated."""


def load_workbench_data(path: str | Path) -> WorkbenchData:
    data_path = Path(path)
    try:
        payload = read_bounded_json(
            data_path, max_bytes=MAX_WORKBENCH_DATA_BYTES
        )
    except BoundedJsonError as exc:
        raise WorkbenchDataError(
            f"cannot load workbench data: {data_path} ({exc})"
        ) from exc
    except OSError as exc:
        raise WorkbenchDataError(
            f"cannot load workbench data: {data_path}"
        ) from exc
    try:
        return WorkbenchData.model_validate(payload)
    except ValidationError as exc:
        # The validation detail embeds input values; keep the
        # classified message free of file content.
        raise WorkbenchDataError(
            f"workbench data is invalid: {data_path}"
        ) from exc


def _status_label(status: str) -> str:
    return {
        "completed": "Completed",
        "in_progress": "In progress",
        "pending": "Pending",
        "blocked": "Blocked",
    }[status]


def _github_url(data: WorkbenchData, suffix: str) -> str:
    return f"https://github.com/{data.project.repository}/{suffix}"


def _link(
    href: str,
    label: str,
    *,
    css_class: str = "",
) -> str:
    class_attribute = f' class="{css_class}"' if css_class else ""
    return (
        f'<a{class_attribute} href="{html.escape(href, quote=True)}" '
        f'target="_blank" rel="noreferrer">{html.escape(label)}</a>'
    )


def _task_item(data: WorkbenchData, task: TaskProgress) -> str:
    links: list[str] = []
    if task.issue is not None:
        links.append(
            _link(
                _github_url(data, f"issues/{task.issue}"),
                f"Issue #{task.issue}",
                css_class="meta-link",
            )
        )
    if task.pr is not None:
        links.append(
            _link(
                _github_url(data, f"pull/{task.pr}"),
                f"PR #{task.pr}",
                css_class="meta-link",
            )
        )
    links_markup = "".join(links) or '<span class="meta-muted">No PR</span>'
    search_text = html.escape(
        f"{task.id} {task.title} {_status_label(task.status)}".lower(),
        quote=True,
    )
    return f"""
        <li class="task-row" data-task-status="{task.status}" data-search="{search_text}">
          <span class="task-state task-state--{task.status}" aria-hidden="true"></span>
          <span class="task-copy">
            <span class="task-id">{html.escape(task.id)}</span>
            <span class="task-title">{html.escape(task.title)}</span>
          </span>
          <span class="task-links">{links_markup}</span>
          <span class="sr-only">{html.escape(_status_label(task.status))}</span>
        </li>"""


def _week_card(data: WorkbenchData, week: WeekProgress) -> str:
    complete_tasks = sum(
        task.status == "completed" for task in week.tasks
    )
    weekly_doc = _github_url(
        data,
        f"blob/{data.project.branch}/{week.doc}",
    )
    milestone = (
        _link(
            _github_url(data, f"milestone/{week.milestone}"),
            f"Milestone {week.milestone}",
            css_class="meta-link",
        )
        if week.milestone is not None
        else ""
    )
    test_note = (
        f'<p class="week-note">{html.escape(week.test_note)}</p>'
        if week.test_note
        else ""
    )
    tasks = "".join(_task_item(data, task) for task in week.tasks)
    search_text = html.escape(
        (
            f"week {week.number} {week.title} {week.summary} "
            + " ".join(f"{task.id} {task.title}" for task in week.tasks)
        ).lower(),
        quote=True,
    )
    return f"""
      <article class="week-card" data-week-status="{week.status}" data-search="{search_text}">
        <header class="week-head">
          <div class="week-number" aria-hidden="true">{week.number:02d}</div>
          <div class="week-heading">
            <div class="week-kicker">
              <span>Week {week.number}</span>
              <span class="status-pill status-pill--{week.status}">{html.escape(_status_label(week.status))}</span>
            </div>
            <h2>{html.escape(week.title)}</h2>
          </div>
          <div class="week-links">
            {_link(weekly_doc, "Weekly notes", css_class="week-doc-link")}
            {milestone}
          </div>
        </header>
        <p class="week-summary">{html.escape(week.summary)}</p>
        <div class="week-meta">
          <span><strong>{complete_tasks}/{len(week.tasks)}</strong> tasks</span>
          <span><strong>{week.tests_passed}</strong> tests passed</span>
          <span>{html.escape(week.period)}</span>
        </div>
        {test_note}
        <ul class="task-list" aria-label="Week {week.number} tasks">{tasks}
        </ul>
      </article>"""


def _summary(data: WorkbenchData) -> tuple[int, int, int, int, int]:
    total_weeks = len(data.weeks)
    completed_weeks = sum(
        week.status == "completed" for week in data.weeks
    )
    tasks = [task for week in data.weeks for task in week.tasks]
    completed_tasks = sum(task.status == "completed" for task in tasks)
    percent = round(completed_tasks * 100 / len(tasks)) if tasks else 0
    latest_tests = (
        data.project.latest_tests_passed
        if data.project.latest_tests_passed is not None
        else data.weeks[-1].tests_passed
    )
    return (
        total_weeks,
        completed_weeks,
        len(tasks),
        completed_tasks,
        latest_tests,
    )


def build_workbench_html(data: WorkbenchData) -> str:
    total_weeks, completed_weeks, total_tasks, completed_tasks, tests = (
        _summary(data)
    )
    progress_percent = round(completed_tasks * 100 / total_tasks)
    cards = "".join(_week_card(data, week) for week in data.weeks)
    repository_url = _github_url(data, "").rstrip("/")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{html.escape(data.project.tagline, quote=True)}">
  <title>{html.escape(data.project.name)} · 12-week workbench</title>
  <link rel="stylesheet" href="./styles.css">
  <script src="./app.js" defer></script>
</head>
<body>
  <a class="skip-link" href="#weeks">Skip to weekly milestones</a>
  <div class="page-shell">
    <header class="site-header">
      <a class="brand" href="#top" aria-label="{html.escape(data.project.name)} home">
        <span class="brand-mark" aria-hidden="true">AS</span>
        <span>{html.escape(data.project.name)}</span>
        <span class="brand-badge">Workbench</span>
      </a>
      <nav class="top-nav" aria-label="Project links">
        <a href="./mindmap/">学习思维导图</a>
        <a href="{html.escape(repository_url + '/blob/' + data.project.branch + '/docs/learning/fastapi-prerequisites.md', quote=True)}">学习清单</a>
        <a href="{html.escape(repository_url + '/blob/' + data.project.branch + '/docs/architecture.md', quote=True)}">Architecture</a>
        <a href="{html.escape(repository_url, quote=True)}">Repository</a>
        <button id="theme-toggle" class="theme-toggle" type="button" aria-label="切换深色模式">深色</button>
      </nav>
    </header>

    <main id="top">
      <section class="hero" aria-labelledby="workbench-title">
        <div class="hero-copy">
          <p class="eyebrow"><span class="status-dot" aria-hidden="true"></span>12-week plan · Completed</p>
          <h1 id="workbench-title">Agent Starter</h1>
          <p class="hero-summary">{html.escape(data.project.tagline)}</p>
          <div class="hero-actions">
            <a class="btn btn--primary" href="./mindmap/">打开学习思维导图</a>
            <a class="btn" href="{html.escape(repository_url, quote=True)}">GitHub 仓库</a>
          </div>
        </div>
        <div class="summary-grid" aria-label="Plan summary">
          <div class="summary-card">
            <span class="summary-label">任务进度</span>
            <span class="summary-value">{progress_percent}%</span>
            <span class="summary-sub">{completed_tasks}/{total_tasks} tasks complete</span>
            <div class="progress-track" role="progressbar" aria-label="Task completion" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{progress_percent}">
              <span style="width: {progress_percent}%"></span>
            </div>
          </div>
          <div class="summary-card">
            <span class="summary-label">周里程碑</span>
            <span class="summary-value">{completed_weeks}/{total_weeks}</span>
            <span class="summary-sub">weeks complete</span>
          </div>
          <div class="summary-card">
            <span class="summary-label">测试</span>
            <span class="summary-value">{tests}</span>
            <span class="summary-sub">latest tests passing</span>
          </div>
          <div class="summary-card">
            <span class="summary-label">学习清单</span>
            <span class="summary-value">123</span>
            <span class="summary-sub">阶段 0–4 · 含子知识点导图</span>
          </div>
        </div>
      </section>

      <section class="entry-grid" aria-label="Learning entries">
        <a class="entry-card" href="./mindmap/">
          <span class="entry-title">学习思维导图</span>
          <span class="entry-desc">阶段 0–4 全清单，点开每项看子知识点</span>
          <span class="entry-arrow" aria-hidden="true">→</span>
        </a>
        <a class="entry-card" href="{html.escape(repository_url + '/blob/' + data.project.branch + '/docs/learning/fastapi-prerequisites.md', quote=True)}">
          <span class="entry-title">FastAPI 学习清单</span>
          <span class="entry-desc">唯一进度记录，学完一项勾一项</span>
          <span class="entry-arrow" aria-hidden="true">→</span>
        </a>
        <a class="entry-card" href="{html.escape(repository_url + '/blob/' + data.project.branch + '/docs/learning/stages/stage0/README.md', quote=True)}">
          <span class="entry-title">阶段 0 学习计划</span>
          <span class="entry-desc">前置基础 15 项，分 6 次学</span>
          <span class="entry-arrow" aria-hidden="true">→</span>
        </a>
      </section>

      <section class="toolbar" aria-label="Filter milestones">
        <label class="search-field">
          <span>Search</span>
          <input id="workbench-search" type="search" placeholder="Week, task, topic…" autocomplete="off">
        </label>
        <label class="filter-field">
          <span>Status</span>
          <select id="workbench-status">
            <option value="all">All weeks</option>
            <option value="completed">Completed</option>
            <option value="in_progress">In progress</option>
            <option value="pending">Pending</option>
          </select>
        </label>
        <p id="filter-count" class="filter-count" aria-live="polite">Showing {total_weeks} weeks</p>
      </section>

      <section id="weeks" class="week-list" aria-label="Weekly milestones">{cards}
      </section>
      <p id="empty-state" class="empty-state" hidden>No milestones match this filter.</p>
      <noscript>
        <p class="noscript-note">All milestone content is visible without JavaScript. Search and filters require it.</p>
      </noscript>
    </main>

    <footer class="site-footer">
      <p>Updated {data.project.updated.isoformat()} · Static page generated from <code>docs/workbench/progress.json</code>.</p>
      <a href="{html.escape(repository_url, quote=True)}">code-chenxi/agent-starter</a>
    </footer>
  </div>
</body>
</html>
"""


def write_workbench(
    data_path: str | Path,
    output_path: str | Path,
) -> str:
    data = load_workbench_data(data_path)
    rendered = build_workbench_html(data)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(rendered, encoding="utf-8")
    return rendered
