"""Render ``examples/`` Python files into an in-site code playground.

Pages land in ``docs/workbench/code/`` (index plus one page per file,
grouped by stage) at build time, reusing the doc pages' CSS/JS so
highlighting, copy/run buttons, language, theme and responsive
layouts match the rest of the workbench.  Generated pages are build
artifacts (see ``.gitignore``); CI regenerates them on every deploy.
"""

from __future__ import annotations

import html
import json
import shutil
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
</head>
<body>
<header class="site-header">
  <a class="brand" href="{up}index.html"><span class="brand-mark">AS</span>
  <span>Agent Starter</span>
  <span class="brand-badge" data-i18n="badge">学习台</span></a>
  <div class="header-search">
    <input id="site-search" type="search" data-i18n-ph="searchPh"
      placeholder="搜清单、知识点、文档…（ / ）" autocomplete="off" aria-label="搜索学习内容">
    <div id="search-results" class="search-results" hidden></div>
  </div>
  <button class="nav-burger" id="nav-burger" type="button" aria-label="菜单" aria-expanded="false" aria-controls="top-nav">☰</button>
  <nav class="top-nav" id="top-nav">
    <a href="{up}mindmap/" data-i18n="mindmap">思维导图</a>
    <a href="{up}docs/learning/README.html" data-i18n="notes">学习笔记</a>
    <a href="{up}board/" data-i18n="board">项目看板</a>
    <a href="{up}code/" data-i18n="code" aria-current="page">代码运行区</a>
    <a href="{up}docs/architecture.html" data-i18n="arch">架构</a>
    <a href="https://github.com/code-chenxi/agent-starter" data-i18n="repo">仓库</a>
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


def _code_block(path: Path) -> str:
    source = path.read_text(encoding="utf-8").rstrip("\n")
    highlighted = _highlight_code(source, "python")
    inner = highlighted if highlighted is not None else html.escape(source)
    pre_cls = ' class="hl"' if highlighted is not None else ""
    return (
        '<div class="code-block"><div class="code-head">'
        '<span class="code-lang">python</span>'
        '<span class="code-actions">'
        '<button type="button" class="code-run" '
        'data-i18n="run">运行</button>'
        '<button type="button" class="code-copy" '
        'data-i18n="copy">复制</button></span></div>'
        f'<pre{pre_cls}><code class="language-python">{inner}'
        "</code></pre>"
        '<pre class="code-output" hidden></pre></div>'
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
            f"{items}</details>"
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
                f"{lines} 行</span></span></div>"
                f"{_code_block(path)}</section>"
            )
    return (
        '<button type="button" class="code-list-btn" id="code-list-btn" '
        'data-i18n="codeList">文件列表</button>'
        '<div class="code-scrim" id="code-scrim"></div>'
        '<div class="code-layout">'
        f'<nav class="code-list" aria-label="examples">{"".join(groups)}</nav>'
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
        f"{lines} 行</span></p>"
        f"{_code_block(path)}"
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
