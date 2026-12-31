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
_CHECKLIST = _REPO_ROOT / "docs/workbench/checklist.json"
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
# Learning groups in display order: 阶段 0, 阶段 1 FastAPI (guides,
# deploy, howto), 阶段 2 项目实战 (key "app"), 阶段 3 Agent 开发
# (key "agent"), 配套知识, 附录 · 杂项 (key "misc", unchanged so
# saved ticks keep working).
_GROUPS: list[tuple[int | str, str, str]] = [
    (0, "阶段 0 Python 学习", "stage0"),
    (1, "教程-用户指南", "stage1"),
    (2, "高级用户指南", "stage2"),
    (3, "部署", "stage3"),
    ("howto", "如何操作 - 诀窍", "howto"),
    ("app", "阶段 2 项目实战", "app"),
    ("agent", "阶段 3 Agent 开发", "agent"),
    ("frontend", "阶段 4 前端开发", "frontend"),
    (4, "配套知识", "stage4"),
    ("misc", "附录 · 杂项", "misc"),
]


def _checklist_items() -> list[dict[str, object]]:
    """Checklist items with stable keys (``stage:token``) for sync.

    Data lives in ``docs/workbench/checklist.json`` (161 items);
    the old standalone checklist page was removed (#932) and
    ticking happens on the homepage / mindmap, keyed the same.
    """
    try:
        items = json.loads(_CHECKLIST.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return items if isinstance(items, list) else []


def _learning_progress() -> list[tuple[int, int]]:
    """Real checked/total counts per group, from checklist data.

    Returned in ``_GROUPS`` display order (howto between stages 3/4).
    """
    counts: dict[int | str, list[int]] = {key: [0, 0] for key, _, _ in _GROUPS}
    for item in _checklist_items():
        stage = item.get("stage")
        if stage in counts:
            counts[stage][1] += 1
            if item.get("done"):
                counts[stage][0] += 1
    return [(counts[key][0], counts[key][1]) for key, _, _ in _GROUPS]


def _checklist_stats() -> tuple[int, dict[str, bool]]:
    """Must-learn count and prerequisite checked state."""
    prereq = {"02-decorators": False, "07-pydantic": False, "04-async": False}
    stars = 0
    for item in _checklist_items():
        if item.get("star"):
            stars += 1
        label = str(item.get("label", ""))
        for key in prereq:
            if label.startswith(key + " "):
                prereq[key] = bool(item.get("done"))
    return stars, prereq


def _search_index(data: WorkbenchData) -> list[dict[str, str]]:
    """Search entries from mindmap nodes plus learning document titles."""
    entries: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    doc_cache: dict[str, str] = {}

    def clean(text: str, limit: int = 140) -> str:
        text = re.sub(r"!?\[([^\]]+)\]\([^)]+\)", r"\1", text)
        text = re.sub(r"[`*_>#]", "", text)
        # Drop checklist slug prefixes (01-appetizer, 04-controlflow)
        # wherever they lead a label or sit inside a summary.
        text = re.sub(r"(?<![\w-])\d{2}-[a-z][a-z0-9-]*\s+", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:limit] + ("…" if len(text) > limit else "")

    def clean_title(text: str) -> str:
        """Plain-text title: no Markdown syntax, no slug prefix.

        Underscores survive (``__enter__`` stays readable); only
        link/image syntax, code ticks and emphasis markers go.
        """
        text = re.sub(r"!?\[([^\]]+)\]\([^)]+\)", r"\1", text)
        text = text.replace("`", "")
        text = re.sub(r"(\*\*|~~|\*)", "", text)
        text = re.sub(r"^\d{2}-[a-z][a-z0-9-]*\s+", "", text.strip())
        return re.sub(r"\s+", " ", text).strip()

    def clean_path(text: str) -> str:
        if " › " not in text:
            return text
        return " › ".join(clean_title(part) for part in text.split(" › "))

    def doc_summary(md_rel: str, label: str = "") -> str:
        """One-sentence summary: paragraph after the matching heading,
        else the first paragraph after the title."""
        if md_rel not in doc_cache:
            try:
                doc_cache[md_rel] = (_REPO_ROOT / md_rel).read_text(
                    encoding="utf-8", errors="ignore")
            except OSError:
                doc_cache[md_rel] = ""
        text = doc_cache[md_rel]
        if not text:
            return ""
        needle = re.sub(r"^\d+(\.\d+)?[-\s]*", "", label).strip()
        lines = text.splitlines()
        start = 0
        if needle:
            for i, line in enumerate(lines):
                if line.startswith("#") and needle in line:
                    start = i + 1
                    break
        for line in lines[start:]:
            line = line.strip()
            if (line and not line.startswith(("#", "```", "|", "- ["))
                    and len(line) >= 12):
                return clean(line)
        return ""

    def add(title: str, path: str, url: str, kind: str,
            star: bool = False, summary: str = "",
            title_en: str = "", path_en: str = "", url_en: str = "",
            summary_en: str = "") -> None:
        title = re.sub(r"⭐\s*（12 周计划必学）", "必学", title)
        title = re.sub(r"⭐\s*必学", "必学", title).replace("⭐", "必学")
        title = clean_title(title)
        path = clean_path(path)
        path_en = clean_path(path_en)
        if path.startswith("docs/") and path.endswith(".md"):
            # Display the published English-slug URL, not the source path.
            path = doc_page_relpath(path)
        # Kind is part of the key: a checklist item and its document
        # share title+URL once slugs are stripped, but both rows
        # belong in the index (type filter relies on it).
        key = (title, url, kind)
        if title and url and key not in seen:
            seen.add(key)
            entry = {"t": title, "p": path, "u": url, "k": kind}
            if summary:
                entry["d"] = summary
            # Bilingual fields: English UI shows te/pe/de and
            # links to ue (the English twin page) instead.
            if title_en:
                entry["te"] = clean_title(title_en)
            if path_en:
                entry["pe"] = path_en
            if url_en:
                entry["ue"] = url_en
            if summary_en:
                entry["de"] = clean(summary_en)
            if star:
                entry["s"] = 1
            entries.append(entry)

    try:
        raw = _MINDMAP.read_text(encoding="utf-8")
        start = raw.find("const DATA=")
        # raw_decode stops at the end of the DATA object; a regex up
        # to the next statement could swallow whatever follows it,
        # silently emptying the mindmap search entries.
        tree = (
            json.JSONDecoder().raw_decode(raw[start + len("const DATA="):])[0]
            if start >= 0 else None
        )
    except (OSError, ValueError):
        tree = None
    if tree:
        def walk(node: dict, depth: int, trail: list[str],
                 parent_kind: str = "",
                 trail_en: list[str] | None = None) -> None:
            label = str(node.get("label", ""))
            label_en = str(node.get("label_en", "")) or label
            trail_en = trail_en or []
            # Checklist items carry a done flag wherever they sit
            # (FastAPI items nest one level deeper under their
            # parent group); their children are sub-topics.
            kind = ("清单项" if "done" in node
                    else "子知识点" if parent_kind == "清单项"
                    else "主题")
            if depth >= 1:
                link = str(node.get("link", ""))
                blob_prefix = ("https://github.com/code-chenxi/"
                               "agent-starter/blob/main/")
                if link.startswith(("../docs/", "../code/")):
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
                children = node.get("children") or []
                if children:
                    names = [str(c.get("label", "")) for c in children[:6]]
                    summary = "包含：" + "、".join(names) + (
                        f" 等 {len(children)} 项" if len(children) > 6 else "")
                elif link.startswith(blob_prefix):
                    from urllib.parse import unquote as _uq
                    inner = _uq(link[len(blob_prefix):]).partition("#")[0]
                    summary = (doc_summary(inner, label)
                               if inner.endswith(".md") else "")
                else:
                    summary = str(node.get("desc", ""))
                link_en = str(node.get("link_en", ""))
                if link_en.startswith(("../docs/", "../code/")):
                    link_en = "./" + link_en[len("../"):]
                if children:
                    names_en = [str(c.get("label_en", "")
                                    or c.get("label", ""))
                                for c in children[:6]]
                    summary_en = "Includes: " + ", ".join(names_en) + (
                        f" and {len(children) - 6} more"
                        if len(children) > 6 else "")
                else:
                    summary_en = str(node.get("desc_en", ""))
                add(label, " › ".join(trail), link, kind,
                    star=bool(node.get("star")), summary=clean(summary),
                    title_en=label_en, path_en=" › ".join(trail_en),
                    url_en=link_en, summary_en=summary_en)
            for child in node.get("children") or []:
                walk(child, depth + 1, trail + [label], kind,
                     trail_en + [label_en])
        walk(tree, 0, [])
    from app.workbench.code_render import code_files, code_page_relpath

    for code_file in code_files():
        summary = ""
        try:
            head = code_file.path.read_text(
                encoding="utf-8", errors="ignore")[:1500]
            m = re.search(r'"""(.+?)"""', head, re.S)
            if m:
                summary = m.group(1).strip().splitlines()[0]
            else:
                m = re.search(r"^#\s*(.+)$", head, re.M)
                summary = m.group(1) if m else ""
        except OSError:
            pass
        title_en = ""
        # Deterministic: the same slug can exist in several stage
        # groups (00-index in howto and stage3); glob order varies
        # by filesystem, so prefer the code file's own group and
        # sort the rest.  Without this the committed homepage only
        # matches the machine that generated it.
        group_dir = (f"stage{code_file.stage}"
                     if isinstance(code_file.stage, int)
                     else str(code_file.stage))
        en_candidates = sorted(
            (_REPO_ROOT / "docs/learning/stages").glob(
                f"*/{code_file.doc_slug}.en.md"),
            key=lambda d: (d.parent.name != group_dir, d.as_posix()))
        for en_doc in en_candidates:
            try:
                en_head = en_doc.read_text(
                    encoding="utf-8", errors="ignore")[:2000]
            except OSError:
                continue
            en_match = re.search(r"^# (.+)$", en_head, re.M)
            if en_match:
                title_en = re.sub(
                    r"^Stage \d+ [^·:]*·\s*", "",
                    en_match.group(1).strip())
                title_en = re.sub(
                    r"^(Project Practice|Agent Development|"
                    r"Companion Topics|Appendix) · ", "", title_en)
            break
        code_url = "./" + code_page_relpath(
            code_file.stage, code_file.slug)
        add(
            code_file.display_name,
            code_file.source_label,
            code_url,
            "代码",
            summary=clean(summary),
            title_en=title_en, path_en=code_file.source_label,
            url_en=code_url, summary_en=title_en,
        )
    # Architecture lives outside docs/learning and out of the top
    # bar; keep it findable through search + the homepage button.
    add("架构", "docs/architecture.md",
        "./docs/architecture.html", "文档",
        summary=doc_summary("docs/architecture.md"),
        title_en="Architecture", path_en="docs/architecture.en.html",
        url_en="./docs/architecture.en.html",
        summary_en=doc_summary("docs/architecture.en.md"))
    docs_root = _REPO_ROOT / "docs/learning"
    if docs_root.is_dir():
        for doc in sorted(docs_root.rglob("*.md")):
            if doc.name.endswith(".en.md"):
                continue  # English twin rides on the zh entry
            try:
                head = doc.read_text(encoding="utf-8", errors="ignore")[:2000]
            except OSError:
                continue
            title_match = re.search(r"^# (.+)$", head, re.M)
            if not title_match:
                continue
            rel = doc.relative_to(_REPO_ROOT).as_posix()
            url = _doc_url(rel)
            en_doc = doc.with_name(doc.stem + ".en.md")
            title_en = url_en = summary_en = ""
            if en_doc.is_file():
                en_rel = en_doc.relative_to(_REPO_ROOT).as_posix()
                try:
                    en_head = en_doc.read_text(
                        encoding="utf-8", errors="ignore")[:2000]
                except OSError:
                    en_head = ""
                en_match = re.search(r"^# (.+)$", en_head, re.M)
                if en_match:
                    title_en = en_match.group(1).strip()
                    url_en = _doc_url(en_rel)
                    summary_en = doc_summary(en_rel)
            add(title_match.group(1).strip(), rel, url, "文档",
                summary=doc_summary(rel),
                title_en=title_en,
                path_en=doc_page_relpath(
                    en_doc.relative_to(_REPO_ROOT).as_posix())
                if title_en else "",
                url_en=url_en, summary_en=summary_en)
    return entries


def _status_label(status: str) -> str:
    return {
        "completed": "已完成",
        "in_progress": "进行中",
        "pending": "待开始",
        "blocked": "已阻塞",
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
    links_markup = "".join(links) or '<span class="meta-muted">无 PR</span>'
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
    milestone = (
        _link(
            _github_url(data, f"milestone/{week.milestone}"),
            f"里程碑 {week.milestone}",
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
              <span>第 {week.number} 周</span>
              <span class="status-pill status-pill--{week.status}">{html.escape(_status_label(week.status))}</span>
            </div>
            <h2>{html.escape(week.title)}</h2>
          </div>
          <div class="week-links">
            {milestone}
          </div>
        </header>
        <p class="week-summary">{html.escape(week.summary)}</p>
        <div class="week-meta">
          <span><strong>{complete_tasks}/{len(week.tasks)}</strong> 个任务</span>
          <span><strong>{week.tests_passed}</strong> 个测试通过</span>
          <span>{html.escape(week.period)}</span>
        </div>
        {test_note}
        <ul class="task-list" aria-label="第 {week.number} 周任务">{tasks}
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
    # Homepage cards mirror the nav (six groups): 阶段 0 Python 学习 /
    # 阶段 1 FastAPI 学习 (guides + deployment + how-to) /
    # 阶段 2 项目实战 / 阶段 3 Agent 开发 / 配套知识 / 附录 · 杂项.
    by_key = {key: counts for (key, _, _), counts in zip(_GROUPS, stages)}
    fastapi_done = sum(by_key[k][0] for k in (1, 2, 3, "howto"))
    fastapi_total = sum(by_key[k][1] for k in (1, 2, 3, "howto"))
    card_defs = [
        ("0", "阶段 0 Python 学习", "stage0", by_key[0]),
        ("fastapi", "阶段 1 FastAPI 学习", "stage1",
         (fastapi_done, fastapi_total)),
        ("app", "阶段 2 项目实战", "app", by_key["app"]),
        ("agent", "阶段 3 Agent 开发", "agent", by_key["agent"]),
        ("frontend", "阶段 4 前端开发", "frontend", by_key["frontend"]),
        ("companion", "配套知识", "stage4",
         (by_key[4][0] + by_key["misc"][0],
          by_key[4][1] + by_key["misc"][1])),
    ]
    stage_cards = "".join(
        f'<a class="stage-card" href="{_doc_url(f"docs/learning/stages/{dirname}/README.md")}">'
        f'<span class="stage-name">{name}</span>'
        f'<span class="stage-count" data-stage-count="{key}" data-i18n-tpl="stageDone" data-a="{done}" data-b="{total}">{done}/{total} 已学</span>'
        f'<span class="progress-track"><span data-stage-bar="{key}" style="width: '
        f'{round(done * 100 / total) if total else 0}%"></span></span></a>'
        for key, name, dirname, (done, total) in card_defs
    )
    _, prereq = _checklist_stats()
    prereq_done = sum(prereq.values())
    prereq_items = (
        ("02-decorators", "prereqDec", "装饰器 · 配套 02", "todayDecDesc",
         "@app.get 的本质",
         "docs/learning/stages/misc/02-decorators.md"),
        ("07-pydantic", "prereqPyd", "Pydantic · 配套 07", "todayPydDesc",
         "BaseModel 声明即校验",
         "docs/learning/stages/misc/07-pydantic.md"),
        ("04-async", "prereqAsync", "async/await · 配套 04",
         "todayAsyncDesc", "协程与事件循环",
         "docs/learning/stages/misc/04-async.md"),
    )
    prereq_rows = "".join(
        f'<span class="prereq-row{" is-done" if prereq[key] else ""}" '
        f'data-prereq="misc:{key}">'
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
        next_i18n, next_label = "entryStage1", "阶段 1 · 教程-用户指南"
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
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{html.escape(data.project.tagline, quote=True)}">
  <title>{html.escape(data.project.name)} · 学习工作台</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700&display=swap" rel="stylesheet">
  <link rel="icon" type="image/svg+xml" href="./favicon.svg">
  <link rel="stylesheet" href="./fonts.css">
  <link rel="stylesheet" href="./styles.css?v={_asset_version('styles.css')}">
  <link rel="stylesheet" href="./header.css?v={_asset_version('header.css')}">
  <script src="./app.js?v={_asset_version('app.js')}" defer></script>
</head>
<body class="home">
  <a class="skip-link" href="#top">跳到主要内容</a>
    <header class="site-header">
      <a class="brand" href="#top" aria-label="{html.escape(data.project.name)} 首页">
        <span class="brand-mark" aria-hidden="true">AS</span>
        <span>{html.escape(data.project.name)}</span>
        <span class="brand-badge" data-i18n="badge">工作台</span>
      </a>
      <div class="header-search">
        <input id="site-search" type="search" placeholder="搜清单、知识点、文档…（ / ）" data-i18n-ph="searchPh" autocomplete="off" aria-label="搜索学习内容">
        <div id="search-results" class="search-results" hidden></div>
      </div>
            <button class="nav-burger" type="button" aria-label="菜单" aria-expanded="false" aria-controls="top-nav">☰</button>
      <nav class="top-nav" id="top-nav" aria-label="项目链接">
        <a href="./mindmap/"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="2.6"/><circle cx="4.5" cy="5" r="1.8"/><circle cx="19.5" cy="5" r="1.8"/><circle cx="4.5" cy="19" r="1.8"/><circle cx="19.5" cy="19" r="1.8"/><path d="M10.2 10.2 6 6.3M13.8 10.2l4.2-3.9M10.2 13.8 6 17.7M13.8 13.8l4.2 3.9"/></svg><span data-i18n="navMindmap">思维导图</span></a>
        <a href="./docs/learning/README.html"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 3h14v18H5z"/><path d="M9 8h6M9 12h6M9 16h4"/></svg><span data-i18n="navNotes">学习笔记</span></a>
        <a href="./code/"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 6l-6 6 6 6"/><path d="M16 6l6 6-6 6"/></svg><span data-i18n="navCode">代码运行区</span></a>
        <a href="./search/"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16M4 12h16M4 19h10"/></svg><span data-i18n="navSearch">索引</span></a>
        <div class="lang-menu"><button type="button" class="lang-btn" aria-haspopup="listbox" aria-expanded="false" aria-label="语言 / Language"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.7 3.8 9S14.5 18.4 12 21c-2.5-2.6-3.8-5.7-3.8-9S9.5 5.6 12 3z"/></svg><span class="lang-current">中文</span><svg class="lang-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button><div class="lang-options" role="listbox" hidden><button type="button" role="option" data-lang="zh" aria-selected="true"><span>中文</span><span class="lang-check" aria-hidden="true">✓</span></button><button type="button" role="option" data-lang="en" aria-selected="false"><span>English</span><span class="lang-check" aria-hidden="true">✓</span></button></div><select id="lang-select" hidden tabindex="-1" aria-hidden="true"><option value="zh">中文</option><option value="en">English</option></select></div>
        <button id="theme-toggle" class="theme-toggle" type="button" aria-label="切换深色模式"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 13.5A8.5 8.5 0 1 1 10.5 4a7 7 0 0 0 9.5 9.5z"/></svg><span class="theme-label">深色</span></button>
      </nav>
    </header>
  <div class="page-shell">
    <main id="top">
      <section class="hero" aria-labelledby="workbench-title">
        <div class="hero-copy">
          <h1 id="workbench-title" data-i18n="title">学习工作台</h1>
          <div class="hero-actions">
            <a class="btn btn--primary" data-next-card href="{next_href}"><svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 4.5v15l13-7.5z"/></svg><span data-i18n="continueLearning">继续学习</span> · <span data-next-label data-i18n="{next_i18n}">{next_label}</span></a>
            <a class="btn" href="./mindmap/"><svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="2.6"/><circle cx="4.5" cy="5" r="1.8"/><circle cx="19.5" cy="5" r="1.8"/><circle cx="4.5" cy="19" r="1.8"/><circle cx="19.5" cy="19" r="1.8"/><path d="M10.2 10.2 6 6.3M13.8 10.2l4.2-3.9M10.2 13.8 6 17.7M13.8 13.8l4.2 3.9"/></svg><span data-i18n="openMindmap">打开思维导图</span></a>
            <a class="btn" href="./docs/architecture.html"><svg class="btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.5 21 8l-9 4.5L3 8z"/><path d="m3 12.5 9 4.5 9-4.5"/><path d="m3 16.5 9 4.5 9-4.5"/></svg><span data-i18n="navArch">架构</span></a>
            <a class="btn" href="{html.escape(repository_url, quote=True)}"><svg class="btn-icon" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg><span data-i18n="githubRepo">GitHub 仓库</span></a>
          </div>
        </div>
        <div class="learn-strip" aria-label="学习进度">
          <span class="learn-strip-label" data-i18n="statLearn">学习进度</span>
          <strong data-learn-value>{learn_done}/{learn_total}</strong>
          <span class="progress-track" role="progressbar" aria-label="学习进度" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{learn_percent}"><span data-learn-bar style="width: {learn_percent}%"></span></span>
          <span data-learn-pct data-i18n-tpl="learnDone" data-a="{learn_percent}">清单勾选 · {learn_percent}%</span>
          <a class="learn-strip-link" href="./docs/learning/README.html" data-i18n="entryChecklist">学习索引</a>
        </div>
      </section>

      <section class="continue-card" id="continue-card" hidden>
        <span class="continue-label" data-i18n="continueReading">继续上次</span>
        <a id="continue-link" href="#"><span id="continue-title"></span>
        <span class="continue-meta" id="continue-meta"></span></a>
        <span class="progress-track"><span id="continue-bar" style="width:0%"></span></span>
      </section>

      <section class="learn-grid" aria-label="今日任务与学习阶段">
        <div class="today-card">
          <div class="today-head"><h2 data-i18n="today">今日任务</h2>
          <button type="button" class="today-edit" id="today-edit">设置</button></div>
          <p class="today-sub" data-i18n="todaySub">默认三块前置，可点「设置」自己改</p>
          <ul class="today-list" id="today-list"></ul>
          <div class="today-editor" id="today-editor" hidden>
            <textarea id="today-input" rows="4" placeholder="一行一个任务，例如：&#10;学完装饰器原理&#10;跑通 async 示例"></textarea>
            <div class="today-editor-actions">
              <button type="button" id="today-save">保存</button>
              <button type="button" id="today-reset">恢复默认</button>
              <button type="button" id="today-cancel">取消</button>
            </div>
          </div>
          <span class="entry-next"><span data-i18n="prereqProgress">今日进度</span>
            <span class="entry-next-count" data-prereq-count>{prereq_done}/3</span></span>
          <span class="progress-track" role="progressbar" aria-label="今日进度" aria-valuemin="0" aria-valuemax="3" aria-valuenow="{prereq_done}"><span data-prereq-bar style="width: {round(prereq_done * 100 / 3)}%"></span></span>
        </div>
        <div class="stages-card">
          <h2 data-i18n="stages">学习阶段</h2>
          <p class="today-sub" data-i18n="stagesSub">点阶段看计划与材料</p>
          <div class="stage-grid">{stage_cards}</div>
        </div>
      </section>


      <noscript>
        <p class="noscript-note">不启用 JavaScript 也能看到全部里程碑内容；搜索与筛选需要 JavaScript。</p>
      </noscript>
      </section>
    </main>

    <footer class="site-footer">
      <p>更新于 {data.project.updated.isoformat()} · 静态页面由 <code>docs/workbench/progress.json</code> 生成。</p>
      <a href="{html.escape(repository_url, quote=True)}">code-chenxi/agent-starter</a>
    </footer>
  </div>
  <script type="application/json" id="search-index">{search_json}</script>
  <script type="application/json" id="checklist-data">{checklist_json}</script>
  <script src="./search.js?v={_asset_version('search.js')}" data-root="./" defer></script>
  <script src="./context-menu.js?v={_asset_version('context-menu.js')}" data-root="./" defer></script>
</body>
</html>
"""


def build_search_html(data: WorkbenchData) -> str:
    """Search page with the project board merged in as a tab.

    Served at /search/; /board/ is a redirect stub to /search/#board.
    """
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
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>索引 · 学习工作台</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700&display=swap" rel="stylesheet">
  <link rel="icon" type="image/svg+xml" href="../favicon.svg">
  <link rel="stylesheet" href="../fonts.css">
  <link rel="stylesheet" href="../styles.css?v={_asset_version('styles.css')}">
  <link rel="stylesheet" href="../header.css?v={_asset_version('header.css')}">
  <link rel="stylesheet" href="./search.css?v={_asset_version('search/search.css')}">
  <script src="../app.js?v={_asset_version('app.js')}" defer></script>
</head>
<body>
    <header class="site-header">
      <a class="brand" href="../" aria-label="{html.escape(data.project.name)} 首页">
        <span class="brand-mark" aria-hidden="true">AS</span>
        <span>{html.escape(data.project.name)}</span>
        <span class="brand-badge" data-i18n="badge">工作台</span>
      </a>
      <div class="header-search">
        <input id="site-search" type="search" placeholder="搜清单、知识点、文档…（ / ）" data-i18n-ph="searchPh" autocomplete="off" aria-label="搜索学习内容">
        <div id="search-results" class="search-results" hidden></div>
      </div>
            <button class="nav-burger" type="button" aria-label="菜单" aria-expanded="false" aria-controls="top-nav">☰</button>
      <nav class="top-nav" id="top-nav" aria-label="项目链接">
        <a href="../mindmap/"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="2.6"/><circle cx="4.5" cy="5" r="1.8"/><circle cx="19.5" cy="5" r="1.8"/><circle cx="4.5" cy="19" r="1.8"/><circle cx="19.5" cy="19" r="1.8"/><path d="M10.2 10.2 6 6.3M13.8 10.2l4.2-3.9M10.2 13.8 6 17.7M13.8 13.8l4.2 3.9"/></svg><span data-i18n="navMindmap">思维导图</span></a>
        <a href="../docs/learning/README.html"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 3h14v18H5z"/><path d="M9 8h6M9 12h6M9 16h4"/></svg><span data-i18n="navNotes">学习笔记</span></a>
        <a href="../code/"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 6l-6 6 6 6"/><path d="M16 6l6 6-6 6"/></svg><span data-i18n="navCode">代码运行区</span></a>
        <a href="./" aria-current="page"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16M4 12h16M4 19h10"/></svg><span data-i18n="navSearch">索引</span></a>
        <div class="lang-menu"><button type="button" class="lang-btn" aria-haspopup="listbox" aria-expanded="false" aria-label="语言 / Language"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.7 3.8 9S14.5 18.4 12 21c-2.5-2.6-3.8-5.7-3.8-9S9.5 5.6 12 3z"/></svg><span class="lang-current">中文</span><svg class="lang-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button><div class="lang-options" role="listbox" hidden><button type="button" role="option" data-lang="zh" aria-selected="true"><span>中文</span><span class="lang-check" aria-hidden="true">✓</span></button><button type="button" role="option" data-lang="en" aria-selected="false"><span>English</span><span class="lang-check" aria-hidden="true">✓</span></button></div><select id="lang-select" hidden tabindex="-1" aria-hidden="true"><option value="zh">中文</option><option value="en">English</option></select></div>
        <button id="theme-toggle" class="theme-toggle" type="button" aria-label="切换深色模式"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 13.5A8.5 8.5 0 1 1 10.5 4a7 7 0 0 0 9.5 9.5z"/></svg><span class="theme-label">深色</span></button>
      </nav>
    </header>
  <div class="page-shell">
    <main id="top">
      <div class="page-tabs" role="tablist" aria-label="搜索与项目看板">
        <button type="button" class="page-tab is-on" data-tab="search">索引</button>
        <button type="button" class="page-tab" data-tab="board" data-i18n="weeksBoard">项目看板</button>
      </div>
      <section id="tab-search" class="search-main">
        <div class="search-box">
          <input id="q" type="search" placeholder="输入关键词，搜全部清单、子知识点、文档、代码…" autocomplete="off" aria-label="搜索关键词">
        </div>
        <div class="filters" role="group" aria-label="类型筛选">
          <span class="filter-label">类型</span>
          <button type="button" class="chip is-on" data-type="">全部</button>
          <button type="button" class="chip" data-type="清单项">清单项</button>
          <button type="button" class="chip" data-type="子知识点">子知识点</button>
          <button type="button" class="chip" data-type="文档">文档</button>
          <button type="button" class="chip" data-type="代码">代码</button>
          <button type="button" class="chip" data-type="主题">主题</button>
        </div>
        <div class="filters" role="group" aria-label="阶段筛选">
          <span class="filter-label">阶段</span>
          <button type="button" class="chip is-on" data-stage="">全部</button>
          <button type="button" class="chip" data-stage="0">阶段 0 Python 学习</button>
          <button type="button" class="chip" data-stage="fastapi">阶段 1 FastAPI 学习</button>
          <button type="button" class="chip" data-stage="app">阶段 2 项目实战</button>
          <button type="button" class="chip" data-stage="agent">阶段 3 Agent 开发</button>
          <button type="button" class="chip" data-stage="frontend">阶段 4 前端开发</button>
          <button type="button" class="chip" data-stage="4">配套知识</button>
          <label class="must-toggle"><input type="checkbox" id="must"> 只看必学</label>
        </div>
        <p class="result-count" id="result-count" aria-live="polite">索引加载中…</p>
        <div id="results" aria-busy="true"><p class="search-loading">正在加载索引…</p></div>
        <nav class="pager" id="pager" aria-label="分页"></nav>
      </section>
      <section id="tab-board" hidden>
      <section class="hero" aria-labelledby="board-title">
        <div class="hero-copy">
          <p class="eyebrow"><span class="status-dot" aria-hidden="true"></span><span data-i18n="boardEyebrow">项目看板 · 已完成</span></p>
          <h1 id="board-title" data-i18n="weeksBoard">项目看板</h1>
        </div>
      </section>
      <section class="toolbar" aria-label="筛选里程碑">
        <label class="filter-field">
          <span data-i18n="status">状态</span>
          <select id="workbench-status">
            <option value="all" data-i18n="allWeeks">全部周</option>
            <option value="completed" data-i18n="completed">已完成</option>
            <option value="in_progress" data-i18n="inProgress">进行中</option>
            <option value="pending" data-i18n="pending">待开始</option>
          </select>
        </label>
        <p id="filter-count" class="filter-count" aria-live="polite">显示 {total_weeks} / {total_weeks} 周</p>
      </section>
      <section id="weeks" class="week-list" aria-label="每周里程碑">{cards}
      </section>
      <p id="empty-state" class="empty-state" hidden data-i18n="noMatch">没有符合筛选的周。</p>
      <noscript>
        <p class="noscript-note">不启用 JavaScript 也能看到全部里程碑内容；搜索与筛选需要 JavaScript。</p>
      </noscript>
      </section>
    </main>
    <footer class="site-footer">
      <p>更新于 {data.project.updated.isoformat()} · 静态页面由 <code>docs/workbench/progress.json</code> 生成。</p>
      <a href="{html.escape(repository_url, quote=True)}">code-chenxi/agent-starter</a>
    </footer>
  </div>
  <script type="application/json" id="search-index">{search_json}</script>
  <script src="./search-page.js?v={_asset_version('search/search-page.js')}"></script>
  <script src="../search.js?v={_asset_version('search.js')}" data-root="../" defer></script>
  <script src="../context-menu.js?v={_asset_version('context-menu.js')}" data-root="../" defer></script>
</body>
</html>
"""


# Back-compat alias: the board now lives in the search page tab.
build_board_html = build_search_html


def build_board_redirect_html() -> str:
    """Old /board/ URL -> merged search page board tab."""
    return """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>项目看板 · 学习工作台</title>
<meta http-equiv="refresh" content="0; url=../search/#board">
<link rel="canonical" href="../search/#board">
<script>location.replace("../search/#board");</script>
</head>
<body><p>项目看板已合并到<a href="../search/#board">搜索页</a>。</p></body>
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
