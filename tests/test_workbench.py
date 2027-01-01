import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.workbench import (
    WorkbenchData,
    WorkbenchDataError,
    build_board_html,
    build_workbench_html,
    load_workbench_data,
)
from app.workbench.__main__ import main
from app.workbench.build import MAX_WORKBENCH_DATA_BYTES

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "docs/workbench/progress.json"


def test_progress_data_covers_all_weeks_and_tasks():
    data = load_workbench_data(DATA_PATH)
    tasks = [task for week in data.weeks for task in week.tasks]

    assert [week.number for week in data.weeks] == list(range(1, 13))
    assert len(tasks) == 62
    # Board data is self-contained: no per-week doc links.
    assert all(not hasattr(week, "doc") for week in data.weeks)
    assert all(task.issue is not None for task in tasks)
    assert data.project.repository == "code-chenxi/agent-starter"


def test_generated_html_is_deterministic_and_contains_the_complete_plan():
    data = load_workbench_data(DATA_PATH)

    first = build_workbench_html(data)
    second = build_workbench_html(data)

    assert first == second
    # Board merged into the search page tab; no board top-nav item.
    assert "weeks-details" not in first
    assert 'href="./board/"' not in first
    assert 'href="./search/"' in first
    board = build_board_html(data)
    for number in range(1, 13):
        assert f"第 {number} 周" in board
    assert "W01-T01" in board
    assert "W12-T05" in board
    # Top navigation spans the full viewport width on home and board:
    # the header sits outside the 1080px .page-shell, like other pages.
    for page in (first, board):
        assert page.index('<header class="site-header">') < page.index(
            '<div class="page-shell">'
        )
    styles = (ROOT / "docs/workbench/styles.css").read_text(encoding="utf-8")
    assert "min-height: 56px; gap: 20px; padding: 0 20px;" in styles
    # Checked checklist items: dimmed text, green check, no strikethrough.
    from app.workbench.docs_render import _DOC_CSS

    assert "line-through" not in _DOC_CSS
    assert "accent-color:#16a34a" in _DOC_CSS
    assert ".check-item.is-done{color:var(--muted)}" in _DOC_CSS
    # Custom checkbox: no native white square on dark, green checked state.
    assert ".check-box{appearance:none" in _DOC_CSS
    assert "background:var(--surface-2)" in _DOC_CSS
    assert ".check-box:checked{background:#16a34a" in _DOC_CSS
    # Check mark is a centered SVG (the rotated-border pseudo-element
    # rendered skewed/off-center).
    assert "center/12px 12px no-repeat" in _DOC_CSS
    assert ".check-box:checked::after" not in _DOC_CSS
    # Mindmap follows the site theme: pre-paint reads workbench-theme
    # (falling back to system), toggle persists back to the same key.
    mindmap_html = (ROOT / "docs/workbench/mindmap/index.html").read_text(
        encoding="utf-8"
    )
    mindmap_js = (ROOT / "docs/workbench/mindmap/mindmap.js").read_text(
        encoding="utf-8"
    )
    assert 'data-theme="light"' not in mindmap_html
    assert "localStorage.getItem('workbench-theme')" in mindmap_html
    assert "prefers-color-scheme: dark" in mindmap_html
    assert "localStorage.setItem('workbench-theme'" in mindmap_js
    # Old standalone checklist page is gone; data lives in JSON,
    # ticking on homepage/mindmap, entries via 学习索引.
    assert not (ROOT / "docs/learning/fastapi-prerequisites.md").exists()
    assert (ROOT / "docs/workbench/checklist.json").is_file()
    # Soft warm light theme (米白底) unified across pages.
    assert "--bg: #f4f1ea" in styles and "--surface: #faf7f0" in styles
    assert "--bg:#f4f1ea" in _DOC_CSS and "--surface:#faf7f0" in _DOC_CSS
    mindmap_css = (ROOT / "docs/workbench/mindmap/mindmap.css").read_text(
        encoding="utf-8")
    assert "--bg:#f4f1ea" in mindmap_css
    # Code font is self-hosted JetBrains Mono (no Google Fonts dependency),
    # unified at 13.5px/1.7 across doc and code-area blocks.
    assert "pre,code,kbd,samp{font-family:var(--font-code)}" in _DOC_CSS
    assert "font-size:13.5px" in _DOC_CSS and "line-height:1.7" in _DOC_CSS
    fonts_css = (ROOT / "docs/workbench/fonts.css").read_text(encoding="utf-8")
    assert fonts_css.count("@font-face") == 4
    for name in ("400", "600", "700", "400-italic"):
        assert (ROOT / f"docs/workbench/fonts/jetbrains-mono-{name}.woff2").exists()
    assert 'href="./fonts.css"' in first
    assert 'href="../fonts.css"' in board
    assert "family=JetBrains" not in first + board
    assert "Issue #169" in board
    assert "PR #173" in board
    # Assets carry a content-hash version so a browser cache can
    # never pair new HTML with a stale app.js (dead language toggle).
    assert re.search(r'href="\./styles\.css\?v=[0-9a-f]{10}"', first)
    assert re.search(
        r'<script src="\./app\.js\?v=[0-9a-f]{10}" defer></script>', first
    )
    assert "<script src=\"http" not in first
    assert "<link rel=\"stylesheet\" href=\"http" not in first


def test_generated_summary_counts_tasks_completion_and_latest_tests():
    rendered = build_workbench_html(load_workbench_data(DATA_PATH))

    # Homepage is learning-first now: project stat cards moved off
    # (board keeps the record); learning progress strip remains.
    assert "62/62 tasks complete" not in rendered
    assert "learn-strip" in rendered
    assert "data-learn-value" in rendered
    # Week 12 historical record stays untouched (on the board page).
    board = build_board_html(load_workbench_data(DATA_PATH))
    assert "<strong>370</strong> 个测试通过" in board
    assert "agent-starter//blob" not in rendered
    assert "静态工作台已上线" in board


def test_generated_html_escapes_repository_text():
    payload = load_workbench_data(DATA_PATH).model_dump(mode="json")
    payload["project"]["name"] = '<script>alert("project")</script>'
    payload["weeks"][0]["title"] = '<img src=x onerror="alert(1)">'
    payload["weeks"][0]["tasks"][0]["title"] = "<b>unsafe</b>"
    data = WorkbenchData.model_validate(payload)

    rendered = build_workbench_html(data) + build_board_html(data)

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


def test_load_rejects_oversized_data_file(tmp_path):
    path = tmp_path / "progress.json"
    shipped = DATA_PATH.read_text(encoding="utf-8")
    path.write_text(
        shipped + " " * MAX_WORKBENCH_DATA_BYTES, encoding="utf-8"
    )

    with pytest.raises(WorkbenchDataError, match="byte limit"):
        load_workbench_data(path)


@pytest.mark.parametrize(
    "content",
    [
        '{"project": NaN}',
        '{"project": Infinity}',
        '{"project": 1e999}',
        '{"project": ' + "9" * 1001 + "}",
        "[" * 101 + "1" + "]" * 101,
        "[" * 10000 + "1" + "]" * 10000,
        "not json",
    ],
)
def test_load_rejects_non_strict_or_malformed_json(tmp_path, content):
    path = tmp_path / "progress.json"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(WorkbenchDataError, match="cannot load"):
        load_workbench_data(path)


def test_load_rejects_invalid_utf8_and_missing_file(tmp_path):
    path = tmp_path / "progress.json"
    path.write_bytes(b"\xff\xfe{}")

    with pytest.raises(WorkbenchDataError, match="UTF-8"):
        load_workbench_data(path)
    with pytest.raises(WorkbenchDataError, match="cannot load"):
        load_workbench_data(tmp_path / "missing.json")


def test_load_rejects_schema_violation_without_echoing_content(tmp_path):
    payload = load_workbench_data(DATA_PATH).model_dump(mode="json")
    payload["project"]["name"] = "private-marker-name"
    payload["weeks"] = payload["weeks"][:-1]
    path = tmp_path / "progress.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(WorkbenchDataError, match="invalid") as excinfo:
        load_workbench_data(path)
    assert "private-marker-name" not in str(excinfo.value)


def test_cli_reports_bad_data_and_exits_1(tmp_path, capsys):
    path = tmp_path / "progress.json"
    path.write_text('{"project": NaN}', encoding="utf-8")

    exit_code = main(
        ["--data", str(path), "--output", str(tmp_path / "index.html")]
    )

    assert exit_code == 1
    assert "cannot load workbench data" in capsys.readouterr().out
    assert not (tmp_path / "index.html").exists()


def test_docs_render_in_site_pages() -> None:
    from app.workbench.docs_render import _Renderer, doc_page_relpath

    assert doc_page_relpath("docs/learning/README.md") == (
        "docs/learning/README.html"
    )
    from pathlib import Path

    renderer = _Renderer(Path("docs/learning/README.md"))
    body = renderer.render(
        "# T\n\n``` text\nx\n```\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n"
        "[学习索引](README.md)\n"
    )
    assert "<pre><code" in body
    assert "<table>" in body
    assert "README.html" in body


def test_code_annotation_diagram_renders_as_html() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    body = renderer.render(
        "before\n\n"
        '<div class="code-annot" style="margin:0 0 18px">\n'
        '<div style="font-family:var(--font-code);font-size:13.5px;'
        'line-height:2.1">\n'
        '<span style="border:2.5px dashed #3b82f6">async def</span>\n'
        "</div>\n"
        "<div>legend</div>\n"
        "</div>\n\n"
        "after\n"
    )
    # Diagram passes through as real HTML, not escaped source, and the
    # surrounding paragraphs stay separate.
    assert '<div class="code-annot"' in body
    assert "border:2.5px dashed #3b82f6" in body
    assert "&lt;div" not in body
    assert "<p>before</p>" in body and "<p>after</p>" in body
    # Window card frame: three dots, figure name top-right, and no
    # caption below the annotation diagram.
    assert 'class="annot-card"' in body
    assert body.count('class="annot-dot"') == 3
    # Top-right card name is always 标注图.
    assert '<span class="annot-name">标注图</span>' in body
    assert "图：" not in body
    # Legend folds into a collapsible quote block.
    assert '<details class="fold-quote annot-fold">' in body
    assert "<summary>这些命令的作用</summary>" in body


def test_01_first_steps_annotation_legend_title() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    path = Path("docs/learning/stages/stage1/01-first-steps.md")
    text = path.read_text(encoding="utf-8")
    # Annotation sits right below the simplest FastAPI code block.
    code = 'return {"message": "Hello World"}\n```'
    assert text.index(code) < text.index('data-legend-title=')
    assert text.index('data-legend-title=') < text.index(
        "将其复制到 `main.py` 文件中。"
    )
    body = _Renderer(path).render(text)
    assert "<summary>这段代码的作用</summary>" in body
    # Card name top-right is 标注图, not the 本节目标 heading above it.
    assert '<span class="annot-name">标注图</span>' in body
    assert '<span class="annot-name">本节目标</span>' not in body
    for color in ("#3b82f6", "#22c55e", "#f97316", "#a855f7", "#ec4899"):
        # Each dashed box color appears again in its legend entry.
        assert body.count(f"border:2.5px dashed {color}") >= 2
    # Duplicated admonition labels collapse to one; titled ones stay.
    assert "提示：提示" not in body
    assert "注意：注意" not in body
    assert "注意：技术细节" in body


def test_auto_annotation_below_multiline_python() -> None:
    from pathlib import Path

    from app.workbench.code_annot import auto_annot_html
    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    body = renderer.render(
        "```python\n"
        "from fastapi import FastAPI\n\n"
        "app = FastAPI()\n\n"
        '@app.get("/items/{item_id}")\n'
        "async def read_item(item_id: int):\n"
        '    return {"item_id": item_id}\n'
        "```\n"
    )
    # Diagram + folded legend below the code block, naming the
    # actual route from the code.
    assert 'class="annot-card"' in body
    assert "<summary>这段代码的作用</summary>" in body
    assert "GET /items/{item_id}" in body
    assert body.index('class="code-block"') < body.index(
        'class="annot-card"')
    # Judgement: terminal output, JSON and trivial blocks get none.
    assert auto_annot_html("$ uv run fastapi dev\nINFO ok", "console") is None
    assert auto_annot_html('{"a": 1,\n "b": 2}', "json") is None
    assert auto_annot_html("x = 1\nprint(x)", "python") is None
    assert auto_annot_html("import os\nimport sys", "python") is None
    # A hand-written diagram right after the block suppresses auto.
    body2 = renderer.render(
        "```python\n"
        "from fastapi import FastAPI\n"
        "app = FastAPI()\n"
        '@app.get("/")\n'
        "async def root():\n"
        '    return {"message": "hi"}\n'
        "```\n\n"
        '<div class="code-annot" data-legend-title="这段代码的作用">\n'
        "<div>diagram</div>\n<div>legend</div>\n</div>\n"
    )
    assert body2.count('class="annot-card"') == 1


def test_fold_quote_details_renders_collapsible() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    body = renderer.render(
        '<details class="fold-quote"><summary>改用 pip</summary>\n\n'
        '使用 `pip install "fastapi[standard]"` 安装。\n\n'
        "阅读[虚拟环境指南](https://fastapi.tiangolo.com/zh/virtual-environments/)"
        "了解详细步骤。\n\n"
        "</details>\n"
    )
    assert '<details class="fold-quote"><summary>改用 pip</summary>' in body
    assert "<code>pip install" in body
    assert 'href="https://fastapi.tiangolo.com/zh/virtual-environments/"' in body
    assert "&lt;details" not in body


def test_00_tutorial_uv_is_inline_code_link() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _DOC_CSS, _Renderer

    text = Path(
        "docs/learning/stages/stage1/00-tutorial.md"
    ).read_text(encoding="utf-8")
    assert "安装 [`uv`](../../tools/01-uv-install.md)，然后" in text
    assert "uv-icon.svg" not in text
    assert not Path(
        "docs/learning/stages/stage1/assets/uv-icon.svg"
    ).exists()
    renderer = _Renderer(Path("docs/learning/stages/stage1/00-tutorial.md"))
    body = renderer.inline("安装 [`uv`](../../tools/01-uv-install.md)，然后")
    assert "<code>uv</code>" in body
    assert "tools/01-uv-install.html" in body
    assert "inline-icon" not in body
    assert 'article a[href*="uv-install"] code{background:#303038;' in _DOC_CSS
    assert "color:#34d399" in _DOC_CSS
    assert 'article a[href*="uv-install"]:has(>code)::after' in _DOC_CSS


def test_00_tutorial_detail_blocks_are_collapsed_fold_quotes() -> None:
    from pathlib import Path

    text = Path(
        "docs/learning/stages/stage1/00-tutorial.md"
    ).read_text(encoding="utf-8")
    assert text.startswith("# 教程-用户指南")
    # 这些命令的作用 is now the annotation diagram legend, folded
    # by the renderer; the other two stay plain fold-quotes.
    assert '<div class="code-annot"' in text
    for title in ("FastAPI 安装选项", "改用 pip"):
        assert f'<details class="fold-quote"><summary>{title}</summary>' in text
    # Never expanded by default, never a plain quote block.
    assert '<details class="fold-quote" open' not in text
    assert "详情：" not in text


def test_hl_lines_fence_and_official_headings_reach_toc() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    body = renderer.render(
        "## 本节目标\n\n"
        "```Python hl_lines=\"2\"\n"
        "x = 1\n"
        "```\n\n"
        "#### 查看 { #check-it }\n\n"
        "text\n\n"
        "## 标注图\n"
    )
    # The attributed fence must open/close as one code block, not flip
    # parity and swallow the rest of the page.
    assert '<h4 id="check-it">查看</h4>' in body
    assert "{ #check-it }" not in body
    assert '<h2 id="标注图">标注图</h2>' in body
    assert (4, "查看", "check-it") in renderer.toc
    assert any(text == "标注图" for _, text, _ in renderer.toc)


def test_section_goals_render_as_fold_quote() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    body = renderer.render(
        "## 本节目标\n\n- 目标一\n- 目标二\n\n官方正文。\n\n## 下一节\n"
    )
    assert (
        '<details class="fold-quote goals-fold">'
        '<summary id="本节目标">本节目标</summary>'
    ) in body
    assert "<li>目标二</li></ul></details>" in body
    assert body.index("</details>") < body.index("<p>官方正文。</p>")
    assert (2, "本节目标", "本节目标") in renderer.toc


def test_warning_quotes_render_red() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    body = renderer.render(
        "> **注意**\n>\n> 内容。\n\n> **提示：提示**\n>\n> 内容。\n"
    )
    assert '<blockquote class="quote-warn">' in body
    assert body.count("<blockquote>") == 1


def test_console_progress_block_renders_interactive_terminal() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _DOC_JS, _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    body = renderer.render(
        '```console\n$ uv add "fastapi[standard]"\n\n---> 100%\n```\n'
    )
    assert 'class="code-block term-block" data-term' in body
    assert 'class="term-dots"' in body
    assert 'class="term-tab active" data-shell="ps"' in body
    assert 'data-shell="bash"' in body
    assert 'PS&gt; uv add' in body or 'PS> uv add' in body
    assert 'data-copy="uv add &quot;fastapi[standard]&quot;"' in body
    assert 'data-kind="progress"' in body
    assert "---> 100%" not in body
    assert 'class="term-fast"' in body and "fast" in body
    assert "restart" in _DOC_JS


def test_stage0_repl_block_renders_terminal() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _DOC_JS, _Renderer

    src = "```python\nfor n in range(2, 4):\n    print(n)\n\n# 输出: 2\n# 输出: 3\n```\n"
    body = _Renderer(
        Path("docs/learning/stages/stage0/04-controlflow.md")
    ).render(src)
    assert 'class="code-block term-block" data-term' in body
    assert '<span class="code-lang">python</span>' in body
    assert 'data-kind="cmd" data-text="for n in range(2, 4):"' in body
    # Command text is in the HTML itself, visible before the
    # typing animation runs (regression: empty cmd rows).
    assert '>for n in range(2, 4):</span>' in body
    assert '>    print(n)</span>' in body
    # The reveal JS must not contain a literal newline inside a
    # string literal; that syntax error killed every handler on
    # the page (terminal typing and Pyodide Run alike).
    assert "split('\\n')" in _DOC_JS
    assert "split('\n')" not in _DOC_JS
    assert "threshold:0" in _DOC_JS
    assert 'data-kind="out">2</span>' in body
    assert "&gt;&gt;&gt;" not in body and "# 输出" not in body
    # Copy is pure code, no output lines.
    assert 'data-copy="for n in range(2, 4):\n    print(n)"' in body
    # Pure code (no output) stays a highlighted block.
    plain = _Renderer(
        Path("docs/learning/stages/stage0/04-controlflow.md")
    ).render("```python\nx = 1\nprint(x)\n```\n")
    assert "term-block" not in plain
    assert '<pre class="hl">' in plain
    # Other stages are untouched even with the output marker.
    other = _Renderer(
        Path("docs/learning/stages/stage1/01-first-steps.md")
    ).render(src)
    assert "term-block" not in other


def test_pyodide_print_capture_uses_stringio() -> None:
    # Regression: setStdout alone lost intermediate cells' print
    # output in the browser; capture Python-side via StringIO.
    from app.workbench.docs_render import _DOC_JS

    assert "_wb_out=_wb_io.StringIO()" in _DOC_JS
    assert "_wb_sys.stdout=_wb_out" in _DOC_JS
    # Output returns as the single runPythonAsync call's value,
    # not via globals (which showed "(no output)" in browser).
    assert "JSON.parse(await py.runPythonAsync(wrapped))" in _DOC_JS
    assert "_wb_captured_out" not in _DOC_JS
    # Line-reveal spans drop newline text nodes; run/copy must
    # re-join .code-line spans or a leading comment swallows
    # the whole cell (print showed "(no output)").
    assert "function codeTextOf" in _DOC_JS
    assert "codeTextOf(block.querySelector('code'))" in _DOC_JS


def test_context_menu_uses_doc_text_variable() -> None:
    # Regression: doc/code pages define --text (not --ink); using
    # --ink fell back to #111 on the dark surface, so menu items
    # rendered invisible in an empty black box.
    from pathlib import Path

    js = Path("docs/workbench/context-menu.js").read_text(
        encoding="utf-8")
    assert "color:var(--text,var(--ink,#111))" in js
    # Copy actions toast, reload replaces mark-done, every item
    # carries an inline SVG icon, notes entry sits near home.
    assert '"复制成功"' in js and '"Copied"' in js
    assert "top:18px" in js  # toast slides in top-centre
    assert '"重新加载"' in js and '"Reload"' in js
    assert "location.reload()" in js
    assert "标记完成" not in js
    assert "currentColor" in js and "createElementNS" in js
    assert '"去学习索引"' in js and '"Learning index"' in js
    assert "docs/learning/README" in js
    assert "innerHTML" not in js


def test_stage_plans_fold_long_lists() -> None:
    from pathlib import Path

    for rel in ("docs/learning/stages/stage0/README.md",
                "docs/learning/stages/stage1/README.md"):
        text = Path(rel).read_text(encoding="utf-8")
        assert text.count('<details class="fold-list"') >= 5
        # First group open, the rest folded.
        assert '<details class="fold-list" open>' in text
        assert text.count('<details class="fold-list" open>') == 1


def test_platform_specific_terminal_commands_are_not_converted() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    bash = renderer.render(
        "```console\n"
        "$ curl -LsSf https://astral.sh/uv/install.sh | sh\n"
        "```\n\n"
        "```console\n"
        "$ wget -qO- https://astral.sh/uv/install.sh | sh\n"
        "```\n"
    )
    assert bash.count('<span class="code-lang">bash</span>') == 2
    assert "term-tab" not in bash
    assert "install.ps1" not in bash
    assert "PS&gt; irm" not in bash and "PS> irm" not in bash
    assert "$ curl -LsSf https://astral.sh/uv/install.sh | sh" in bash
    assert "$ wget -qO- https://astral.sh/uv/install.sh | sh" in bash

    powershell = renderer.render(
        "```pwsh-session\n"
        'PS> powershell -ExecutionPolicy ByPass -c '
        '"irm https://astral.sh/uv/install.ps1 | iex"\n'
        "```\n"
    )
    assert '<span class="code-lang">powershell</span>' in powershell
    assert "term-tab" not in powershell
    assert "install.sh" not in powershell

    generic = renderer.render("```console\n$ uv self update\n```\n")
    assert 'class="term-tab active" data-shell="ps"' in generic
    assert 'data-shell="bash"' in generic


def test_content_tabs_render_official_tab_structure() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _DOC_CSS, _DOC_JS, _Renderer

    renderer = _Renderer(Path("docs/learning/tools/01-uv-install.md"))
    body = renderer.render(
        Path("docs/learning/tools/01-uv-install.md").read_text(
            encoding="utf-8"
        )
    )
    # Official structure: standalone installer, inspect-script tip,
    # uv completion, uvx completion, uninstall binaries.
    assert body.count("data-content-tabs") == 5
    for title in (
        "macOS 和 Linux",
        "Windows",
        "Bash",
        "Zsh",
        "fish",
        "Elvish",
        "PowerShell / pwsh",
    ):
        assert f">{title}</button>" in body
    assert body.count('class="content-tab-panel') == 16
    assert 'class="content-tab active"' in body
    assert "===" not in body and "####" not in body
    # Commands inside tabs stay verbatim under their own shell:
    # no PowerShell/Bash switcher, curl never becomes irm.
    assert "$ curl -LsSf https://astral.sh/uv/install.sh | sh" in body
    assert "PS&gt; powershell -ExecutionPolicy ByPass" in body
    assert "$ rm ~/.local/bin/uv ~/.local/bin/uvx" in body
    # Only the generic commands outside tabs (pipx/pip/cargo/self
    # update/pip upgrade/cache clean) keep the shell switcher.
    assert body.count('class="term-tabs"') == 6
    # Platform sections outside tabs are fixed too: Homebrew shows
    # as bash, WinGet as PowerShell, neither gets a switcher.
    assert 'data-text="$ brew install uv"' in body
    assert 'data-text="PS&gt; winget install' in body
    # Uninstall steps stay one ordered list.
    assert body.count("<ol>") == 1
    # Underline-selected tab bar, theme variables, click switching.
    assert ".content-tab.active{color:var(--accent)" in _DOC_CSS
    assert "border-bottom-color:var(--accent)" in _DOC_CSS
    assert "[data-content-tabs]" in _DOC_JS


def test_single_line_terminal_has_no_fast_or_restart_button() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    single = renderer.render("```console\n$ uvx library-skills\n```\n")
    multi = renderer.render(
        "```console\n$ uv init awesome-project --bare\n"
        "$ cd awesome-project\n```\n"
    )
    assert 'class="term-fast"' not in single
    assert "restart" not in single
    assert 'class="term-fast"' in multi


def test_doc_strong_text_is_red_in_both_themes() -> None:
    from app.workbench.docs_render import _DOC_CSS

    assert "--strong:#b91c1c" in _DOC_CSS
    assert _DOC_CSS.count("--strong:#f87171") == 2
    assert "article strong{font-weight:700;color:var(--strong)}" in _DOC_CSS


def test_doc_links_are_green_with_external_icon() -> None:
    from app.workbench.docs_render import _DOC_CSS

    assert "--link:#047857" in _DOC_CSS
    assert _DOC_CSS.count("--link:#34d399") == 2
    assert "article a{color:var(--link)}" in _DOC_CSS
    assert 'article a[href^="http"]:not(.ext-link):not(:has(img))::after,' in _DOC_CSS
    assert "width:.8em;height:.8em;margin-left:2px" in _DOC_CSS
    assert "vertical-align:-.08em" in _DOC_CSS
    assert ".ext-link svg{display:block;width:.8em;height:.8em}" in _DOC_CSS
    assert "M14 4h6v6" in _DOC_CSS


def test_doc_inline_code_background_is_stronger_only_in_dark_mode() -> None:
    from app.workbench.docs_render import _DOC_CSS

    assert "--inline-code-bg:#efeadf;--inline-code-border:#ddd6c7" in _DOC_CSS
    assert _DOC_CSS.count("--inline-code-bg:#303038") == 2
    assert _DOC_CSS.count("--inline-code-border:#4b4b55") == 2
    assert "article code{background:var(--inline-code-bg);" in _DOC_CSS
    assert "border:1px solid var(--inline-code-border);" in _DOC_CSS


def test_doc_code_blocks_use_jetbrains_mono_stack() -> None:
    from app.workbench.docs_render import _DOC_CSS

    # UA stylesheet sets pre/code to generic monospace, overriding body
    # inheritance; the stack must be explicit on pre and pre code.
    assert '--font-code:"JetBrains Mono","Noto Sans SC"' in _DOC_CSS
    assert "article pre{" in _DOC_CSS
    pre_rule = _DOC_CSS.split("article pre{", 1)[1].split("}", 1)[0]
    assert "font-family:var(--font-code)" in pre_rule
    pre_code_rule = _DOC_CSS.split("article pre code{", 1)[1].split("}", 1)[0]
    assert "font-family:var(--font-code)" in pre_code_rule


def test_doc_code_blocks_syntax_highlighted() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _DOC_CSS, _DOC_JS, _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    body = renderer.render(
        "```python\n@app.get('/x')  # route\n"
        "def f(n: int = 1) -> str:\n    return f'{n}'\n```\n\n"
        "```text\nplain <x>\n```\n\n```bash\necho hi\n```\n"
    )
    # Python block: build-time token markup, decorator + keyword + string.
    assert '<pre class="hl"><code class="language-python">' in body
    assert 'class="tok-nd"' in body
    assert 'class="tok-k"' in body
    assert 'class="tok-s' in body
    assert 'class="tok-c1"' in body
    # Bash renders as interactive terminal; text stays plain/escaped.
    assert 'class="code-block term-block" data-term' in body
    assert 'class="term-tab active" data-shell="ps"' in body
    assert 'data-shell="bash"' in body
    assert "plain &lt;x&gt;" in body
    # Every block gets a language label + copy button header.
    assert body.count('class="code-block') == 3
    assert '<span class="code-lang">python</span>' in body
    assert '<span class="code-lang">text</span>' in body
    assert body.count('class="code-copy"') == 3
    # Token colors defined for light and dark themes.
    assert _DOC_CSS.count("--tok-k:") == 3  # light, dark, media-dark
    # Code/terminal surfaces follow the theme (light block in light
    # mode); plain-text blocks must not be dark-on-dark.
    assert "--cb-bg:#efeadf" in _DOC_CSS and "--cb-bg:#1e1e24" in _DOC_CSS
    assert "background:var(--cb-bg);color:var(--cb-text)" in _DOC_CSS
    assert ".term-tab.active{background:var(--cb-tab-active)" in _DOC_CSS
    assert ".annot-img-light" in _DOC_CSS and ".annot-img-dark" in _DOC_CSS
    # Annotated PNG variants carry their own card edge; no extra
    # border rectangle around the transparent dark margin.
    assert ".annot-img-light,.annot-img-dark{border:none}" in _DOC_CSS
    assert "pre .tok-k" in _DOC_CSS
    assert ".code-copy" in _DOC_CSS and "navigator.clipboard" in _DOC_JS

    # Shell family: external commands and flags are visibly colored,
    # for every common alias (bash/shell/sh/zsh/console/powershell).
    from app.workbench.docs_render import _highlight_code

    for lang in ("bash", "shell", "sh", "zsh", "terminal", "console",
                 "shell-session", "powershell", "pwsh"):
        out = _highlight_code("uvx library-skills --copy", lang) or ""
        assert '<span class="tok-nb">uvx</span>' in out, lang
        assert "tok-na" in out and "--copy" in out, lang
    assert _highlight_code("plain", "text") is None
    # Must-learn marker renders as a text badge, never the star.
    marked = renderer.render("- [ ] 00-async 异步 ⭐（12 周计划必学）\n")
    assert "⭐" not in marked
    assert '<span class="req-badge" data-i18n="required">必学</span>' in marked
    assert ".req-badge" in _DOC_CSS


def test_reading_progress_runner_and_mobile() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _DOC_CSS, _DOC_JS, _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    body = renderer.render(
        "```python\nprint(1)\n```\n\n```bash\necho hi\n```\n"
    )
    # Doc code blocks have no Run button/output (2026-12-30 user
    # decision: running lives in the code runner area); copy stays.
    assert body.count('class="code-run"') == 0
    assert body.count('class="code-output"') == 0
    assert 'class="code-copy"' in body
    # Pyodide lazy-loads on click; progress + last-read persistence.
    assert "cdn.jsdelivr.net/pyodide" in _DOC_JS
    assert "loadPyodideOnce" in _DOC_JS
    assert "micropip" in _DOC_JS and "needsLocal" in _DOC_JS
    # Snippet scaffold: undefined app/router auto-defined so the
    # snippet runs; registered routes listed afterwards.
    assert "scaffoldNames" in _DOC_JS and "scaffoldPrelude" in _DOC_JS
    assert "app = FastAPI()" in _DOC_JS
    assert "router = APIRouter()" in _DOC_JS
    assert "ROUTES_EPILOGUE" in _DOC_JS and "__WB_ROUTES__" in _DOC_JS
    assert "undefinedSnippetName" not in _DOC_JS
    # Friendly runner errors: key line only, never Pyodide frames.
    assert "friendlyRunError" in _DOC_JS and "snippetHint" in _DOC_JS
    assert "_pyodide" in _DOC_JS  # filtered out of displayed errors
    assert "slice(-8)" not in _DOC_JS
    assert "workbench-last-read" in _DOC_JS
    assert "reading-progress" in _DOC_CSS
    assert "@media (max-width:640px)" in _DOC_CSS
    root = Path(__file__).resolve().parents[1]
    app_js = (root / "docs/workbench/app.js").read_text(encoding="utf-8")
    styles = (root / "docs/workbench/styles.css").read_text(encoding="utf-8")
    mindmap = "".join(
        (root / f"docs/workbench/mindmap/{name}").read_text(
            encoding="utf-8"
        )
        for name in ("index.html", "mindmap.css", "mindmap.js")
    )
    assert "continue-card" in app_js and "resume=1" in app_js
    assert ".continue-card" in styles
    assert "@media (max-width:640px)" in styles
    assert "touch-action:none" in mindmap and "pinch" in mindmap


def test_doc_details_toggle_keeps_nav_position() -> None:
    from app.workbench.docs_render import _DOC_CSS, _DOC_JS

    assert ".side-nav,.toc,article{overflow-anchor:none}" in _DOC_CSS
    assert "article details" in _DOC_JS
    assert "nav.scrollTop=navTop" in _DOC_JS


def test_docs_nav_tree_covers_every_page_and_marks_current() -> None:
    from app.workbench.docs_render import (
        _DOC_CSS,
        _build_nav_tree,
        _nav_html,
        doc_page_relpath,
    )

    docs_root = ROOT / "docs"
    md_files = sorted(
        p
        for p in docs_root.rglob("*.md")
        if "workbench" not in p.relative_to(docs_root).parts
        and not p.name.endswith(".en.md")
    )
    titles = {path: path.stem for path in md_files}
    tree = _build_nav_tree(md_files, titles)

    def leaves(node):
        if node.page is not None:
            yield node.page
        for child in node.children:
            yield from leaves(child)

    pages = [page for node in tree for page in leaves(node)]
    # Every page appears once, except stage0/stage1 README which
    # are both the clickable stage parent title and the standalone
    # 学习计划 item at the top of their stage.
    # Minus nav-excluded docs (WORKFLOW / index / knowledge
    # quickstart / architecture standalone page). English twins
    # (*.en.md) are not in the Chinese nav tree.
    assert len(pages) == len(md_files) + 2 - 4
    assert len(set(pages)) == len(md_files) - 4
    assert pages.count(
        "docs/learning/stages/stage1/README.html") == 2
    assert pages.count(
        "docs/learning/stages/stage0/README.html") == 2

    current = doc_page_relpath(
        "docs/learning/stages/misc/02-decorators.md"
    )
    nav = _nav_html(tree, current, "../../../")
    assert 'class="active" aria-current="page"' in nav
    # Stage groups auto-expand; no version subgroups remain.
    assert nav.count("<details open>") >= 1
    assert "阶段 0 Python 学习" in nav
    assert "阶段 1 FastAPI 学习" in nav
    assert "教程-用户指南" in nav and "阶段 1 教程" not in nav
    assert "01-学习版" not in nav and "02-复习版" not in nav
    # Stage 1: one flat list under the clickable title
    # "教程-用户指南" (the title itself is the standalone
    # 00-tutorial doc); 01-50 together, no 学习计划 child inside
    # the tutorial group (it stands alone above FastAPI 特性).
    fastapi = next(n for n in tree if n.label == "阶段 1 FastAPI 学习")
    stage1 = next(n for n in fastapi.children if n.label == "教程-用户指南")
    assert stage1.page.endswith("stage1/00-tutorial.html")
    assert stage1.children[0].label == "01 first-steps"
    assert len(stage1.children) == 50
    assert all(c.label != "学习计划" for c in stage1.children)
    assert fastapi.page.endswith("stage1/README.html")
    # 学习计划 stands alone above FastAPI 特性, linking stage1/README.
    assert fastapi.children[0].label == "学习计划"
    assert fastapi.children[0].page.endswith("stage1/README.html")
    assert fastapi.children[0].title_style
    assert fastapi.children[1].label == "FastAPI 特性"
    assert fastapi.children[2].label == "Python 类型提示简介"
    assert fastapi.children[3].label == "并发 async / await"
    assert all(not c.children for c in stage1.children)
    assert stage1.children[0].page.endswith("01-first-steps.html")
    assert stage1.children[-1].page.endswith("50-debugging.html")
    # Stage 2: same shape under clickable "阶段 2 高级用户指南"
    # (title itself is the standalone 00-advanced doc);
    # 学习计划 + 01-35 together.  Docs 36-38 are pulled out as
    # their own clickable top-level titles after the group.
    stage2 = next(n for n in fastapi.children if n.label == "高级用户指南")
    assert stage2.page.endswith("stage2/00-advanced.html")
    # 高级用户指南不设学习计划，阶段 1 学习计划统一覆盖。
    assert all(c.label != "学习计划" for c in stage2.children)
    assert len(stage2.children) == 35
    assert all(not c.children for c in stage2.children)
    assert stage2.children[0].page.endswith("01-stream-data.html")
    assert stage2.children[-1].page.endswith(
        "35-request-body-limits.html"
    )
    labels = [n.label for n in fastapi.children]
    i = labels.index("高级用户指南")
    assert labels[i + 1:i + 4] == [
        "FastAPI CLI", "编辑器支持", "使用 AI 开发",
    ]
    for node, page in zip(
        fastapi.children[i + 1:i + 4],
        ["36-fastapi-cli.html", "37-editor-support.html",
         "38-ai-development.html"],
    ):
        assert node.page.endswith(page)
        assert not node.children
        # Standalone titles use the stage-title font.
        assert node.title_style
    # Stage 3 renamed to clickable "部署" (00-index doc);
    # 学习计划 + 01-08 together.
    stage3 = next(n for n in fastapi.children if n.label == "部署")
    assert stage3.page.endswith("stage3/00-index.html")
    assert stage3.children[0].label == "学习计划"
    assert len(stage3.children) == 9
    assert stage3.children[1].page.endswith("01-versions.html")
    assert stage3.children[-1].page.endswith("08-docker.html")
    # Stage 4 renamed to clickable "配套知识" (README doc);
    # 01-08 together, no duplicate 学习计划 child.
    stage4 = next(n for n in tree if n.label == "配套知识")
    assert stage4.page.endswith("stage4/README.html")
    assert len(stage4.children) == 16
    assert stage4.children[0].page.endswith("01-pytest.html")
    assert stage4.children[-1].page.endswith("misc/08-cli-git.html")
    assert "阶段 4 配套知识" not in nav
    # 阶段 2 项目实战 / 阶段 3 Agent 开发: clickable 学习计划 titles
    # + numbered docs; 附录 · 杂项 after 配套知识.  The weekly
    # notes group is gone entirely.
    app = next(n for n in tree if n.label == "阶段 2 项目实战")
    assert app.page.endswith("stages/app/README.html")
    assert len(app.children) == 12
    assert app.children[0].page.endswith("01-project-structure.html")
    assert app.children[-1].page.endswith("12-api-versioning-errors.html")
    agent = next(n for n in tree if n.label == "阶段 3 Agent 开发")
    assert agent.page.endswith("stages/agent/README.html")
    assert len(agent.children) == 14
    assert agent.children[0].page.endswith("01-model-api.html")
    assert agent.children[-1].page.endswith("14-tracing-observability.html")
    companion = next(n for n in tree if n.label == "配套知识")
    assert companion.page.endswith("stages/stage4/README.html")
    assert len(companion.children) == 16
    assert companion.children[-1].page.endswith(
        "misc/08-cli-git.html")
    assert "阶段 2 12 周项目学习" not in nav
    assert "阶段 3 杂项" not in nav
    assert all(n.label != "周记" for n in tree)
    all_pages = [page for node in tree for page in leaves(node)]
    assert not any("weekly" in p or "weeks/" in p for p in all_pages)
    assert not any(
        "reports/" in p or "roadmap/" in p for p in all_pages
    )
    # 其他文档只留 ADR / Five-Minute Demo；架构独立页不在导航。
    others = next(n for n in tree if n.label == "其他文档")
    other_pages = [page for node in others.children
                   for page in leaves(node)]
    assert sorted(other_pages) == [
        "docs/adr/0001-agent-framework.html",
        "docs/demo.html",
    ]
    assert not any("architecture" in p for p in all_pages)
    top_labels = [n.label for n in tree]
    # 杂项并入配套知识一组，不再单独成组；其他文档殿后。
    assert "附录 · 杂项" not in top_labels
    assert top_labels.index("阶段 1 FastAPI 学习") < \
        top_labels.index("阶段 2 项目实战") < \
        top_labels.index("阶段 3 Agent 开发") < \
        top_labels.index("配套知识") < \
        top_labels.index("参考资料") < \
        top_labels.index("其他文档")
    # Standalone titles turn accent-blue when selected, like stage titles.
    assert ".side-nav a.nav-title.active{color:var(--accent)" in _DOC_CSS
    # Standalone titles hover like stage titles: accent text on
    # the same surface-2 background as a hovered summary.
    assert ".side-nav summary:hover{background:var(--surface-2)}" in _DOC_CSS
    assert ".side-nav summary a:hover{color:var(--accent)" in _DOC_CSS
    assert (
        ".side-nav a.nav-title:hover{color:var(--accent);\n"
        "background:var(--surface-2);text-decoration:none}"
    ) in _DOC_CSS
    # Every left-nav title uses the exact stage-title font (family,
    # size, weight, line-height), including 部署/配套知识/参考资料/
    # 其他文档 group summaries and standalone titles.
    assert (
        ".side-nav summary,.side-nav summary a,.side-nav a.nav-title{\n"
        "font-family:var(--font-code);font-size:13px;font-weight:600;\n"
        "line-height:1.55}"
    ) in _DOC_CSS
    # Other stages are flat: 学习计划 first, then numbered docs.
    stage0 = next(n for n in tree if n.label == "阶段 0 Python 学习")
    # Title opens the 学习计划 README; 学习计划 also stands alone
    # as the first child above chapter 1 (like 阶段 1).
    assert stage0.page.endswith("stage0/README.html")
    assert stage0.children[0].label == "学习计划"
    assert stage0.children[0].page.endswith("stage0/README.html")
    assert stage0.children[0].title_style
    assert len(stage0.children) == 17
    assert all(not c.children for c in stage0.children)
    # Short table columns stay on one line; content column flexes.
    assert "td:not(:last-child){white-space:nowrap" in _DOC_CSS
    assert "td:last-child{min-width:250px" in _DOC_CSS
    # Long TOC titles: wide column, hanging indent, two-line clamp.
    assert "minmax(0,800px) 292px" in _DOC_CSS
    assert ".toc a{display:-webkit-box" in _DOC_CSS
    assert "-webkit-line-clamp:2" in _DOC_CSS
    assert "padding:5px 8px 5px 16px" in _DOC_CSS
    assert ".toc a.active{" in _DOC_CSS
    # CLS guards: stable gutters, anchor offset, no weight-change jump.
    assert "scrollbar-gutter:stable" in _DOC_CSS
    assert "scroll-margin-top:76px" in _DOC_CSS
    assert ".toc a.active{color:var(--text);border-left-color" in _DOC_CSS
    # Current doc (stage 0 doc 09) is the highlighted nav leaf.
    assert '02-decorators.html" class="active"' in nav
    # Menu labels are single-line with ellipsis + full-title tooltip.
    assert ".side-nav a{display:block" in _DOC_CSS
    assert "text-overflow:ellipsis" in _DOC_CSS
    # Fixed arrow slot: leaf links reserve the summary arrow width so
    # same-level labels align (8px padding + 12px slot + 6px gap).
    assert "width:12px" in _DOC_CSS
    assert "padding:4px 8px 4px 26px" in _DOC_CSS
    from app.workbench.docs_render import _short_nav_label

    assert _short_nav_label(
        "阶段 0 Python 学习 · 01：变量和简单的数据类型（清单 0.1）",
        "01-variables-and-types.md",
    ) == "01 变量和简单的数据类型"


def test_doc_urls_use_english_slugs_with_legacy_redirects(tmp_path) -> None:
    from pathlib import Path, PurePosixPath

    from app.workbench.docs_render import (
        build_docs_site,
        doc_page_relpath,
        legacy_doc_page_relpath,
    )

    # Stage docs are flat beside the stage README.
    assert doc_page_relpath(
        "docs/learning/stages/misc/02-decorators.md"
    ) == "docs/learning/stages/misc/02-decorators.html"
    assert doc_page_relpath(
        "docs/learning/stages/stage1/01-first-steps.md"
    ) == "docs/learning/stages/stage1/01-first-steps.html"
    assert doc_page_relpath(
        "docs/learning/reference/windows-fastapi-setup/06-Python装饰器详解.md"
    ).endswith("06-python-decorators.html")
    # Every published doc URL is ASCII and unique.
    md_files = [
        p for p in Path("docs").rglob("*.md")
        if "workbench" not in p.parts
    ]
    urls = [doc_page_relpath(p.as_posix()) for p in md_files]
    assert all(url.isascii() for url in urls)
    assert len(urls) == len(set(urls))
    # Old version-dir URLs (study + deleted review, slug + Chinese)
    # redirect to the flattened doc; anchors survive via JS.
    out = tmp_path / "site"
    build_docs_site(out_root=out)
    assert (out / "learning/stages/stage1/01-first-steps.html").is_file()
    for old_dir in ("detailed", "concise", "详细版", "提炼版"):
        legacy = out / f"learning/stages/stage1/{old_dir}/01-first-steps.html"
        assert legacy.is_file(), old_dir
        redirect = legacy.read_text(encoding="utf-8")
        assert "stage1/01-first-steps.html" in redirect
        assert "location.hash" in redirect
    for old_dir in ("01-study", "02-review", "01-学习版", "02-复习版"):
        legacy = out / f"learning/stages/stage2/{old_dir}/00-advanced.html"
        assert legacy.is_file(), old_dir
        assert "stage2/00-advanced.html" in legacy.read_text(
            encoding="utf-8"
        )
    # Legacy Chinese reference paths still redirect to English slugs.
    legacy = out / PurePosixPath(
        legacy_doc_page_relpath(
            "docs/learning/reference/windows-fastapi-setup/"
            "06-Python装饰器详解.md"
        )[len("docs/"):]
    )
    assert legacy.is_file()
    assert "06-python-decorators.html" in legacy.read_text(
        encoding="utf-8"
    )


def test_pyodide_fastapi_stub_and_collapsible_sidebars() -> None:
    import sys

    from app.workbench.docs_render import (
        _DOC_CSS,
        _DOC_JS,
        _FASTAPI_STUB,
        _PYDANTIC_STUB,
    )

    # fastapi/starlette must not go through micropip (no wasm wheels);
    # the stub is injected into sys.modules instead.
    pkgs = _DOC_JS.split("BROWSER_PKGS")[1].split("};")[0]
    assert "fastapi" not in pkgs and "starlette" not in pkgs
    assert "FASTAPI_STUB" in _DOC_JS and "needsStub" in _DOC_JS
    assert "pydanticStub" in _DOC_JS  # micropip first, stub fallback

    saved = {
        name: sys.modules.pop(name)
        for name in list(sys.modules)
        if name.split(".")[0] in ("fastapi", "starlette", "pydantic")
    }
    try:
        exec(compile(_FASTAPI_STUB, "stub", "exec"), {})
        snippet = (
            "from enum import Enum\n"
            "class ToolName(str, Enum):\n"
            "    calc = 'calc'\n"
            "from fastapi import FastAPI, APIRouter, Depends, Query\n"
            "app = FastAPI()\n"
            "@app.get('/sessions/{session_id}')\n"
            "def get_session(session_id: int):\n"
            "    return {'session_id': session_id}\n"
            "@app.get('/tools/{tool}')\n"
            "def get_tool(tool: ToolName):\n"
            "    return {'tool': tool.value}\n"
            "router = APIRouter(prefix='/items')\n"
            "@router.post('/')\n"
            "def create(q: str = Query(default='x')):\n"
            "    return {}\n"
            "app.include_router(router, prefix='/api')\n"
        )
        scope: dict = {}
        exec(compile(snippet, "snippet", "exec"), scope)
        routes = [
            (sorted(r.methods), r.path) for r in scope["app"].routes
        ]
        assert routes == [
            (["GET"], "/sessions/{session_id}"),
            (["GET"], "/tools/{tool}"),
            (["POST"], "/api/items/"),
        ]
        exec(compile(_PYDANTIC_STUB, "pstub", "exec"), {})
        scope2: dict = {}
        exec(
            compile(
                "from pydantic import BaseModel, Field\n"
                "class Item(BaseModel):\n"
                "    name: str\n"
                "    price: float = Field(default=0.0)\n"
                "item = Item(name='a', price='2.5')\n",
                "psnippet",
                "exec",
            ),
            scope2,
        )
        assert scope2["item"].model_dump() == {
            "name": "a",
            "price": 2.5,
        }
    finally:
        for name in list(sys.modules):
            if name.split(".")[0] in ("fastapi", "starlette", "pydantic"):
                del sys.modules[name]
        sys.modules.update(saved)

    # Collapsible sidebars: whole-column state + group/level folding,
    # persisted, body widens when collapsed.
    assert "nav-collapse" in _DOC_JS and "toc-collapse" in _DOC_JS
    assert "workbench-nav-collapsed" in _DOC_JS
    assert "workbench-toc-collapsed" in _DOC_JS
    assert "workbench-nav-groups" in _DOC_JS
    assert "workbench-toc-folds" in _DOC_JS
    # Multi-level TOC folding: every parent folds its subtree,
    # default expanded down to the current reading position.
    assert "__workbenchTocExpand" in _DOC_JS
    assert "ancestorsOf" in _DOC_JS and "hasKids" in _DOC_JS
    assert ".toc .lvl4>.toc-fold" in _DOC_CSS
    assert 'data-nav-collapsed="1"' in _DOC_CSS
    assert 'data-toc-collapsed="1"' in _DOC_CSS
    assert "1080px" in _DOC_CSS  # body widens with both collapsed


def test_mobile_tablet_breakpoints() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _DOC_CSS, _DOC_JS

    root = Path(__file__).resolve().parents[1]
    styles = (root / "docs/workbench/styles.css").read_text(
        encoding="utf-8"
    )
    app_js = (root / "docs/workbench/app.js").read_text(encoding="utf-8")
    mindmap = "".join(
        (root / f"docs/workbench/mindmap/{name}").read_text(
            encoding="utf-8"
        )
        for name in ("index.html", "mindmap.css", "mindmap.js")
    )
    # Phone: hamburger panel, single column, touch targets.
    for css in (styles, _DOC_CSS, mindmap):
        assert "nav-burger" in css and "menu-open" in css
        assert "max-width:640px" in css.replace(" ", "")
        assert "min-height:44px" in css.replace(" ", "")
    assert "overflow-x:clip" in styles.replace(" ", "")
    assert "overflow-x:clip" in _DOC_CSS.replace(" ", "")
    # Tablet: two columns, cards two-across, TOC collapsed away.
    assert "min-width:641px" in styles.replace(" ", "")
    assert "max-width:1024px" in styles.replace(" ", "")
    assert "240px minmax(0,1fr)" in _DOC_CSS  # nav + body
    assert "min-width:641px" in mindmap.replace(" ", "")
    # Drawer swipe gestures + burger wiring.
    assert "touchstart" in _DOC_JS and "nav-open" in _DOC_JS
    assert "nav-burger" in app_js
    # Mindmap pinch stays smooth via rAF-throttled apply.
    assert "scheduleApply" in mindmap and "requestAnimationFrame" in mindmap


def test_phone_width_fixes() -> None:
    """375-430px audit: no clipped tabs, links, tables or actions."""
    from pathlib import Path

    from app.workbench.docs_render import _DOC_CSS

    root = Path(__file__).resolve().parents[1]
    read = lambda rel: (root / rel).read_text(encoding="utf-8")  # noqa: E731
    header = read("docs/workbench/header.css")
    styles = read("docs/workbench/styles.css")
    search_css = read("docs/workbench/search/search.css")
    mindmap_css = read("docs/workbench/mindmap/mindmap.css")
    mindmap_js = read("docs/workbench/mindmap/mindmap.js")
    # 16px form text stops iOS Safari focus auto-zoom, site-wide.
    assert ".site-header .header-search input{height:44px" in header
    assert "font-size:16px" in header
    assert "input,select,textarea{font-size:16px}" in styles
    assert ".search-box input{height:48px;font-size:16px}" in search_css
    # Homepage hero actions become a 2-col grid, primary full row;
    # the progress strip wraps its track onto its own line.
    assert ".hero-actions{display:grid" in styles
    assert ".hero-actions .btn--primary{grid-column:1/-1}" in styles
    assert ".learn-strip .progress-track{flex:1 1 100%" in styles
    # Index table stacks into rows instead of a 680px scroll box.
    assert ".result-table{display:block;min-width:0}" in search_css
    assert ".result-table .col-type{order:4" in search_css
    # Mindmap: tab bar/canvas sit below the two-row phone header
    # and the tab bar scrolls instead of clipping its buttons.
    assert "--mm-header-h" in mindmap_css
    assert "#tabs{top:var(--mm-header-h)}" in mindmap_css
    assert "body .site-header{position:fixed" in mindmap_css
    phone_tabs = mindmap_css.rsplit("@media(max-width:640px)", 1)[1]
    assert "#tabs{overflow-x:auto" in phone_tabs
    assert "syncChrome" in mindmap_js
    assert "getBoundingClientRect" in mindmap_js  # pinch origin
    assert "pendingNode" in mindmap_js  # drag/pinch from a node
    # Docs/code: long links wrap, hover-only copy stays visible,
    # terminal tabs are tappable, tables scroll only as needed.
    assert "article a{overflow-wrap:anywhere}" in _DOC_CSS
    assert ".nb-copy{opacity:1" in _DOC_CSS
    assert ".term-tab{min-height:36px" in _DOC_CSS
    assert "article table{min-width:100%}" in _DOC_CSS
    # Clickable group titles: the 40px touch height belongs to the
    # summary row, not the link inside it, else the link stretches
    # and its text sits above the centered arrow on phones.
    assert ".side-nav summary a{min-height:0" in _DOC_CSS
    assert ".side-nav a,.side-nav summary{min-height:40px" not in _DOC_CSS


def test_search_keys_reading_time_and_checklist_sync() -> None:
    from pathlib import Path

    from app.workbench.build import _checklist_items
    from app.workbench.docs_render import (
        _CHROME_STRINGS,
        _DOC_CSS,
        _DOC_JS,
        _Renderer,
        _created_dates,
        _reading_stats,
    )

    root = Path(__file__).resolve().parents[1]
    app_js = (root / "docs/workbench/app.js").read_text(encoding="utf-8")
    styles = (root / "docs/workbench/styles.css").read_text(
        encoding="utf-8"
    )
    mindmap = "".join(
        (root / f"docs/workbench/mindmap/{name}").read_text(
            encoding="utf-8"
        )
        for name in ("index.html", "mindmap.css", "mindmap.js")
    )
    # Search keyboard navigation lives in shared search.js now.
    search_js = (root / "docs/workbench/search.js").read_text(
        encoding="utf-8"
    )
    assert "ArrowDown" in search_js and "ArrowUp" in search_js
    assert "setActiveHit" in search_js and "mouseenter" in search_js
    assert ".search-hit.is-active" in styles
    assert "search-results" in _DOC_CSS
    # Reading time: Chinese chars at ~400/min, code blocks excluded.
    assert _reading_stats("你" * 800) == (800, 2)
    assert _reading_stats("```python\n" + "x " * 500 + "\n```") == (0, 1)
    assert "readingMeta" in _CHROME_STRINGS["zh"]
    assert "{c}" in _CHROME_STRINGS["zh"]["readingMeta"]
    # Created date = first commit (renames carry it); tools doc is new.
    dates = _created_dates()
    if dates:  # git history present (CI build uses fetch-depth: 0)
        assert dates["docs/learning/tools/01-uv-install.md"] == "2026-12-25"
        assert all(len(v) == 10 for v in dates.values())
    assert "data-i18n-tpl" in _DOC_JS
    # Checklist sync: 174 stable unique keys, localStorage only.
    items = _checklist_items()
    assert len(items) == 174
    assert len({item["key"] for item in items}) == 174
    assert items[3]["key"] == "0:04-controlflow"
    keys = {item["key"] for item in items}
    assert "app:01-project-structure" in keys
    assert "app:06-logging-deploy" in keys
    assert "agent:01-model-api" in keys
    assert "agent:07-reliability-eval" in keys
    # 附录 keeps the historical misc key; weekly keys are gone.
    assert "misc:02-decorators" in keys
    assert not any(key.startswith("weekly:") for key in keys)
    assert [
        sum(1 for i in items if i["stage"] == stage)
        for stage in ("app", "agent", 4, "misc")
    ] == [12, 14, 8, 8]
    assert "workbench-checklist" in app_js
    assert "workbench-checklist" in mindmap
    assert "checklist-data" in (
        root / "app/workbench/build.py"
    ).read_text(encoding="utf-8")
    # 学习索引 page: expandable panels with summary + 正文入口;
    # architecture standalone page has no side nav, TOC clickable.
    index_page = (root / "docs/workbench/docs/learning/README.html").read_text(
        encoding="utf-8")
    assert 'class="fold-list index-panel"' in index_page
    assert "打开正文" in index_page and "学习索引" in index_page
    assert 'data-i18n="notes">学习笔记</span>' in index_page
    side = index_page[index_page.index('class="side-nav"'):]
    side = side[:side.index("</aside>")]
    assert side.count(">学习索引</a>") == 1
    assert "<summary>学习索引</summary>" not in side
    arch_page = (root / "docs/workbench/docs/architecture.html").read_text(
        encoding="utf-8")
    assert 'class="arch-page"' in arch_page
    assert 'class="side-nav"' not in arch_page.split("<body", 1)[1]
    assert 'href="#刻意的边界"' in arch_page
    assert "tocLockUntil" in arch_page and "tocScrollspy" in arch_page


def test_code_playground_and_unified_search(tmp_path) -> None:
    from pathlib import Path

    from app.workbench.build import _search_index, load_workbench_data
    from app.workbench.code_render import (
        build_code_site,
        code_files,
        example_files,
    )
    from app.workbench.docs_render import _CHROME_STRINGS, _DOC_CSS

    root = Path(__file__).resolve().parents[1]
    files = example_files()
    assert len(files) == 168
    assert [
        sum(1 for s, _ in files if s == stage)
        for stage in (0, 1, 2, 3, "howto", "app", "agent", 4, "misc")
    ] == [16, 54, 39, 9, 8, 12, 14, 8, 8]
    # Each group reads its own lab; slugs keep the historical
    # page URLs (code/stage1/01_first_steps.html).
    lab_of = {
        0: "python-lab/", 1: "ai-lab/tutorial/", 2: "ai-lab/advanced/",
        3: "ai-lab/deploy/", "howto": "ai-lab/howto/",
        "app": "app-lab/", "agent": "agent-lab/",
        4: "companion-lab/", "misc": "misc-lab/",
    }
    labelled = code_files()
    for code_file in labelled:
        assert code_file.source_label.startswith(
            lab_of[code_file.stage]
        ), code_file
        assert code_file.source_label.endswith("/main.py")
        assert code_file.path.name == "main.py"
    stage1_first = next(
        f for f in labelled if f.slug == "01_first_steps"
    )
    assert stage1_first.source_label == (
        "ai-lab/tutorial/01-first-steps/main.py"
    )
    assert stage1_first.doc_slug == "01-first-steps"
    out = tmp_path / "code"
    assert build_code_site(out_root=out) == 168
    pages = sorted(out.rglob("*.html"))
    assert len(pages) == 169  # index + one page per file
    index_page = (out / "index.html").read_text(encoding="utf-8")
    # Single-page layout: stage-grouped file list + highlighted panes,
    # no card grid.
    assert 'class="code-card"' not in index_page
    assert index_page.count('class="code-file"') == 168
    assert index_page.count('class="code-pane-file"') == 168
    # Six groups in order; app/agent replace weekly, misc last.
    group_labels = [
        "阶段 0 Python 学习", "阶段 1 FastAPI 学习", "阶段 2 项目实战",
        "阶段 3 Agent 开发", "配套知识",
    ]
    positions = [index_page.index(">" + label + "</span>")
                 for label in group_labels]
    assert positions == sorted(positions)
    assert "阶段 2 12 周项目学习" not in index_page
    assert "阶段 3 杂项" not in index_page
    # Code pages link to the companion learning doc by section slug.
    assert "docs/learning/stages/app/01-project-structure.html" in \
        index_page
    assert "docs/learning/stages/agent/07-reliability-eval.html" in \
        index_page
    # Notebook cells: every file split into In[n] code cells with a
    # separate Out[n] output cell; run buttons = code cells.
    from app.workbench.code_render import split_cells

    code_cells = md_cells = 0
    for _, path in files:
        cells = split_cells(path.read_text(encoding="utf-8"))
        code_cells += sum(c.kind == "code" for c in cells)
        md_cells += sum(c.kind == "markdown" for c in cells)
        for cell in cells:
            if cell.kind == "code":
                compile(cell.source, str(path), "exec")
    assert code_cells > 168 and md_cells > 0
    assert index_page.count('class="code-run"') == code_cells
    assert index_page.count('class="nb-row nb-out"') == code_cells
    assert index_page.count('class="nb-in-label"') == code_cells
    assert index_page.count('class="nb-out-label"') == code_cells
    assert index_page.count('class="nb-run-all"') == 168
    assert index_page.count('class="nb-cell nb-md"') == md_cells
    assert "tok-" in index_page  # highlighted in the pane
    assert ".nb-out .code-output" in _DOC_CSS  # distinct output cell
    # Run button must stay clearly green: the gutter rule outranks
    # the pale base rule that made the white glyph invisible.
    assert ".nb-gutter .code-run,.code-actions .code-run" in _DOC_CSS
    assert "background:#16a34a" in _DOC_CSS
    # Output is smaller, dark-grey terminal text, unlike code.
    assert ".code-block .code-output,.nb-out .code-output" in _DOC_CSS
    assert "font-size:12.5px" in _DOC_CSS and "color:#3f3f46" in _DOC_CSS
    assert ".nb-in-label,.nb-out-label{font-size:11.5px" in _DOC_CSS
    assert "nbNamespaceKey" in index_page  # shared per-file namespace
    assert 'id="code-list-btn"' in index_page  # mobile drawer
    assert "pre .tok-k" in _DOC_CSS  # highlight not scoped to article
    sample = (out / "misc/02_decorators.html").read_text(encoding="utf-8")
    assert 'class="language-python"' in sample
    sample_cells = [
        c for c in split_cells(
            (root / "misc-lab/02-decorators/main.py").read_text(
                encoding="utf-8"
            )
        ) if c.kind == "code"
    ]
    assert sample.count('class="code-run"') == len(sample_cells) > 1
    assert sample.count('class="code-copy nb-copy"') == len(sample_cells)
    assert "In&nbsp;[" in sample and "Out[" in sample
    assert "tok-" in sample  # highlighted
    assert 'src="../../search.js" data-root="../../"' in sample
    assert "code" in _CHROME_STRINGS["zh"]
    assert ".code-layout" in _DOC_CSS and ".search-results" in _DOC_CSS

    # Unified search: shared script + index on every page type, fuzzy
    # dropdown in place instead of submitting to the homepage.
    search_js = (root / "docs/workbench/search.js").read_text(
        encoding="utf-8"
    )
    for token in ("ArrowDown", "ArrowUp", "setActiveHit", "mouseenter",
                  "subsequence", "search-index.json", "data-root",
                  "workbench-lang"):
        assert token in search_js, token
    app_js = (root / "docs/workbench/app.js").read_text(encoding="utf-8")
    assert "navCode" in app_js and "ArrowDown" not in app_js
    mindmap = "".join(
        (root / f"docs/workbench/mindmap/{name}").read_text(
            encoding="utf-8"
        )
        for name in ("index.html", "mindmap.css", "mindmap.js")
    )
    assert 'id="search-results"' in mindmap
    assert 'src="../search.js" data-root="../"' in mindmap
    assert 'action="../index.html"' not in mindmap
    assert 'href="../code/"' in mindmap
    from app.workbench.docs_render import _page_html, _build_nav_tree

    doc_page = _page_html(
        title="T", body="<h1>T</h1>", toc=[],
        source_rel="docs/learning/README.md",
        prev_page=None, next_page=None, nav_tree=[],
    )
    assert 'id="search-results"' in doc_page
    assert 'search.js" data-root="../../"' in doc_page
    assert 'href="../../code/"' in doc_page
    assert 'action="../index.html"' not in doc_page

    # Search index: mindmap nodes + docs + code files, all in-site.
    data = load_workbench_data(root / "docs/workbench/progress.json")
    entries = _search_index(data)
    kinds = {}
    for entry in entries:
        kinds[entry["k"]] = kinds.get(entry["k"], 0) + 1
    assert kinds["代码"] == 168
    code_entries = [e for e in entries if e["k"] == "代码"]
    ai_lab_entries = [
        e for e in code_entries if e["p"].startswith("ai-lab/")
    ]
    assert len(ai_lab_entries) == 54 + 39 + 9 + 8
    assert any(
        e["p"] == "ai-lab/tutorial/01-first-steps/main.py"
        and e["u"].endswith("code/stage1/01_first_steps.html")
        for e in ai_lab_entries
    )
    assert kinds["清单项"] == 174
    assert kinds["子知识点"] >= 686
    assert all("github.com" not in entry["u"] for entry in entries)
    assert all(entry["u"].startswith("./") for entry in entries)


def test_mindmap_split_assets_and_expand_collapse() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    mindmap_dir = root / "docs/workbench/mindmap"
    index = (mindmap_dir / "index.html").read_text(encoding="utf-8")
    # Split assets, URL unchanged, no data/CSS/JS piled into the HTML.
    assert len(index) < 6000
    # Assets carry content-hash versions (no stale JS/CSS pairing).
    import hashlib

    for name in ("mindmap.css", "data.js", "mindmap.js"):
        digest = hashlib.sha256(
            (mindmap_dir / name).read_bytes()
        ).hexdigest()[:10]
        assert f"./{name}?v={digest}" in index, name
    assert "const DATA=" not in index
    data = (mindmap_dir / "data.js").read_text(encoding="utf-8")
    assert data.startswith("const DATA=")
    assert "const WEEK=" not in data
    css = (mindmap_dir / "mindmap.css").read_text(encoding="utf-8")
    assert ".node" in css and ".search-results" in css
    js = (mindmap_dir / "mindmap.js").read_text(encoding="utf-8")
    # Node clicks must not be swallowed by canvas pointer capture:
    # the node guard runs before setPointerCapture.
    guard = js.index("closest('.node')")
    capture = js.index("setPointerCapture")
    assert guard < capture
    # Expand-all fits the view; collapse resets via switchView.
    assert "render();fit()}" in js
    assert "switchView(mode,stageIdx)" in js
    assert "if(toggled)n.open=!n.open;select(n)" in js
    assert "fitIfOverflow" in js
    # First load must render the big map: no reference to the removed
    # #nav-repo element (that TypeError aborted the script before the
    # initial switchView), and the initial render runs before i18n.
    assert "nav-repo" not in js and "nav-repo" not in index
    assert js.index("switchView('big');") < js.rindex("applyMlang();")
    # No by-week view: only the full map and the by-stage map.
    assert 'data-view="week"' not in index
    assert 'id="week-select"' not in index and 'id="week-sep"' not in index
    assert "WEEK" not in js and "按周" not in index + js
    assert "#week-select" not in css
    assert "overflow-x:auto" not in css.split("#tabs{")[1].split("}")[0]
    for label in ("展开全部", "收起", "适应屏幕"):
        assert label in index


def test_shared_header_and_friendly_mindmap() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    header = (root / "docs/workbench/header.css").read_text(
        encoding="utf-8"
    )
    # One canonical top-bar geometry for every page type.
    for token in ("height:57px", "padding:0 20px", "gap:16px",
                  "font-size:14.5px", "font-size:13.5px",
                  "height:36px", "height:32px", "width:28px;height:28px",
                  "scrollbar-gutter:stable"):
        assert token in header, token
    # Search dropdown: compact, capped height, own scroll, top layer.
    assert ".site-header .search-results" in header
    assert "max-height:min(46vh,360px)" in header
    assert "width:min(560px,calc(100vw - 24px))" in header
    assert "white-space:normal;overflow-wrap:anywhere" in header
    assert "z-index:80" in header
    search_js = (root / "docs/workbench/search.js").read_text(
        encoding="utf-8"
    )
    assert "matched.slice(0, 50)" in search_js
    assert "matched.length" in search_js
    assert "shortPath" in search_js
    # Every page type loads header.css after its own stylesheet.
    build_py = (root / "app/workbench/build.py").read_text(
        encoding="utf-8"
    )
    assert build_py.count("header.css?v=") == 2  # home + board
    docs_py = (root / "app/workbench/docs_render.py").read_text(
        encoding="utf-8"
    )
    assert 'href="{up}header.css"' in docs_py
    code_py = (root / "app/workbench/code_render.py").read_text(
        encoding="utf-8"
    )
    assert 'href="{up}header.css"' in code_py
    mindmap_html = (
        root / "docs/workbench/mindmap/index.html"
    ).read_text(encoding="utf-8")
    assert mindmap_html.index("mindmap.css") < mindmap_html.index(
        "header.css"
    )
    # Friendly big map: stage level only by default (6 visible
    # nodes, not 163), click toggles, larger fonts, node search
    # locate + minimap; stage views retained.
    mindmap_js = (
        root / "docs/workbench/mindmap/mindmap.js"
    ).read_text(encoding="utf-8")
    assert "setOpen(ROOT,1)" in mindmap_js
    assert "if(toggled)n.open=!n.open" in mindmap_js
    assert "drawMinimap" in mindmap_js
    assert "node-search" in mindmap_js
    assert "located" in mindmap_js
    assert "switchView('stage'" in mindmap_js
    mindmap_css = (
        root / "docs/workbench/mindmap/mindmap.css"
    ).read_text(encoding="utf-8")
    assert ".node{font-size:15px" in mindmap_css
    assert "#minimap" in mindmap_css
    assert 'id="minimap"' in mindmap_html
    assert 'id="node-search"' in mindmap_html


def test_architecture_out_of_top_bar_homepage_entry() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    # No top-bar architecture item anywhere.
    for rel in ("app/workbench/build.py", "app/workbench/code_render.py",
                "app/workbench/docs_render.py",
                "docs/workbench/mindmap/index.html"):
        text = (root / rel).read_text(encoding="utf-8")
        assert 'data-i18n="arch"' not in text, rel
        assert 'id="nav-arch"' not in text, rel
    build_py = (root / "app/workbench/build.py").read_text(
        encoding="utf-8"
    )
    # Architecture links left: homepage hero button + search entry.
    assert build_py.count("architecture.html") == 2
    assert 'class="btn" href="./docs/architecture.html"' in build_py
    assert build_py.count('class="btn-icon"') == 4
    # Architecture page content stays and remains searchable.
    assert (root / "docs/architecture.md").is_file()
    # Standalone architecture page: Chinese default + English twin,
    # language select jumps between them.
    arch_zh = (root / "docs/architecture.md").read_text(encoding="utf-8")
    assert arch_zh.startswith("# 架构")
    assert (root / "docs/architecture.en.md").is_file()
    docs_render = (root / "app/workbench/docs_render.py").read_text(
        encoding="utf-8")
    assert "data-twin" in docs_render  # zh/en twin redirect
    # Top nav: language dropdown + icon on every item.
    for rel in ("app/workbench/build.py", "app/workbench/code_render.py",
                "app/workbench/docs_render.py",
                "docs/workbench/mindmap/index.html"):
        text = (root / rel).read_text(encoding="utf-8")
        assert 'id="lang-select"' in text, rel
        assert 'value="zh">中文' in text, rel
        assert 'value="en">English' in text, rel
        assert text.count('class="nav-icon"') >= 6, rel
    # Mindmap canvas svg rule must stay scoped to #edges: a global
    # svg{position:absolute} pulled every header icon out of flow
    # (icons vanished, language globe overlapped its label).
    mindmap_css = (root / "docs/workbench/mindmap/mindmap.css").read_text(
        encoding="utf-8")
    assert "#edges{position:absolute" in mindmap_css
    assert "\nsvg{position:absolute" not in mindmap_css
    header_css = (root / "docs/workbench/header.css").read_text(
        encoding="utf-8")
    assert ".site-header svg{position:static" in header_css
    from app.workbench.build import _search_index, load_workbench_data

    entries = _search_index(
        load_workbench_data(root / "docs/workbench/progress.json")
    )
    assert any("architecture" in e["u"] for e in entries)


def test_homepage_learning_workbench_hierarchy() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    home = (root / "docs/workbench/index.html").read_text(
        encoding="utf-8"
    )
    assert "学习工作台" in home
    assert "FastAPI 学习入口" not in home
    app_js = (root / "docs/workbench/app.js").read_text(encoding="utf-8")
    assert 'title:"学习工作台"' in app_js
    assert 'title:"Learning Workbench"' in app_js
    # Continue-learning is the primary CTA; architecture button kept.
    assert "data-next-card" in home and "继续学习" in home
    assert 'href="./docs/architecture.html"' in home
    # Redundant stat/entry card grids removed; progress strip stays.
    assert "summary-grid" not in home
    assert "entry-grid" not in home
    assert "learn-strip" in home and "data-learn-value" in home
    # Today + stages remain; only the DIY list, no detail cards.
    assert "今日任务" in home and "学习阶段" in home
    assert 'data-prereq="misc:02-decorators"' not in home
    assert 'id="today-list"' in home and "data-prereq-count" in home
    # Six stage cards in order (in-memory render; the shipped page
    # is regenerated at integration time).
    from app.workbench.build import load_workbench_data

    rendered = build_workbench_html(
        load_workbench_data(root / "docs/workbench/progress.json")
    )
    assert rendered.count('class="stage-card"') == 6
    card_labels = [
        "阶段 0 Python 学习", "阶段 1 FastAPI 学习", "阶段 2 项目实战",
        "阶段 3 Agent 开发", "阶段 4 前端开发", "配套知识",
    ]
    positions = [rendered.index(label) for label in card_labels]
    assert positions == sorted(positions)
    for key in ("app", "agent", "companion"):
        assert f'data-stage-count="{key}"' in rendered
    # (The embedded search index may still carry old group names
    # from the mindmap / doc titles until integration regenerates;
    # the cards themselves must not.)
    cards = rendered.split('class="stage-grid"', 1)[1].split(
        "</section>", 1)[0]
    assert "阶段 2 12 周项目学习" not in cards
    assert "阶段 3 杂项" not in cards
    # app.js i18n + stage list follow the same six groups.
    for token in ('stageApp:"阶段 2 项目实战"',
                  'stageAgent:"阶段 3 Agent 开发"',
                  'stageMisc:"配套知识"',
                  '"app", "agent", "frontend", 4, "misc"'):
        assert token in app_js, token
    assert "stageWeekly" not in app_js


def test_search_page_filters_board_tab_and_nav() -> None:
    from pathlib import Path

    from app.workbench.build import build_board_redirect_html

    root = Path(__file__).resolve().parents[1]
    search = (root / "docs/workbench/search/index.html").read_text(
        encoding="utf-8"
    )
    # Filters: type, stage 0-4, required-only; pagination hooks.
    for token in ('data-type="清单项"', 'data-type="子知识点"',
                  'data-type="文档"', 'data-type="代码"',
                  'data-stage="0"', 'data-stage="4"', 'id="must"',
                  'id="pager"', 'data-tab="board"', 'id="tab-board"',
                  "第 12 周", "search-page.js"):
        assert token in search, token
    # Six stage filter chips in order (in-memory render; the
    # shipped page is regenerated at integration time).
    from app.workbench.build import build_search_html, load_workbench_data

    rendered = build_search_html(
        load_workbench_data(root / "docs/workbench/progress.json")
    )
    chip_labels = [
        'data-stage="0">阶段 0 Python 学习',
        'data-stage="fastapi">阶段 1 FastAPI 学习',
        'data-stage="app">阶段 2 项目实战',
        'data-stage="agent">阶段 3 Agent 开发',
        'data-stage="4">配套知识',
    ]
    positions = [rendered.index(label) for label in chip_labels]
    assert positions == sorted(positions)
    assert 'data-stage="weekly"' not in rendered
    page_js = (
        root / "docs/workbench/search/search-page.js"
    ).read_text(encoding="utf-8")
    assert "PER_PAGE = 20" in page_js
    # stageOf maps the new groups.
    for token in ('return "app"', 'return "agent"',
                  "阶段 2 项目实战", "阶段 3 Agent 开发", "配套知识"):
        assert token in page_js, token
    assert 'return "weekly"' not in page_js
    assert "阶段 3 杂项" not in page_js
    # Expanded detail: summary + path only, no repeated type/stage.
    assert "fields.push([t().summary, desc])" in page_js
    assert '["类型", entry.k]' not in page_js
    assert '["阶段", `阶段 ${stage}`]' not in page_js
    assert "e.s" in page_js  # required-only filter on star flag
    # Admin-style table: separate 标题/类型/阶段/必学/操作 columns,
    # multi-colour type tags, 打开 action, standard pager.
    for token in ('cols:["","标题","类型","阶段","必学","操作"]',
                  'cols:["","Title","Type","Stage","Required","Action"]',
                  "result-table", "type-tag", "type-checklist",
                  "type-point", "type-doc", "type-code", "type-topic",
                  'open.textContent = t().open', "pager-size",
                  "PAGE_SIZES = [10, 20, 50]"):
        assert token in page_js, token
    search_css = (
        root / "docs/workbench/search/search.css"
    ).read_text(encoding="utf-8")
    for token in (".result-table th", ".result-table tbody tr.result-row:hover",
                  ".type-checklist", ".type-point", ".type-doc",
                  ".type-code", ".type-topic", ".pager-controls"):
        assert token in search_css, token
    # Star flags land in the index (26 required items).
    import json

    from app.workbench.build import _search_index, load_workbench_data

    index = _search_index(
        load_workbench_data(root / "docs/workbench/progress.json")
    )
    assert sum(1 for e in index if e.get("s")) == 37
    # Dropdown footer jumps to the search page with the keyword.
    search_js = (root / "docs/workbench/search.js").read_text(
        encoding="utf-8"
    )
    assert "search/?q=" in search_js and "search-all" in search_js
    # Old /board/ redirects to the merged board tab.
    redirect = build_board_redirect_html()
    assert "../search/#board" in redirect
    board_stub = (root / "docs/workbench/board/index.html").read_text(
        encoding="utf-8"
    )
    assert "../search/#board" in board_stub
    # Final top nav everywhere: mindmap/notes/code/search,
    # no board, no architecture.
    for rel in ("docs/workbench/index.html",
                "docs/workbench/search/index.html",
                "docs/workbench/mindmap/index.html"):
        page = (root / rel).read_text(encoding="utf-8")
        nav = page[page.index('class="top-nav"'):]
        nav = nav[:nav.index("</nav>")]
        for label in ("思维导图", "学习笔记", "代码运行区", "索引"):
            assert label in nav, (rel, label)
        assert "架构" not in nav, rel
        assert "仓库" not in nav, rel


def test_official_link_bare_url_is_clickable_and_tool_titles_spaced() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer, _short_nav_label

    renderer = _Renderer(Path("docs/learning/tools/01-uv-install.md"))
    body = renderer.inline(
        "官方链接：https://docs.astral.sh/uv/getting-started/installation/"
    )
    assert (
        '<a href="https://docs.astral.sh/uv/getting-started/installation/" '
        'target="_blank" rel="noreferrer">'
        "https://docs.astral.sh/uv/getting-started/installation/</a>"
    ) in body
    # Trailing Chinese parenthetical stays outside the link.
    body = renderer.inline(
        "官方链接：https://fastapi.tiangolo.com/zh/tutorial/（MIT 许可）"
    )
    assert 'href="https://fastapi.tiangolo.com/zh/tutorial/"' in body
    assert "（MIT 许可）" in body
    # Tool titles: number + space + title, in H1 and nav label alike.
    for rel, title in (
        ("docs/learning/tools/01-uv-install.md", "01 uv 安装"),
        ("docs/learning/tools/02-ai-agent-skills.md", "02 安装 AI Agent 技能"),
    ):
        first = Path(rel).read_text(encoding="utf-8").splitlines()[0]
        assert first == f"# {title}"
    assert _short_nav_label("01-uv 安装", "01-uv-install.md") == "01 uv 安装"
    # Official-tutorial chapter titles keep only the chapter number.
    assert _short_nav_label(
        "阶段 0 Python 学习 · 01：1. 课前甜点", "01-appetizer.md"
    ) == "1. 课前甜点"
    assert _short_nav_label(
        "阶段 0 Python 学习 · 10：10. 标准库概览", "10-stdlib.md"
    ) == "10. 标准库概览"
    # Empty alt renders the image alone: no caption line under it.
    body = renderer.inline("![](assets/02-skills-1-select.png)")
    assert "fig-caption" not in body
    # Annotated images in the skills tool doc carry a caption title
    # (alt text), and the numbered step explanations are gone: the
    # annotations plus titles say it all.
    skills = Path("docs/learning/tools/02-ai-agent-skills.md").read_text(
        encoding="utf-8"
    )
    assert "图：" not in skills
    assert "![](" not in skills
    for title in (
        "独立项目安装流程",
        "选择技能：空格选中 fastapi，回车确认",
        "选择安装目标：Agents (.agents/skills)",
        "复制 Library Skills 工具技能",
        "安装完成：Copied: fastapi",
        "--copy 避免符号链接权限错误",
        "验证装好：Test-Path 返回 True",
    ):
        assert f"![{title}](" in skills
        assert title in renderer.inline(f"![{title}](assets/x.png)")
    for gone in ("1. 空格选中", "2. 安装目标选", "3. 询问是否复制", "4. 完成"):
        assert gone not in skills
    # Tables render without a caption/title line above them.
    table_html, _ = renderer._render_table(
        ["| 终端信息 | 含义 |", "| --- | --- |", "| `new` | 待安装 |"], 0
    )
    assert "table-caption" not in table_html
    assert table_html.startswith('<div class="table-wrap"><table>')


def test_dfn_renders_as_tooltip_term() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _DOC_CSS, _Renderer

    renderer = _Renderer(
        Path("docs/learning/stages/stage1/02-path-params.md")
    )
    body = renderer.inline(
        '数据<dfn title="也称为：序列化、解析、编组">转换</dfn>'
    )
    assert (
        '<dfn class="dfn-tip" tabindex="0" '
        'data-tip="也称为：序列化、解析、编组">转换</dfn>'
    ) in body
    assert "&lt;dfn" not in body
    # Inner emphasis / bold / <code> keep rendering inside the term.
    assert "<em>路径操作</em>" in renderer.inline(
        '<dfn title="路由，端点">*路径操作*</dfn>'
    )
    assert "<code>get</code>" in renderer.inline(
        '<dfn title="一种 HTTP GET 方法"><code>get</code> 操作</dfn>'
    )
    assert ".dfn-tip::after" in _DOC_CSS
    assert "attr(data-tip)" in _DOC_CSS


def test_abbr_and_termy_render_without_raw_tags() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(
        Path("docs/learning/stages/stage2/36-fastapi-cli.md")
    )
    body = renderer.inline(
        '**FastAPI <abbr title="command line interface - 命令行接口">'
        "CLI</abbr>** 是命令行程序"
    )
    assert (
        '<abbr class="dfn-tip" tabindex="0" '
        'data-tip="command line interface - 命令行接口">CLI</abbr>'
    ) in body
    assert "&lt;abbr" not in body
    term = renderer.render(
        '<div class="termy">\n\n```console\n'
        '$ <font color="#4E9A06">fastapi</font> dev\n\n'
        '<span style="background-color:#009485">'
        '<font color="#D3D7CF"> FastAPI </font></span>  Starting\n'
        "```\n\n</div>\n\n正文"
    )
    assert "termy" not in term
    assert "&lt;div" not in term and "&lt;font" not in term
    assert 'data-copy="fastapi dev"' in term
    assert 'style="background-color:#009485"' in term
    assert 'style="color:#D3D7CF"' in term


def test_url_label_link_has_no_nested_anchor_or_front_icon() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _DOC_CSS, _Renderer

    renderer = _Renderer(
        Path("docs/learning/stages/stage1/02-path-params.md")
    )
    body = renderer.inline(
        "访问 [http://127.0.0.1:8000/items/foo]"
        "(http://127.0.0.1:8000/items/foo)，"
    )
    assert body.count("<a ") == 1
    assert (
        '>http://127.0.0.1:8000/items/foo</a>' in body
    )
    # Quote tint matches the left border, site-wide: blue border ->
    # light-blue background, red border -> light-red background.
    assert (
        "background:color-mix(in srgb,var(--accent) 10%,var(--bg));\n"
        "border-left:3px solid var(--accent)"
    ) in _DOC_CSS
    assert (
        "background:color-mix(in srgb,var(--strong) 10%,var(--bg));\n"
        "border-left:3px solid var(--strong)"
    ) in _DOC_CSS
    # Fold-quotes follow the same blue rule.
    assert (
        "border-left:3px solid var(--accent);border-radius:12px;\n"
        "padding:16px 20px;"
        "background:color-mix(in srgb,var(--accent) 10%,var(--bg))"
    ) in _DOC_CSS
    assert "border-left:3px solid var(--quote-bg)" not in _DOC_CSS


def test_bold_italic_nesting_renders_without_stray_stars() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    cases = {
        # bold wrapping single-* italic, closing stars adjacent
        "在**很多*路径操作***里": "在<strong>很多<em>路径操作</em></strong>里",
        "放在**每个*路径操作*的详细信息**中": (
            "放在<strong>每个<em>路径操作</em>的详细信息</strong>中"
        ),
        # italic immediately followed by bold (CJK neighbours)
        "为所有*表模型***创建表**。": "为所有<em>表模型</em><strong>创建表</strong>。",
        "和*路径操作***名称**（函数名）": (
            "和<em>路径操作</em><strong>名称</strong>（函数名）"
        ),
        # triple-star bold+italic
        "***重新启动***": "<strong><em>重新启动</em></strong>",
        # plain emphasis and a lone star stay intact
        "普通**加粗**和*斜体*": "普通<strong>加粗</strong>和<em>斜体</em>",
        "带凭证不能用 *，源写白名单": "带凭证不能用 *，源写白名单",
        # bare **kwargs must not pair with a later bold opener
        "**kwargs。框架代码里 **kwargs 常见": "**kwargs。框架代码里 **kwargs 常见",
    }
    for source, expected in cases.items():
        assert renderer.inline(source) == expected, source
    # The audited source lines render clean in their real docs.
    for rel, fragment in (
        (
            "docs/learning/stages/stage1/28-dependencies.md",
            "<strong>很多<em>路径操作</em></strong>",
        ),
        (
            "docs/learning/stages/stage1/41-sql-databases.md",
            "<em>表模型</em><strong>创建表</strong>",
        ),
        (
            "docs/learning/stages/stage2/31-generate-clients.md",
            "<em>路径操作</em><strong>名称</strong>",
        ),
        (
            "docs/learning/stages/stage1/11-schema-extra-example.md",
            "<strong>每个<em>路径操作</em>的详细信息</strong>",
        ),
        (
            "docs/learning/stages/stage3/07-server-workers.md",
            "<strong><em>重新启动</em></strong>",
        ),
    ):
        body = _Renderer(Path(rel)).render(
            Path(rel).read_text(encoding="utf-8")
        )
        assert fragment in body, rel


def test_pymdownx_tip_and_tab_blocks_render() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    tip = renderer.render(
        "/// tip | 提示\n\n尽可能使用 `Annotated` 版本。\n\n///\n"
    )
    assert tip == (
        "<blockquote><p><strong>提示</strong></p>\n"
        "<p>尽可能使用 <code>Annotated</code> 版本。</p></blockquote>"
    )
    tabs = renderer.render(
        "//// tab | `fastapi`\n\n如果您使用 `fastapi` 命令：\n\n"
        "```console\n$ fastapi run --workers 4\n```\n\n////\n\n"
        "//// tab | `uvicorn`\n\n"
        "```console\n$ uv run uvicorn main:app --workers 4\n```\n\n////\n"
    )
    assert tabs.count("data-content-tabs") == 1
    assert ">fastapi</button>" in tabs and ">uvicorn</button>" in tabs
    assert tabs.count('class="content-tab-panel') == 2
    assert "////" not in tabs
    # Console blocks inside tabs stay verbatim: no ps/bash switcher
    # collapsing the fastapi/uvicorn alternatives into one another.
    assert 'class="term-tabs"' not in tabs
    assert "$ fastapi run --workers 4" in tabs
    assert "$ uv run uvicorn main:app --workers 4" in tabs
    # Real docs: 6 tips in stage1/29, 1 in stage1/30, tab groups in
    # stage2/27, stage2/31 and stage3/07, none leaking raw markers.
    for rel, tips, groups in (
        ("docs/learning/stages/stage1/29-dependencies-classes-as-dependencies.md", 6, 0),
        ("docs/learning/stages/stage1/30-dependencies-sub-dependencies.md", 1, 0),
        ("docs/learning/stages/stage2/27-settings.md", 0, 1),
        ("docs/learning/stages/stage2/31-generate-clients.md", 0, 1),
        ("docs/learning/stages/stage3/07-server-workers.md", 0, 1),
    ):
        body = _Renderer(Path(rel)).render(
            Path(rel).read_text(encoding="utf-8")
        )
        assert body.count("<p><strong>提示</strong></p>") >= tips, rel
        assert body.count("data-content-tabs") >= groups, rel
        assert "/// tip" not in body and "//// tab" not in body, rel


def test_table_escaped_pipe_and_raw_html_cells() -> None:
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    renderer = _Renderer(Path("docs/learning/README.md"))
    table = renderer.render(
        "| 类型 | 说明 |\n|---|---|\n"
        "| `int \\| str` | 联合类型 |\n"
        "| `str \\| None` | 可空 |\n"
    )
    assert "<td><code>int | str</code></td>" in table
    assert "<td><code>str | None</code></td>" in table
    assert "\\" not in table and "`" not in table
    # Metadata cells nest <small>/<details>/<table>; whitelisted tags
    # pass through with attributes stripped, everything else escapes.
    meta = renderer.render(
        Path("docs/learning/stages/stage1/46-metadata.md").read_text(
            encoding="utf-8"
        )
    )
    assert "<small>自 OpenAPI 3.1.0" in meta
    assert "<details><summary><code>contact</code> 字段</summary>" in meta
    assert "<table><thead><tr><th>参数</th>" in meta
    assert "<strong>必须</strong>" in meta
    assert "&lt;small" not in meta and "&lt;details" not in meta
    assert "&lt;table" not in meta and "&lt;code" not in meta
    assert renderer.inline('<small onclick="x">hi</small>') == (
        "<small>hi</small>"
    )
    assert "&lt;script&gt;" in renderer.inline("<script>alert(1)</script>")


def test_rendered_docs_have_no_markdown_residue() -> None:
    """Every docs/**/*.md renders without leaked Markdown markers.

    Code/pre/script/style, annotation cards (their legends quote
    code verbatim, e.g. **kwargs) and mermaid diagrams are excluded;
    what remains is prose, where **, /// tip, //// tab, === ",
    { #attr }, backticks and escaped whitelisted tags are leaks.
    """
    from html.parser import HTMLParser
    from pathlib import Path

    from app.workbench.docs_render import _Renderer

    class Prose(HTMLParser):
        skip = {"pre", "code", "script", "style"}

        def __init__(self) -> None:
            super().__init__(convert_charrefs=False)
            self.out: list[str] = []
            self.depth = 0
            self.annot = 0

        def handle_starttag(self, tag, attrs):
            cls = dict(attrs).get("class", "") or ""
            if self.annot:
                if tag == "div":
                    self.annot += 1
                return
            if any(
                mark in cls
                for mark in (
                    "annot-card", "annot-fold", "code-annot",
                    "project-tree", "mermaid",
                )
            ):
                self.annot = 1
                return
            if tag in self.skip:
                self.depth += 1

        def handle_endtag(self, tag):
            if self.annot:
                if tag in ("div", "details"):
                    self.annot -= 1
                return
            if tag in self.skip and self.depth:
                self.depth -= 1

        def handle_data(self, data):
            if not self.depth and not self.annot:
                self.out.append(data)

        def handle_entityref(self, name):
            if not self.depth and not self.annot:
                self.out.append(f"&{name};")

    markers = (
        "**", "/// tip", "//// tab", '=== "', "{ #", "`",
        "&lt;small", "&lt;details", "&lt;table", "&lt;code",
        "&lt;strong", "&lt;kbd", "\\*",
    )
    docs = sorted(
        p
        for p in Path("docs").rglob("*.md")
        if "workbench" not in p.parts
    )
    assert len(docs) == 412  # 206 zh + 206 en twins
    leaks = []
    for path in docs:
        body = _Renderer(path).render(path.read_text(encoding="utf-8"))
        prose = Prose()
        prose.feed(body)
        text = "".join(prose.out)
        for marker in markers:
            if marker in text:
                leaks.append(f"{path}: {marker!r}")
    assert leaks == []


def test_mindmap_search_bilingual_and_index_groups() -> None:
    import json
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    raw = (root / "docs/workbench/mindmap/data.js").read_text(
        encoding="utf-8")
    tree = json.JSONDecoder().raw_decode(
        raw[raw.find("const DATA=") + len("const DATA="):])[0]
    nodes = []

    def walk(node):
        nodes.append(node)
        for child in node.get("children") or []:
            walk(child)

    walk(tree)
    cjk = re.compile(r"[一-鿿]")
    for node in nodes:
        if cjk.search(node["label"]):
            assert node.get("label_en"), node["label"]
            assert not cjk.search(node["label_en"]), node["label"]
        if node.get("desc"):
            assert node.get("desc_en"), node["desc"]
            assert not cjk.search(node["desc_en"]), node["desc"]
        if node.get("link"):
            assert node.get("link_en", "").endswith(".en.html") or (
                ".en.html#" in node.get("link_en", "")
            ), node["link"]
    mindmap_js = (
        root / "docs/workbench/mindmap/mindmap.js").read_text(
            encoding="utf-8")
    assert "n.label_en" in mindmap_js and "n.link_en" in mindmap_js

    from app.workbench.build import _search_index, load_workbench_data

    entries = _search_index(
        load_workbench_data(root / "docs/workbench/progress.json"))
    assert entries
    for entry in entries:
        assert entry.get("te") and entry.get("pe") and entry.get("ue")
        assert not cjk.search(entry["te"]), entry["t"]
        if entry.get("d"):
            assert entry.get("de"), entry["t"]
    # No duplicate English-twin document entries.
    assert not any(
        e["k"] == "文档" and ".en.html" in e["u"] for e in entries)
    search_js = (root / "docs/workbench/search.js").read_text(
        encoding="utf-8")
    page_js = (
        root / "docs/workbench/search/search-page.js").read_text(
            encoding="utf-8")
    assert "entry.ue" in search_js and "entry.te" in search_js
    assert "entry.ue" in page_js and "workbench-lang" in page_js

    # 学习索引: stage groups fold, only the first starts open.
    index_page = (
        root / "docs/workbench/docs/learning/README.html").read_text(
            encoding="utf-8")
    assert index_page.count('class="fold-list index-group"') >= 9
    assert index_page.count('index-group" open') == 1
    assert "阶段 0 Python 学习" in index_page

    # 390px guards: no sideways page scroll, lightbox fits.
    header = (root / "docs/workbench/header.css").read_text(
        encoding="utf-8")
    assert "html,body{overflow-x:clip}" in header
    ctx = (root / "docs/workbench/context-menu.js").read_text(
        encoding="utf-8")
    assert "max-width:100%;max-height:100%" in ctx
    assert "calc(100vw - 16px)" in ctx


def test_workbench_polish_946() -> None:
    """Index titles plain, loading state, progress contrast, aria zh."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    from app.workbench.build import (
        _search_index, build_search_html, build_workbench_html,
        load_workbench_data,
    )

    data = load_workbench_data(root / "docs/workbench/progress.json")
    entries = _search_index(data)
    for entry in entries:
        for field in ("t", "te"):
            title = entry.get(field, "")
            assert "](" not in title and "`" not in title, title
            assert not re.match(r"\d{2}-[a-z][a-z0-9-]*\s", title), title
    assert any(e["t"] == "4.3. range() 函数" for e in entries)
    assert any(e["t"] == "1. 课前甜点" for e in entries)

    home = build_workbench_html(data)
    assert '<html lang="zh-CN">' in home
    assert "跳到主要内容" in home
    assert "Skip to content" not in home
    assert 'aria-label="学习进度"' in home
    assert 'aria-label="今日任务与学习阶段"' in home
    assert 'aria-label="今日进度"' in home
    assert "Learning progress" not in home

    search = build_search_html(data)
    assert "索引加载中…" in search and "search-loading" in search
    page_js = (root / "docs/workbench/search/search-page.js").read_text(
        encoding="utf-8")
    assert "正在加载索引…" in page_js and "aria-busy" in page_js

    styles = (root / "docs/workbench/styles.css").read_text(
        encoding="utf-8")
    assert "--progress-track: #d9d1bf" in styles
    assert "--progress-track: #3f3f46" in styles
    assert "grid-auto-rows: 1fr" in styles
