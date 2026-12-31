"""Render learning Python files as Jupyter-style notebooks.

Every group reads ``<lab>/<section>/main.py`` from its own lab:
``python-lab/`` （阶段 0 Python 学习）, ``ai-lab/`` （阶段 1 FastAPI
学习：tutorial/advanced guides, deploy, howto), ``app-lab/``
（阶段 2 项目实战）, ``agent-lab/`` （阶段 3 Agent 开发）,
``companion-lab/`` （配套知识） and ``misc-lab/`` （附录 · 杂项）.
Section directory names match the learning-doc file names under
``docs/learning/stages/<group>/``, so each code page links to its
companion doc.

Pages land in ``docs/workbench/code/`` (index plus one page per file,
grouped by stage) at build time, reusing the doc pages' CSS/JS so
highlighting, copy/run buttons, language, theme and responsive
layouts match the rest of the workbench.  Each file is split into
notebook cells (module docstring -> markdown cell; top-level blocks
separated by blank lines / section comments -> code cells with an
``In [n]:`` gutter, per-cell run, and a visually separate
``Out[n]:`` output cell).  Generated pages are build artifacts
(see ``.gitignore``); CI regenerates them on every deploy.
"""

from __future__ import annotations

import ast
import html
import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from app.workbench.docs_render import (
    _CHROME_STRINGS,
    _DOC_CSS,
    _DOC_JS,
    _FASTAPI_STUB,
    _PYDANTIC_STUB,
    _highlight_code,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OUT_ROOT = _REPO_ROOT / "docs" / "workbench" / "code"
# Display order (six groups): 阶段 0 / 阶段 1 FastAPI (guides,
# deploy, howto) / 阶段 2 项目实战 / 阶段 3 Agent 开发 / 配套知识 /
# 附录 · 杂项.  Each group reads ``<lab>/<section>/main.py``; keys
# keep the historical stage numbers (2 = 高级用户指南) so code/
# URLs stay put, and the newer groups use keys "app" / "agent" /
# "misc".
_GROUPS: list[tuple[int | str, str, str]] = [
    (0, "阶段 0 Python 学习", "python-lab"),
    (1, "教程-用户指南", "ai-lab/tutorial"),
    (2, "高级用户指南", "ai-lab/advanced"),
    (3, "部署", "ai-lab/deploy"),
    ("howto", "如何操作 - 诀窍", "ai-lab/howto"),
    ("app", "阶段 2 项目实战", "app-lab"),
    ("agent", "阶段 3 Agent 开发", "agent-lab"),
    (4, "配套知识", "companion-lab"),
    ("misc", "配套知识", "misc-lab"),
]
_FASTAPI_GROUPS = (1, 2, 3, "howto")
_STAGE_NAMES = {key: name for key, name, _ in _GROUPS}


def _group_dir(stage: int | str) -> str:
    return f"stage{stage}" if isinstance(stage, int) else stage


def _i18n_key(stage: int | str) -> str:
    if isinstance(stage, int):
        return f"stage{stage}"
    return {
        "howto": "stageHowto",
        "app": "stageApp",
        "agent": "stageAgent",
        "frontend": "stageFrontend",
    }.get(stage, "stageMisc")


@dataclass(frozen=True)
class CodeFile:
    """One playground file and how it is labelled and linked."""

    stage: int | str
    path: Path
    # Page/hash key; keeps the historical stem form
    # (``01_first_steps``) so existing code/ URLs keep working.
    slug: str
    # Companion learning-doc slug (``01-first-steps``).
    doc_slug: str
    # Label shown in the file list and page heading.
    display_name: str
    # Repository-relative source path shown next to the heading.
    source_label: str


def _doc_title(repo_root: Path, stage: int | str, slug: str) -> str:
    """Chinese learning-doc title for the file list, slug fallback."""
    doc = (repo_root / "docs" / "learning" / "stages"
           / _group_dir(stage) / f"{slug}.md")
    try:
        for line in doc.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
                title = re.sub(r"\s*⭐.*$", "", title)
                title = re.sub(r"（清单[^）]*）$", "", title)
                title = re.sub(
                    r"^(阶段 0 Python 学习|阶段 2 项目实战|"
                    r"阶段 3 Agent 开发|附录 · 杂项|阶段 3 杂项) · ",
                    "", title)
                return title.strip() or f"{slug}/main.py"
    except OSError:
        pass
    return f"{slug}/main.py"


def code_files(
    repo_root: Path = _REPO_ROOT,
) -> list[CodeFile]:
    """Every playground file, grouped by stage and sorted.

    Each group reads ``<lab>/<section>/main.py`` from its lab
    directory (see ``_GROUPS``).
    """
    found: list[CodeFile] = []
    for stage, _name, lab in _GROUPS:
        lab_dir = repo_root / lab
        if not lab_dir.is_dir():
            continue
        for section in sorted(
            (d for d in lab_dir.iterdir() if d.is_dir()),
            key=lambda d: ({"00-features": 0, "00-python-types": 1}.get(d.name, 2), d.name),
        ):
            main = section / "main.py"
            if not main.is_file():
                for cand in ("App.tsx", "main.tsx", "index.tsx",
                             "App.ts", "main.ts"):
                    if (section / cand).is_file():
                        main = section / cand
                        break
                else:
                    continue
            found.append(CodeFile(
                stage=stage,
                path=main,
                slug=section.name.replace("-", "_"),
                doc_slug=section.name,
                display_name=_doc_title(repo_root, stage, section.name),
                source_label=f"{lab}/{section.name}/{main.name}",
            ))
    return found


def example_files(
    repo_root: Path = _REPO_ROOT,
) -> list[tuple[int | str, Path]]:
    """(stage, path) pairs for every playground file, sorted."""
    return [(f.stage, f.path) for f in code_files(repo_root)]


def code_page_relpath(stage: int | str, name: str) -> str:
    """Workbench-root-relative URL path for one code page.

    ``name`` may be a slug (``01_first_steps``) or a file name
    (``09_decorators.py``); both map to the same page.
    """
    return f"code/{_group_dir(stage)}/{Path(name).stem}.html"


def _chrome(*, title: str, up: str, body: str) -> str:
    js = (
        _DOC_JS.replace(
            "__STRINGS__",
            json.dumps(_CHROME_STRINGS, ensure_ascii=False),
        )
        .replace("__FASTAPI_STUB__", json.dumps(_FASTAPI_STUB))
        .replace("__PYDANTIC_STUB__", json.dumps(_PYDANTIC_STUB))
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · Agent Starter</title>
<link rel="icon" type="image/svg+xml" href="{up}favicon.svg">
<link rel="stylesheet" href="{up}fonts.css">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700&display=swap" rel="stylesheet">
<script>try{{var t=localStorage.getItem('workbench-theme');if(t)document.documentElement.dataset.theme=t;}}catch(e){{}}</script>
<style>{_DOC_CSS}</style>
<link rel="stylesheet" href="{up}header.css">
</head>
<body>
<header class="site-header">
  <a class="brand" href="{up}index.html"><span class="brand-mark">AS</span>
  <span>Agent Starter</span>
  <span class="brand-badge" data-i18n="badge">工作台</span></a>
  <div class="header-search">
    <input id="site-search" type="search" data-i18n-ph="searchPh"
      placeholder="搜清单、知识点、文档…（ / ）" autocomplete="off" aria-label="搜索学习内容">
    <div id="search-results" class="search-results" hidden></div>
  </div>
  <button class="nav-burger" id="nav-burger" type="button" aria-label="菜单" aria-expanded="false" aria-controls="top-nav">☰</button>
  <nav class="top-nav" id="top-nav">
    <a href="{up}mindmap/"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="2.6"/><circle cx="4.5" cy="5" r="1.8"/><circle cx="19.5" cy="5" r="1.8"/><circle cx="4.5" cy="19" r="1.8"/><circle cx="19.5" cy="19" r="1.8"/><path d="M10.2 10.2 6 6.3M13.8 10.2l4.2-3.9M10.2 13.8 6 17.7M13.8 13.8l4.2 3.9"/></svg><span data-i18n="mindmap">思维导图</span></a>
    <a href="{up}docs/learning/README.html"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 3h14v18H5z"/><path d="M9 8h6M9 12h6M9 16h4"/></svg><span data-i18n="notes">学习索引</span></a>
    <a href="{up}code/" aria-current="page"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 6l-6 6 6 6"/><path d="M16 6l6 6-6 6"/></svg><span data-i18n="code">代码运行区</span></a>
    <a href="{up}search/"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16M4 12h16M4 19h10"/></svg><span data-i18n="search">索引</span></a>
    <div class="lang-menu"><button type="button" class="lang-btn" aria-haspopup="listbox" aria-expanded="false" aria-label="语言 / Language"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.7 3.8 9S14.5 18.4 12 21c-2.5-2.6-3.8-5.7-3.8-9S9.5 5.6 12 3z"/></svg><span class="lang-current">中文</span><svg class="lang-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button><div class="lang-options" role="listbox" hidden><button type="button" role="option" data-lang="zh" aria-selected="true"><span>中文</span><span class="lang-check" aria-hidden="true">✓</span></button><button type="button" role="option" data-lang="en" aria-selected="false"><span>English</span><span class="lang-check" aria-hidden="true">✓</span></button></div><select id="lang-select" hidden tabindex="-1" aria-hidden="true"><option value="zh">中文</option><option value="en">English</option></select></div>
    <button id="theme-toggle" class="theme-toggle" type="button"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 13.5A8.5 8.5 0 1 1 10.5 4a7 7 0 0 0 9.5 9.5z"/></svg><span class="theme-label">深色</span></button>
  </nav>
</header>
<main class="code-main">
{body}
</main>
<script>{js}</script>
<script src="{up}search.js" data-root="{up}" defer></script>
<script src="{up}context-menu.js" data-root="{up}" defer></script>
</body>
</html>
"""


@dataclass(frozen=True)
class Cell:
    kind: str  # "code" | "markdown"
    source: str


_SECTION_RE = re.compile(r"^#\s*-{3,}")


def split_cells(source: str) -> list[Cell]:
    """Split a module into notebook cells.

    The module docstring becomes a markdown cell.  Remaining
    top-level statements are grouped: a new cell starts after a
    blank line or at a ``# ----`` section comment; comments directly
    above a statement travel with it.  Every non-blank source line
    lands in exactly one cell, in order.
    """
    lines = source.rstrip("\n").splitlines()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return [Cell("code", "\n".join(lines))]
    if not tree.body:
        return [Cell("code", "\n".join(lines))]

    spans: list[tuple[int, int, bool]] = []  # start, end, is_docstring
    for index, node in enumerate(tree.body):
        start = node.lineno
        for deco in getattr(node, "decorator_list", []):
            start = min(start, deco.lineno)
        # Comments directly above the statement belong to it.
        while start > 1 and lines[start - 2].startswith("#"):
            start -= 1
        is_doc = (
            index == 0
            and isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        )
        spans.append((start, node.end_lineno or start, is_doc))

    # Group statement indexes into cells.
    groups: list[list[int]] = [[0]]
    for i in range(1, len(spans)):
        prev_end = spans[i - 1][1]
        start = spans[i][0]
        section = bool(_SECTION_RE.match(lines[start - 1]))
        if spans[i - 1][2] or start - prev_end > 1 or section:
            groups.append([i])
        else:
            groups[-1].append(i)

    cells: list[Cell] = []
    for group in groups:
        first, last = group[0], group[-1]
        start = 1 if first == 0 else spans[first][0]
        end = len(lines) if last == len(spans) - 1 else spans[last][1]
        if first > 0:
            # Orphan lines between cells (comments separated from the
            # next statement by a blank): keep them with the cell
            # they are adjacent to, else with this one.
            prev_end = spans[first - 1][1]
            orphan = [
                n for n in range(prev_end + 1, start)
                if lines[n - 1].strip()
            ]
            if orphan and orphan[0] > prev_end + 1:
                start = orphan[0]
            elif orphan:
                # Adjacent to previous cell: append there instead.
                prev = cells[-1]
                extra = "\n".join(
                    lines[prev_end:orphan[-1]]
                ).strip("\n")
                cells[-1] = Cell(
                    prev.kind, f"{prev.source}\n{extra}"
                )
        text = "\n".join(lines[start - 1:end]).strip("\n")
        if spans[first][2] and len(group) == 1:
            doc = ast.literal_eval(
                "\n".join(lines[spans[first][0] - 1:spans[first][1]])
            )
            # Comment lines above the docstring (e.g. the ai-lab
            # run command on line 1) belong to this cell too.
            lead = [
                line for line in lines[:spans[first][0] - 1]
                if line.strip()
            ]
            text = "\n".join([*lead, str(doc).strip()])
            cells.append(Cell("markdown", text))
        else:
            cells.append(Cell("code", text))
    return cells


def _notebook(path: Path) -> str:
    if path.suffix in (".tsx", ".ts"):
        source = path.read_text(encoding="utf-8")
        return (
            '<div class="code-block"><div class="code-head">'
            f"<span>{path.name}</span></div>"
            f"<pre><code>{html.escape(source)}</code></pre></div>"
        )
    """Notebook cells for one file: In[n] code + Out[n] output."""
    cells = split_cells(path.read_text(encoding="utf-8"))
    parts: list[str] = []
    number = 0
    for cell in cells:
        if cell.kind == "markdown":
            body = "<br>".join(
                html.escape(line) for line in cell.source.splitlines()
            )
            parts.append(
                '<div class="nb-cell nb-md"><div class="nb-gutter">'
                '</div><div class="nb-md-body">'
                f"{body}</div></div>"
            )
            continue
        number += 1
        highlighted = _highlight_code(cell.source, "python")
        inner = (
            highlighted if highlighted is not None
            else html.escape(cell.source)
        )
        pre_cls = ' class="hl"' if highlighted is not None else ""
        parts.append(
            '<div class="nb-cell code-block" data-nb="1">'
            '<div class="nb-row nb-in-row">'
            '<div class="nb-gutter">'
            '<span class="nb-in-label">In&nbsp;[&nbsp;]:</span>'
            '<button type="button" class="code-run" '
            'aria-label="运行" title="运行">▶</button></div>'
            '<div class="nb-code">'
            '<button type="button" class="code-copy nb-copy" '
            'data-i18n="copy">复制</button>'
            f'<pre{pre_cls}><code class="language-python">{inner}'
            "</code></pre></div></div>"
            '<div class="nb-row nb-out" hidden>'
            '<div class="nb-gutter">'
            '<span class="nb-out-label">Out[&nbsp;]:</span></div>'
            '<pre class="code-output"></pre></div>'
            "</div>"
        )
    return (
        '<div class="nb-toolbar">'
        '<button type="button" class="nb-run-all" '
        'data-i18n-title="runAll" title="运行全部" '
        'aria-label="运行全部">'
        '<svg viewBox="0 0 24 24" width="15" height="15" '
        'fill="currentColor" aria-hidden="true">'
        '<path d="M4 5v14l9-7z"/><path d="M12 5v14l9-7z"/></svg>'
        '</button>'
        f'<span class="nb-cells" data-i18n-tpl="codeCells" '
        f'data-a="{number}">{number} 个 cell</span></div>'
        f'<div class="notebook">{"".join(parts)}</div>'
    )


def _doc_links(code_file: CodeFile, up: str) -> str:
    # Section slug == learning-doc file name in every group
    # (app-lab/01-project-structure -> stages/app/01-project-structure).
    base = f"{up}docs/learning/stages/{_group_dir(code_file.stage)}"
    href = f"{base}/{code_file.doc_slug}.html"
    return (
        '<span class="code-doc-links">'
        f'<a href="{href}" '
        'data-i18n="learningDoc">学习文档</a></span>'
    )


def _index_body(files: list[CodeFile]) -> str:
    """Single-page playground: stage-grouped file list + code pane.

    Every file's highlighted block is embedded once; switching only
    toggles visibility and the URL hash (``#stage0/09_decorators``),
    so there is no card grid and no page reload.  Per-file pages are
    still generated for search deep links.
    """
    groups: list[str] = []
    fastapi_blocks: list[str] = []
    panes: list[str] = []
    for stage, _name, _lab in _GROUPS:
        if stage == "misc":
            # 杂项文件并入配套知识组（上一组已渲染时跳过单列）。
            continue
        in_stage = [f for f in files if f.stage == stage]
        if stage == 4:
            in_stage = in_stage + [f for f in files if f.stage == "misc"]
        gdir = _group_dir(stage)
        if not in_stage:
            continue
        items = "".join(
            f'<button type="button" class="code-file" '
            f'data-target="{_group_dir(f.stage)}/{f.slug}" '
            f'title="{html.escape(f.source_label)}">'
            f"{html.escape(f.display_name)}</button>"
            for f in in_stage
        )
        open_attr = " open" if stage == 0 else ""
        block = (
            f"<details{open_attr}><summary>"
            f'<span data-i18n="{_i18n_key(stage)}">{_STAGE_NAMES[stage]}</span>'
            f'<span class="code-count">{len(in_stage)}</span></summary>'
            f'<div class="nav-children">{items}</div></details>'
        )
        if stage in _FASTAPI_GROUPS:
            fastapi_blocks.append(block)
            if stage == "howto":
                total = sum(
                    1 for f in files if f.stage in _FASTAPI_GROUPS
                )
                groups.append(
                    "<details><summary>"
                    "<span>阶段 1 FastAPI 学习</span>"
                    f'<span class="code-count">{total}</span></summary>'
                    f'<div class="nav-children">{"".join(fastapi_blocks)}'
                    "</div></details>"
                )
        else:
            groups.append(block)
        for f in in_stage:
            gdir = _group_dir(f.stage)
            lines = len(f.path.read_text(encoding="utf-8").splitlines())
            panes.append(
                f'<section class="code-pane-file" '
                f'id="pane-{gdir}-{f.slug}" '
                f'data-key="{gdir}/{f.slug}" hidden>'
                '<div class="code-pane-head">'
                f"<h1>{html.escape(f.display_name)}</h1>"
                f'<span class="code-meta">'
                f"{html.escape(f.source_label)} · "
                f'<span data-i18n-tpl="codeLines" data-a="{lines}">'
                f"{lines} 行</span></span>"
                f"{_doc_links(f, '../')}</div>"
                f"{_notebook(f.path)}</section>"
            )
    return (
        '<button type="button" class="code-list-btn" id="code-list-btn" '
        'data-i18n="codeList">文件列表</button>'
        '<div class="code-scrim" id="code-scrim"></div>'
        '<div class="code-layout">'
        '<button type="button" class="code-expand-btn" id="code-expand-btn" '
        'aria-label="展开文件列表" title="展开文件列表">»</button>'
        '<nav class="code-list" aria-label="code files">'
        '<div class="code-list-head"><h2 data-i18n="codeList">文件列表</h2>'
        '<button type="button" class="code-collapse-btn" '
        'id="code-collapse-btn" aria-label="折叠文件列表" '
        'title="折叠文件列表">«</button></div>'
        f'{"".join(groups)}</nav>'
        f'<div class="code-pane">{"".join(panes)}</div>'
        "</div>"
        "<script>(function(){"
        "var files=[].slice.call(document.querySelectorAll('.code-file'));"
        "var panes=[].slice.call(document.querySelectorAll('.code-pane-file'));"
        "function show(key){var hit=null;"
        "panes.forEach(function(p){var on=p.dataset.key===key;"
        "p.hidden=!on;if(on)hit=p;});"
        "if(!hit&&panes.length){hit=panes[0];hit.hidden=false;"
        "key=hit.dataset.key;}"
        "files.forEach(function(b){var on=b.dataset.target===key;"
        "b.classList.toggle('is-active',on);"
        "if(on){var d=b.closest('details');if(d)d.open=true;"
        "b.scrollIntoView({block:'nearest'});}});"
        "document.body.classList.remove('code-list-open');"
        "if(location.hash.slice(1)!==key)"
        "history.replaceState(null,'','#'+key);}"
        "files.forEach(function(b){b.addEventListener('click',function(){"
        "show(b.dataset.target);});});"
        "var btn=document.getElementById('code-list-btn');"
        "if(btn)btn.addEventListener('click',function(){"
        "document.body.classList.toggle('code-list-open');});"
        "var scrim=document.getElementById('code-scrim');"
        "if(scrim)scrim.addEventListener('click',function(){"
        "document.body.classList.remove('code-list-open');});"
        "function setCollapsed(on){document.body.classList.toggle('code-list-collapsed',on);"
        "try{localStorage.setItem('code-list-collapsed',on?'1':'0');}catch(e){}}"
        "try{if(localStorage.getItem('code-list-collapsed')==='1')"
        "document.body.classList.add('code-list-collapsed');}catch(e){}"
        "var cb=document.getElementById('code-collapse-btn');"
        "if(cb)cb.addEventListener('click',function(){setCollapsed(true);});"
        "var eb=document.getElementById('code-expand-btn');"
        "if(eb)eb.addEventListener('click',function(){setCollapsed(false);});"
        "window.addEventListener('hashchange',function(){"
        "show(location.hash.slice(1));});"
        "show(location.hash.slice(1));"
        "})();</script>"
    )


def _file_body(code_file: CodeFile) -> str:
    lines = len(
        code_file.path.read_text(encoding="utf-8").splitlines()
    )
    return (
        f'<p class="crumb"><a href="../#{_group_dir(code_file.stage)}/'
        f'{code_file.slug}" '
        'data-i18n="backCode">返回代码运行区</a>'
        f" · {html.escape(code_file.source_label)}</p>"
        f"<h1>{html.escape(code_file.display_name)}</h1>"
        f'<p class="reading-meta">'
        f'<span data-i18n="{_i18n_key(code_file.stage)}">'
        f"{_STAGE_NAMES[code_file.stage]}</span> · "
        f'<span data-i18n-tpl="codeLines" data-a="{lines}">'
        f"{lines} 行</span> "
        f"{_doc_links(code_file, '../../')}</p>"
        f"{_notebook(code_file.path)}"
    )


def build_code_site(
    out_root: Path = _OUT_ROOT,
    repo_root: Path = _REPO_ROOT,
) -> int:
    """Render all code files into ``out_root``; return file count."""
    files = code_files(repo_root)
    if out_root.exists():
        shutil.rmtree(out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "index.html").write_text(
        _chrome(title="代码运行区", up="../", body=_index_body(files)),
        encoding="utf-8",
    )
    for code_file in files:
        target = (
            out_root / _group_dir(code_file.stage)
            / f"{code_file.slug}.html"
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            _chrome(
                title=code_file.display_name,
                up="../../",
                body=_file_body(code_file),
            ),
            encoding="utf-8",
        )
    return len(files)
