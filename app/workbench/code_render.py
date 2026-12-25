"""Render ``examples/`` Python files as Jupyter-style notebooks.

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
_EXAMPLES_ROOT = _REPO_ROOT / "examples"
_OUT_ROOT = _REPO_ROOT / "docs" / "workbench" / "code"
_STAGE_NAMES = [
    "阶段 0 · 前置基础", "阶段 1 · 官方教程", "阶段 2 · 进阶主题",
    "阶段 3 · 部署", "阶段 4 · 配套知识",
]


def example_files(
    examples_root: Path = _EXAMPLES_ROOT,
) -> list[tuple[int, Path]]:
    """(stage, path) for every ``examples/stageN/*.py``, sorted."""
    found: list[tuple[int, Path]] = []
    for stage in range(5):
        stage_dir = examples_root / f"stage{stage}"
        if stage_dir.is_dir():
            found.extend(
                (stage, path) for path in sorted(stage_dir.glob("*.py"))
            )
    return found


def code_page_relpath(stage: int, name: str) -> str:
    """Workbench-root-relative URL path for one example page."""
    return f"code/stage{stage}/{Path(name).stem}.html"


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
    <a href="{up}mindmap/" data-i18n="mindmap">思维导图</a>
    <a href="{up}docs/learning/README.html" data-i18n="notes">学习笔记</a>
    <a href="{up}code/" data-i18n="code" aria-current="page">代码运行区</a>
    <a href="{up}search/" data-i18n="search">索引</a>
    <button id="lang-toggle" class="theme-toggle" type="button">EN</button>
    <button id="theme-toggle" class="theme-toggle" type="button">深色</button>
  </nav>
</header>
<main class="code-main">
{body}
</main>
<script>{js}</script>
<script src="{up}search.js" data-root="{up}" defer></script>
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
            cells.append(Cell("markdown", str(doc).strip()))
        else:
            cells.append(Cell("code", text))
    return cells


def _notebook(path: Path) -> str:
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


def _doc_links(stage: int, path: Path, up: str) -> str:
    slug = path.stem.replace("_", "-")
    base = f"{up}docs/learning/stages/stage{stage}"
    return (
        '<span class="code-doc-links">'
        f'<a href="{base}/detailed/{slug}.html" '
        'data-i18n="detailedDoc">01-学习版</a>'
        f'<a href="{base}/concise/{slug}.html" '
        'data-i18n="conciseDoc">02-复习版</a></span>'
    )


def _index_body(files: list[tuple[int, Path]]) -> str:
    """Single-page playground: stage-grouped file list + code pane.

    Every file's highlighted block is embedded once; switching only
    toggles visibility and the URL hash (``#stage0/09_decorators``),
    so there is no card grid and no page reload.  Per-file pages are
    still generated for search deep links.
    """
    groups: list[str] = []
    panes: list[str] = []
    for stage in range(5):
        in_stage = [path for s, path in files if s == stage]
        if not in_stage:
            continue
        items = "".join(
            f'<button type="button" class="code-file" '
            f'data-target="stage{stage}/{path.stem}" '
            f'title="{html.escape(path.name)}">'
            f"{html.escape(path.name)}</button>"
            for path in in_stage
        )
        open_attr = " open" if stage == 0 else ""
        groups.append(
            f"<details{open_attr}><summary>"
            f'<span data-i18n="stage{stage}">{_STAGE_NAMES[stage]}</span>'
            f'<span class="code-count">{len(in_stage)}</span></summary>'
            f'<div class="nav-children">{items}</div></details>'
        )
        for path in in_stage:
            lines = len(path.read_text(encoding="utf-8").splitlines())
            panes.append(
                f'<section class="code-pane-file" '
                f'id="pane-stage{stage}-{path.stem}" '
                f'data-key="stage{stage}/{path.stem}" hidden>'
                '<div class="code-pane-head">'
                f"<h1>{html.escape(path.name)}</h1>"
                f'<span class="code-meta">examples/stage{stage}/'
                f"{html.escape(path.name)} · "
                f'<span data-i18n-tpl="codeLines" data-a="{lines}">'
                f"{lines} 行</span></span>"
                f"{_doc_links(stage, path, '../')}</div>"
                f"{_notebook(path)}</section>"
            )
    return (
        '<button type="button" class="code-list-btn" id="code-list-btn" '
        'data-i18n="codeList">文件列表</button>'
        '<div class="code-scrim" id="code-scrim"></div>'
        '<div class="code-layout">'
        '<button type="button" class="code-expand-btn" id="code-expand-btn" '
        'aria-label="展开文件列表" title="展开文件列表">»</button>'
        '<nav class="code-list" aria-label="examples">'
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


def _file_body(stage: int, path: Path) -> str:
    lines = len(path.read_text(encoding="utf-8").splitlines())
    return (
        f'<p class="crumb"><a href="../#stage{stage}/{path.stem}" '
        'data-i18n="backCode">返回代码运行区</a>'
        f" · examples/stage{stage}/{html.escape(path.name)}</p>"
        f"<h1>{html.escape(path.name)}</h1>"
        f'<p class="reading-meta"><span data-i18n="stage{stage}">'
        f"{_STAGE_NAMES[stage]}</span> · "
        f'<span data-i18n-tpl="codeLines" data-a="{lines}">'
        f"{lines} 行</span> "
        f"{_doc_links(stage, path, '../../')}</p>"
        f"{_notebook(path)}"
    )


def build_code_site(
    examples_root: Path = _EXAMPLES_ROOT,
    out_root: Path = _OUT_ROOT,
) -> int:
    """Render all example files into ``out_root``; return file count."""
    files = example_files(examples_root)
    if out_root.exists():
        shutil.rmtree(out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "index.html").write_text(
        _chrome(title="代码运行区", up="../", body=_index_body(files)),
        encoding="utf-8",
    )
    for stage, path in files:
        target = out_root / f"stage{stage}" / f"{path.stem}.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            _chrome(
                title=path.name, up="../../", body=_file_body(stage, path)
            ),
            encoding="utf-8",
        )
    return len(files)
