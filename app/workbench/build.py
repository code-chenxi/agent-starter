"""Render validated progress data into a backend-free HTML workbench."""

from __future__ import annotations

import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

from pydantic import ValidationError

from app.core.bounded_json import BoundedJsonError, read_bounded_json
from app.workbench.docs_render import doc_page_relpath, heading_anchor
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


_REPO_ROOT = Path(__file__).resolve().parents[2]
_CHECKLIST = _REPO_ROOT / "docs/learning/fastapi-prerequisites.md"
_MINDMAP = _REPO_ROOT / "docs/workbench/mindmap/data.js"
_WORKBENCH_DIR = _REPO_ROOT / "docs/workbench"


def _asset_version(name: str) -> str:
    """Content hash so browsers never pair new HTML with stale JS/CSS.

    GitHub Pages serves assets with Cache-Control max-age=600; an
    unversioned reference let a returning browser run the previous
    app.js against the new page, leaving new controls (the language
    toggle) without any handler bound.
    """
    try:
        digest = hashlib.sha256(
            (_WORKBENCH_DIR / name).read_bytes()
        ).hexdigest()
    except OSError:
        return "0"
    return digest[:10]
_STAGE_NAMES = ["阶段 0 · 前置基础", "阶段 1 · 官方教程", "阶段 2 · 进阶主题",
                "阶段 3 · 部署", "阶段 4 · 配套知识"]


def _learning_progress() -> list[tuple[int, int]]:
    """Real checked/total counts per stage, parsed from the checklist."""
    stages: list[list[int]] = []
    try:
        lines = _CHECKLIST.read_text(encoding="utf-8").splitlines()
    except OSError:
        return [(0, 0)] * 5
    for line in lines:
        if line.startswith("## 阶段"):
            stages.append([0, 0])
        elif stages and line.startswith("- ["):
            stages[-1][1] += 1
            if line.startswith("- [x]"):
                stages[-1][0] += 1
    while len(stages) < 5:
        stages.append([0, 0])
    return [(done, total) for done, total in stages[:5]]


def _checklist_stats() -> tuple[int, dict[str, bool]]:
    """Must-learn count and prerequisite checked state from the checklist."""
    stars = 0
    prereq = {"0.4": False, "0.14": False, "0.8": False}
    try:
        lines = _CHECKLIST.read_text(encoding="utf-8").splitlines()
    except OSError:
        return stars, prereq
    for line in lines:
        if line.startswith("- ["):
            if "⭐" in line:
                stars += 1
            for key in prereq:
                if line[6:].startswith(key + " "):
                    prereq[key] = line.startswith("- [x]")
    return stars, prereq


def _checklist_items() -> list[dict[str, object]]:
    """Checklist items with stable keys (``stage:token``) for sync."""
    items: list[dict[str, object]] = []
    stage = -1
    try:
        lines = _CHECKLIST.read_text(encoding="utf-8").splitlines()
    except OSError:
        return items
    for line in lines:
        if line.startswith("## 阶段"):
            stage += 1
        elif stage >= 0 and line.startswith("- ["):
            text = line[6:].strip()
            token = text.split()[0] if text.split() else ""
            items.append({
                "key": f"{stage}:{token}",
                "stage": stage,
                "label": text,
                "done": line.startswith("- [x]"),
            })
    return items


def _search_index(data: WorkbenchData) -> list[dict[str, str]]:
    """Search entries from mindmap nodes plus learning document titles."""
    entries: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add(title: str, path: str, url: str, kind: str) -> None:
        title = re.sub(r"⭐\s*（12 周计划必学）", "必学", title)
        title = re.sub(r"⭐\s*必学", "必学", title).replace("⭐", "必学")
        if path.startswith("docs/") and path.endswith(".md"):
            # Display the published English-slug URL, not the source path.
            path = doc_page_relpath(path)
        key = (title, url)
        if title and url and key not in seen:
            seen.add(key)
            entries.append({"t": title, "p": path, "u": url, "k": kind})

    try:
        raw = _MINDMAP.read_text(encoding="utf-8")
        start = raw.find("const DATA=")
        # raw_decode stops at the end of the DATA object; a regex up
        # to the next statement also swallowed the WEEK tree that
        # follows it, silently emptying the mindmap search entries.
        tree = (
            json.JSONDecoder().raw_decode(raw[start + len("const DATA="):])[0]
            if start >= 0 else None
        )
    except (OSError, ValueError):
        tree = None
    if tree:
        def walk(node: dict, depth: int, trail: list[str]) -> None:
            label = str(node.get("label", ""))
            kind = ("主题" if depth <= 2 else "清单项" if depth == 3
                    else "子知识点")
            if depth >= 1:
                link = str(node.get("link", ""))
                blob_prefix = ("https://github.com/code-chenxi/"
                               "agent-starter/blob/main/")
                if link.startswith("../docs/"):
                    # Mindmap links are relative to /mindmap/; the
                    # search index lives at the workbench root.
                    link = "./" + link[len("../"):]
                elif link.startswith(blob_prefix):
                    from urllib.parse import unquote
                    inner = unquote(link[len(blob_prefix):])
                    inner, _, anchor = inner.partition("#")
                    if inner.startswith("docs/") and inner.endswith(".md"):
                        if not anchor and depth >= 4:
                            anchor = heading_anchor(inner, label) or ""
                        link = _doc_url(inner) + (
                            f"#{anchor}" if anchor else ""
                        )
                add(label, " › ".join(trail), link, kind)
            for child in node.get("children") or []:
                walk(child, depth + 1, trail + [label])
        walk(tree, 0, [])
    from app.workbench.code_render import code_page_relpath, example_files

    for stage, example in example_files():
        add(
            example.name,
            f"examples/stage{stage}/{example.name}",
            "./" + code_page_relpath(stage, example.name),
            "代码",
        )
    docs_root = _REPO_ROOT / "docs/learning"
    if docs_root.is_dir():
        for doc in sorted(docs_root.rglob("*.md")):
            if "提炼版" in doc.parts:
                continue
            try:
                head = doc.read_text(encoding="utf-8", errors="ignore")[:2000]
            except OSError:
                continue
            title_match = re.search(r"^# (.+)$", head, re.M)
            if not title_match:
                continue
            rel = doc.relative_to(_REPO_ROOT).as_posix()
            url = _doc_url(rel)
            add(title_match.group(1).strip(), rel, url, "文档")
    return entries


def _status_label(status: str) -> str:
    return {
        "completed": "Completed",
        "in_progress": "In progress",
        "pending": "Pending",
        "blocked": "Blocked",
    }[status]


def _github_url(data: WorkbenchData, suffix: str) -> str:
    return f"https://github.com/{data.project.repository}/{suffix}"


def _doc_url(md_relpath: str, prefix: str = "./") -> str:
    """In-site URL for a docs Markdown file, relative to ``prefix``."""
    return prefix + quote(doc_page_relpath(md_relpath))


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


def _week_card(
    data: WorkbenchData, week: WeekProgress, prefix: str = "./"
) -> str:
    complete_tasks = sum(
        task.status == "completed" for task in week.tasks
    )
    weekly_doc = _doc_url(week.doc, prefix)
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
    stages = _learning_progress()
    learn_done = sum(done for done, _ in stages)
    learn_total = sum(total for _, total in stages)
    learn_percent = round(learn_done * 100 / learn_total) if learn_total else 0
    stage_cards = "".join(
        f'<a class="stage-card" href="{_doc_url(f"docs/learning/stages/stage{i}/README.md")}">'
        f'<span class="stage-name" data-i18n="stage{i}">{_STAGE_NAMES[i]}</span>'
        f'<span class="stage-count" data-stage-count="{i}" data-i18n-tpl="stageDone" data-a="{done}" data-b="{total}">{done}/{total} 已学</span>'
        f'<span class="progress-track"><span data-stage-bar="{i}" style="width: '
        f'{round(done * 100 / total) if total else 0}%"></span></span></a>'
        for i, (done, total) in enumerate(stages)
    )
    today = "".join(
        f'<li><a href="{_doc_url(path)}"><span class="today-name" data-i18n="{key}Name">{name}</span>'
        f'<span class="today-desc" data-i18n="{key}Desc">{desc}</span></a></li>'
        for key, name, desc, path in (
            ("todayDec", "装饰器原理（0.4）", "文档 09 · @app.get 的本质",
             "docs/learning/stages/stage0/详细版/09-decorators.md"),
            ("todayPyd", "Pydantic 基础（0.14）", "文档 19 · BaseModel 声明即校验",
             "docs/learning/stages/stage0/详细版/19-pydantic.md"),
            ("todayAsync", "async/await（0.8）", "文档 13 · 协程与事件循环",
             "docs/learning/stages/stage0/详细版/13-async.md"),
        )
    )
    must_learn, prereq = _checklist_stats()
    prereq_done = sum(prereq.values())
    stage_bars = "".join(
        f'<span class="mini-bar" title="{_STAGE_NAMES[i]} {done}/{total}">'
        f'<span class="mini-bar-label">S{i}</span>'
        f'<span class="mini-track"><span data-stage-bar="{i}" style="width: '
        f'{round(done * 100 / total) if total else 0}%"></span></span>'
        f'<span class="mini-bar-count" data-stage-mini="{i}">{done}/{total}</span></span>'
        for i, (done, total) in enumerate(stages)
    )
    prereq_items = (
        ("0.4", "prereqDec", "装饰器 0.4 · 文档 09", "todayDecDesc",
         "@app.get 的本质",
         "docs/learning/stages/stage0/详细版/09-decorators.md"),
        ("0.14", "prereqPyd", "Pydantic 0.14 · 文档 19", "todayPydDesc",
         "BaseModel 声明即校验",
         "docs/learning/stages/stage0/详细版/19-pydantic.md"),
        ("0.8", "prereqAsync", "async/await 0.8 · 文档 13",
         "todayAsyncDesc", "协程与事件循环",
         "docs/learning/stages/stage0/详细版/13-async.md"),
    )
    prereq_rows = "".join(
        f'<span class="prereq-row{" is-done" if prereq[key] else ""}">'
        f'<span class="prereq-check" aria-hidden="true">'
        f'{"✓" if prereq[key] else "○"}</span>'
        f'<span class="prereq-main"><span data-i18n="{i18n}">{label}</span>'
        f'<span class="prereq-desc" data-i18n="{desc_i18n}">{desc}</span></span>'
        f'<span class="prereq-state" data-i18n="'
        f'{"prereqDone" if prereq[key] else "prereqTodo"}">'
        f'{"已勾选" if prereq[key] else "待学习"}</span></span>'
        for key, i18n, label, desc_i18n, desc, _path in prereq_items
    )
    next_prereq = next(
        (item for item in prereq_items if not prereq[item[0]]), None
    )
    if next_prereq is None:
        next_i18n, next_label = "entryStage1", "阶段 1 · 官方教程"
        next_href = _doc_url("docs/learning/stages/stage1/README.md")
    else:
        next_i18n, next_label = next_prereq[1], next_prereq[2]
        next_href = _doc_url(next_prereq[5])
    search_json = json.dumps(
        _search_index(data), ensure_ascii=False, separators=(",", ":")
    ).replace("</", "<\\/")
    checklist_json = json.dumps(
        _checklist_items(), ensure_ascii=False, separators=(",", ":")
    ).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{html.escape(data.project.tagline, quote=True)}">
  <title>{html.escape(data.project.name)} · 12-week workbench</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700&display=swap" rel="stylesheet">
  <link rel="icon" type="image/svg+xml" href="./favicon.svg">
  <link rel="stylesheet" href="./fonts.css">
  <link rel="stylesheet" href="./styles.css?v={_asset_version('styles.css')}">
  <script src="./app.js?v={_asset_version('app.js')}" defer></script>
</head>
<body>
  <a class="skip-link" href="#top">Skip to content</a>
    <header class="site-header">
      <a class="brand" href="#top" aria-label="{html.escape(data.project.name)} home">
        <span class="brand-mark" aria-hidden="true">AS</span>
        <span>{html.escape(data.project.name)}</span>
        <span class="brand-badge" data-i18n="badge">学习台</span>
      </a>
      <div class="header-search">
        <input id="site-search" type="search" placeholder="搜清单、知识点、文档…（ / ）" data-i18n-ph="searchPh" autocomplete="off" aria-label="搜索学习内容">
        <div id="search-results" class="search-results" hidden></div>
      </div>
            <button class="nav-burger" type="button" aria-label="菜单" aria-expanded="false" aria-controls="top-nav">☰</button>
      <nav class="top-nav" id="top-nav" aria-label="Project links">
        <a href="./mindmap/" data-i18n="navMindmap">思维导图</a>
        <a href="./docs/learning/README.html" data-i18n="navNotes">学习笔记</a>
        <a href="./board/" data-i18n="navBoard">项目看板</a>
        <a href="./code/" data-i18n="navCode">代码运行区</a>
        <a href="{html.escape('./docs/architecture.html', quote=True)}" data-i18n="navArch">架构</a>
        <a href="{html.escape(repository_url, quote=True)}" data-i18n="navRepo">仓库</a>
        <button id="lang-toggle" class="theme-toggle" type="button" aria-label="Switch language">EN</button>
        <button id="theme-toggle" class="theme-toggle" type="button" aria-label="切换深色模式">深色</button>
      </nav>
    </header>
  <div class="page-shell">
    <main id="top">
      <section class="hero" aria-labelledby="workbench-title">
        <div class="hero-copy">
          <p class="eyebrow"><span class="status-dot" aria-hidden="true"></span><span data-i18n="eyebrow">FastAPI 学习 · 阶段 0 进行中</span></p>
          <h1 id="workbench-title" data-i18n="title">FastAPI 学习入口</h1>
          <p class="hero-summary" data-i18n="tagline">十二周建成可测试的 FastAPI Agent，现在从这里学透它。</p>
          <div class="hero-actions">
            <a class="btn btn--primary" href="./mindmap/" data-i18n="openMindmap">打开思维导图</a>
            <a class="btn" href="{html.escape(repository_url, quote=True)}" data-i18n="githubRepo">GitHub 仓库</a>
          </div>
        </div>
        <div class="summary-grid" aria-label="Plan summary">
          <div class="summary-card">
            <span class="summary-label" data-i18n="statTasks">任务进度</span>
            <span class="summary-value">{progress_percent}%</span>
            <span class="summary-sub" data-i18n-tpl="tasksDone" data-a="{completed_tasks}" data-b="{total_tasks}">{completed_tasks}/{total_tasks} tasks complete</span>
            <div class="progress-track" role="progressbar" aria-label="Task completion" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{progress_percent}">
              <span style="width: {progress_percent}%"></span>
            </div>
          </div>
          <div class="summary-card">
            <span class="summary-label" data-i18n="statWeeks">周里程碑</span>
            <span class="summary-value">{completed_weeks}/{total_weeks}</span>
            <span class="summary-sub" data-i18n="weeksDone">周已完成</span>
          </div>
          <div class="summary-card">
            <span class="summary-label" data-i18n="statTests">测试</span>
            <span class="summary-value">{tests}</span>
            <span class="summary-sub" data-i18n="testsPassing">latest tests passing</span>
          </div>
          <div class="summary-card">
            <span class="summary-label" data-i18n="statLearn">学习进度</span>
            <span class="summary-value" data-learn-value>{learn_done}/{learn_total}</span>
            <span class="summary-sub" data-learn-pct data-i18n-tpl="learnDone" data-a="{learn_percent}">清单勾选 · {learn_percent}%</span>
            <div class="progress-track" role="progressbar" aria-label="Learning progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{learn_percent}">
              <span data-learn-bar style="width: {learn_percent}%"></span>
            </div>
          </div>
        </div>
      </section>

      <section class="continue-card" id="continue-card" hidden>
        <span class="continue-label" data-i18n="continueReading">继续上次</span>
        <a id="continue-link" href="#"><span id="continue-title"></span>
        <span class="continue-meta" id="continue-meta"></span></a>
        <span class="progress-track"><span id="continue-bar" style="width:0%"></span></span>
      </section>

      <section class="learn-grid" aria-label="Today and stages">
        <div class="today-card">
          <h2 data-i18n="today">今日任务</h2>
          <p class="today-sub" data-i18n="todaySub">阶段 0 三块先行，学完进阶段 1</p>
          <ul class="today-list">{today}</ul>
        </div>
        <div class="stages-card">
          <h2 data-i18n="stages">学习阶段</h2>
          <p class="today-sub" data-i18n="stagesSub">点阶段看计划与材料</p>
          <div class="stage-grid">{stage_cards}</div>
        </div>
      </section>

      <section class="entry-grid" aria-label="Learning entries">
        <a class="entry-card" href="./mindmap/">
          <span class="entry-head"><span class="entry-icon" aria-hidden="true">◉</span>
          <span class="entry-title" data-i18n="navMindmap">思维导图</span>
          <span class="entry-arrow" aria-hidden="true">→</span></span>
          <span class="entry-desc" data-i18n="entryMindmapDesc">阶段 0–4 全清单，点开每项看子知识点</span>
          <span class="entry-stats">
            <span><strong>{learn_total}</strong> <span data-i18n="statItems">清单项</span></span>
            <span><strong>686</strong> <span data-i18n="statSub">子知识点</span></span>
            <span><span class="req-badge" data-i18n="statMust">必学</span> <strong>{must_learn}</strong></span>
          </span>
          <span class="mini-bars">{stage_bars}</span>
        </a>
        <a class="entry-card" href="./docs/learning/fastapi-prerequisites.html">
          <span class="entry-head"><span class="entry-icon" aria-hidden="true">☑</span>
          <span class="entry-title" data-i18n="entryChecklist">FastAPI 学习清单</span>
          <span class="entry-arrow" aria-hidden="true">→</span></span>
          <span class="entry-desc" data-i18n="entryChecklistDesc">唯一进度记录，学完一项勾一项</span>
          <span class="entry-big"><strong data-learn-value>{learn_done}/{learn_total}</strong>
            <span data-learn-pct data-i18n-tpl="learnDone" data-a="{learn_percent}">清单勾选 · {learn_percent}%</span></span>
          <span class="progress-track" role="progressbar" aria-label="Checklist progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{learn_percent}"><span data-learn-bar style="width: {learn_percent}%"></span></span>
          <span class="mini-bars">{stage_bars}</span>
        </a>
        <a class="entry-card entry-card--current" data-next-card href="{next_href}">
          <span class="entry-head"><span class="entry-icon" aria-hidden="true">▶</span>
          <span class="entry-title" data-i18n="entryCurrent">当前学习</span>
          <span class="entry-arrow" aria-hidden="true">→</span></span>
          <span class="entry-desc" data-i18n="entryCurrentDesc">从阶段 1 开始，先补三块前置</span>
          <span class="prereq-list">{prereq_rows}</span>
          <span class="entry-current-note" data-i18n="entryCurrentNote">每块看详细版、跑配套示例、做章末自检；三块勾完再进阶段 1。</span>
          <span class="entry-next"><span data-i18n="entryNext">下一步</span>
            <strong data-next-label data-i18n="{next_i18n}">{next_label}</strong>
            <span class="entry-next-count" data-prereq-count>{prereq_done}/3</span></span>
          <span class="progress-track" role="progressbar" aria-label="Prerequisite progress" aria-valuemin="0" aria-valuemax="3" aria-valuenow="{prereq_done}"><span data-prereq-bar style="width: {round(prereq_done * 100 / 3)}%"></span></span>
        </a>
      </section>

      <noscript>
        <p class="noscript-note">All milestone content is visible without JavaScript. Search and filters require it.</p>
      </noscript>
    </main>

    <footer class="site-footer">
      <p>Updated {data.project.updated.isoformat()} · Static page generated from <code>docs/workbench/progress.json</code>.</p>
      <a href="{html.escape(repository_url, quote=True)}">code-chenxi/agent-starter</a>
    </footer>
  </div>
  <script type="application/json" id="search-index">{search_json}</script>
  <script type="application/json" id="checklist-data">{checklist_json}</script>
  <script src="./search.js?v={_asset_version('search.js')}" data-root="./" defer></script>
</body>
</html>
"""


def build_board_html(data: WorkbenchData) -> str:
    """Standalone 12-week project board page (served at /board/)."""
    total_weeks = len(data.weeks)
    cards = "".join(
        _week_card(data, week, prefix="../") for week in data.weeks
    )
    repository_url = _github_url(data, "").rstrip("/")
    search_entries = _search_index(data)
    search_json = json.dumps(
        search_entries, ensure_ascii=False, separators=(",", ":")
    ).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(data.project.name)} · 项目看板</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700&display=swap" rel="stylesheet">
  <link rel="icon" type="image/svg+xml" href="../favicon.svg">
  <link rel="stylesheet" href="../fonts.css">
  <link rel="stylesheet" href="../styles.css?v={_asset_version('styles.css')}">
  <script src="../app.js?v={_asset_version('app.js')}" defer></script>
</head>
<body>
    <header class="site-header">
      <a class="brand" href="../" aria-label="{html.escape(data.project.name)} home">
        <span class="brand-mark" aria-hidden="true">AS</span>
        <span>{html.escape(data.project.name)}</span>
        <span class="brand-badge" data-i18n="badge">学习台</span>
      </a>
      <div class="header-search">
        <input id="site-search" type="search" placeholder="搜清单、知识点、文档…（ / ）" data-i18n-ph="searchPh" autocomplete="off" aria-label="搜索学习内容">
        <div id="search-results" class="search-results" hidden></div>
      </div>
            <button class="nav-burger" type="button" aria-label="菜单" aria-expanded="false" aria-controls="top-nav">☰</button>
      <nav class="top-nav" id="top-nav" aria-label="Project links">
        <a href="../mindmap/" data-i18n="navMindmap">思维导图</a>
        <a href="../docs/learning/README.html" data-i18n="navNotes">学习笔记</a>
        <a href="./" data-i18n="navBoard" aria-current="page">项目看板</a>
        <a href="../code/" data-i18n="navCode">代码运行区</a>
        <a href="../docs/architecture.html" data-i18n="navArch">架构</a>
        <a href="{html.escape(repository_url, quote=True)}" data-i18n="navRepo">仓库</a>
        <button id="lang-toggle" class="theme-toggle" type="button" aria-label="Switch language">EN</button>
        <button id="theme-toggle" class="theme-toggle" type="button" aria-label="切换深色模式">深色</button>
      </nav>
    </header>
  <div class="page-shell">
    <main id="top">
      <section class="hero" aria-labelledby="board-title">
        <div class="hero-copy">
          <p class="eyebrow"><span class="status-dot" aria-hidden="true"></span><span data-i18n="boardEyebrow">12 周计划 · 已完成</span></p>
          <h1 id="board-title" data-i18n="weeksBoard">项目看板</h1>
        </div>
      </section>
      <section class="toolbar" aria-label="Filter milestones">
        <label class="filter-field">
          <span data-i18n="status">状态</span>
          <select id="workbench-status">
            <option value="all" data-i18n="allWeeks">全部周</option>
            <option value="completed" data-i18n="completed">已完成</option>
            <option value="in_progress" data-i18n="inProgress">进行中</option>
            <option value="pending" data-i18n="pending">待开始</option>
          </select>
        </label>
        <p id="filter-count" class="filter-count" aria-live="polite">Showing {total_weeks} weeks</p>
      </section>
      <section id="weeks" class="week-list" aria-label="Weekly milestones">{cards}
      </section>
      <p id="empty-state" class="empty-state" hidden data-i18n="noMatch">没有符合筛选的周。</p>
      <noscript>
        <p class="noscript-note">All milestone content is visible without JavaScript. Search and filters require it.</p>
      </noscript>
    </main>
    <footer class="site-footer">
      <p>Updated {data.project.updated.isoformat()} · Static page generated from <code>docs/workbench/progress.json</code>.</p>
      <a href="{html.escape(repository_url, quote=True)}">code-chenxi/agent-starter</a>
    </footer>
  </div>
  <script type="application/json" id="search-index">{search_json}</script>
  <script src="../search.js?v={_asset_version('search.js')}" data-root="../" defer></script>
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
