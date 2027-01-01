"""Render repository Markdown docs into in-site static pages.

The workbench is deployed to GitHub Pages from ``docs/workbench``.
This module renders every ``docs/**/*.md`` file into
``docs/workbench/docs/<path>.html`` at build time so readers never
have to jump to GitHub.  Generated pages are build artifacts (see
``.gitignore``); CI regenerates them on every deploy.

A small purpose-built renderer covers the Markdown this repository
actually uses: headings with anchors, paragraphs, nested lists,
task checkboxes, tables, fenced code, blockquotes, horizontal
rules, ``<details>`` self-check blocks, Material-style content
tabs (``=== "title"`` with a four-space indented body, consecutive
tabs form one group; pymdownx ``//// tab | title`` blocks and
``/// tip | 提示`` admonitions render the same way), and inline
code / bold /
italic / links / images.  Relative links to other docs are
rewritten to the in-site page; relative images are copied next to
the generated pages.
"""

from __future__ import annotations

import html
import re
import shutil
import struct
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote

from app.workbench.code_annot import auto_annot_html

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DOCS_ROOT = _REPO_ROOT / "docs"
_OUT_ROOT = _DOCS_ROOT / "workbench" / "docs"
_GITHUB_BLOB = "https://github.com/code-chenxi/agent-starter/blob/main/"

_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}

# Build-time syntax highlighting (Pygments).  No client JS, works
# offline; token colors come from CSS variables so light/dark themes
# switch without regenerating pages.  Missing Pygments -> plain code.
try:
    from pygments import format as _pygments_format
    from pygments import highlight as _pygments_highlight
    from pygments.formatters import HtmlFormatter as _HtmlFormatter
    from pygments.lexers import get_lexer_by_name as _get_lexer
    from pygments.token import Token as _Token
    from pygments.util import ClassNotFound as _ClassNotFound

    _FORMATTER = _HtmlFormatter(nowrap=True, classprefix="tok-")
except ImportError:  # pragma: no cover - exercised only without pygments
    _pygments_highlight = None

_LEXER_ALIASES = {
    "py": "python", "sh": "bash", "shell": "bash", "zsh": "bash",
    "ksh": "bash", "terminal": "bash", "console": "console",
    "yml": "yaml", "ps1": "powershell", "pwsh": "powershell",
    "posh": "powershell", "cmd": "batch", "bat": "batch",
    "js": "javascript", "ts": "typescript",
}
_PLAIN_LANGS = {"", "text", "plain", "txt", "output"}
# Shell-family blocks need token reclassification (see below).
_SHELL_LANGS = {
    "bash", "sh", "shell", "zsh", "ksh", "terminal", "console",
    "shell-session", "powershell", "ps1", "pwsh", "pwsh-session", "posh",
    "cmd", "bat", "batch", "dosbatch", "winbatch",
}
# Prefix commands after which the next word is still a command name.
_COMMAND_PREFIXES = {
    "sudo", "env", "xargs", "time", "command", "builtin", "exec",
    "nohup", "nice",
}
_FLAG_RE = re.compile(r"^--?[A-Za-z][\w-]*$")
_COMMAND_RE = re.compile(r"^[\w./~+-]+$")


def _shell_tokens(code: str, lexer) -> list:
    """Reclassify shell tokens so commands and flags get colors.

    Pygments leaves external commands (``uvx``, ``pip``, ``curl``) as
    plain text in bash and as uncolored ``Name`` in PowerShell, so a
    shell block looked unhighlighted.  Promote the word in command
    position (line start, after ``|``/``&&``/``;``/prompt, after an
    env assignment or a prefix like ``sudo``) to ``Name.Builtin`` and
    flag-shaped words to ``Name.Attribute``.
    """
    out: list = []
    expect_command = True
    assign_value = False
    prev_was_space = True
    for tok, value in lexer.get_tokens(code):
        if tok in _Token.Generic.Prompt:
            out.append((tok, value))
            expect_command = True
            prev_was_space = True
            continue
        if "\n" in value:
            out.append((tok, value))
            expect_command = True
            assign_value = False
            prev_was_space = True
            continue
        if value.strip() == "":
            out.append((tok, value))
            prev_was_space = True
            continue
        if tok in _Token.Operator or tok in _Token.Punctuation:
            if value in ("|", "||", "&&", ";", "&"):
                expect_command = True
            out.append((tok, value))
            prev_was_space = False
            continue
        if expect_command and tok in _Token.Name.Variable:
            # ``FOO=bar cmd ...``: assignment, command still to come.
            assign_value = True
            out.append((tok, value))
            prev_was_space = False
            continue
        if assign_value and tok in _Token.Text:
            assign_value = False
            out.append((tok, value))
            prev_was_space = False
            continue
        if tok in (_Token.Text, _Token.Name) and value.strip() == value:
            if value in ("$", ">", "PS>"):
                out.append((tok, value))
                prev_was_space = False
                continue
            if expect_command and _COMMAND_RE.match(value):
                out.append((_Token.Name.Builtin, value))
                expect_command = value in _COMMAND_PREFIXES
                prev_was_space = False
                continue
            if _FLAG_RE.match(value) and (
                prev_was_space
                or (out and out[-1] == (_Token.Punctuation, "-"))
            ):
                if out and out[-1] == (_Token.Punctuation, "-"):
                    # PowerShell splits ``--copy`` into ``-`` + ``-copy``.
                    out[-1] = (_Token.Name.Attribute, "-")
                out.append((_Token.Name.Attribute, value))
                prev_was_space = False
                continue
        if tok not in _Token.Comment:
            expect_command = False
        out.append((tok, value))
        prev_was_space = False
    return out


def _highlight_code(code: str, lang: str) -> str | None:
    """Highlighted HTML for a fenced block, or None to render plain."""
    lang = lang.lower()
    if _pygments_highlight is None or lang in _PLAIN_LANGS:
        return None
    try:
        lexer = _get_lexer(_LEXER_ALIASES.get(lang, lang))
    except _ClassNotFound:
        return None
    if lang in ("console", "shell-session") and not re.search(
        r"^\s*(\$|>|PS>)\s", code, re.M
    ):
        # A prompt-less console block is commands, not session output.
        lexer = _get_lexer("bash")
    if lang in _SHELL_LANGS:
        highlighted = _pygments_format(_shell_tokens(code, lexer),
                                       _FORMATTER)
        return highlighted.rstrip("\n")
    return _pygments_highlight(code, lexer, _FORMATTER).rstrip("\n")

def _to_bash(cmd: str) -> str:
    """PowerShell-flavoured command -> bash equivalent (best effort)."""
    if "astral.sh/uv/install.ps1" in cmd:
        return "curl -LsSf https://astral.sh/uv/install.sh | sh"
    m = re.match(r"Test-Path\s+(.+)$", cmd)
    if m:
        return "test -e " + m.group(1).replace("\\", "/")
    m = re.match(r'\$env:(\w+)\s*=\s*"?([^"]*)"?$', cmd)
    if m:
        return f'export {m.group(1)}="{m.group(2)}"'
    return cmd.replace("\\", "/")


def _to_powershell(cmd: str) -> str:
    """Bash-flavoured command -> PowerShell equivalent (best effort)."""
    if "astral.sh/uv/install.sh" in cmd:
        return "irm https://astral.sh/uv/install.ps1 | iex"
    m = re.match(r"export\s+(\w+)=(.+)$", cmd)
    if m:
        return f"$env:{m.group(1)}={m.group(2)}"
    return cmd


_BASH_ONLY_RE = re.compile(
    r"astral\.sh/uv/(?:[\w.]+/)?install\.sh"
    r"|\b(?:curl|wget)\b[^\n]*\|\s*(?:sh|bash|less)\b"
    r"|^\s*(?:\$\s*)?(?:brew|sudo\s+port|apt(?:-get)?|yum|dnf|pacman)\b"
    r"|(?:^|\s)(?:>>?|source|\.)\s+~/"
    r"|^\s*(?:\$\s*)?rm\s+~/"
    r"|\.bashrc|\.zshrc|generate-shell-completion\s+(?:bash|zsh|fish|elvish)\b",
    re.M,
)
_POWERSHELL_ONLY_RE = re.compile(
    r"astral\.sh/uv/(?:[\w.]+/)?install\.ps1"
    r"|\birm\b[^\n]*\|\s*(?:iex|more)\b"
    r"|^\s*(?:PS>\s*|\$\s*)?(?:winget|scoop)\b"
    r"|\$PROFILE\b|generate-shell-completion\s+powershell\b"
    r"|\$HOME\\[^\n]*\.exe\b",
    re.M,
)


def _terminal_shell(code: str, lang: str) -> str | None:
    """Return the only valid shell, or None for convertible commands.

    Platform-specific official commands must stay verbatim under their
    own shell. Generic commands (uv/pip/cargo, Test-Path, exports)
    keep the PowerShell/Bash tabs.
    """
    bash_only = bool(_BASH_ONLY_RE.search(code))
    powershell_only = bool(_POWERSHELL_ONLY_RE.search(code))
    if bash_only != powershell_only:
        return "bash" if bash_only else "ps"
    if bash_only and powershell_only:
        return "bash" if lang in ("bash", "sh", "zsh", "ksh") else "ps"
    return None


_TERM_TAG_RE = re.compile(
    r'<font\s+color="([^"]+)">|</font>'
    r'|<span\s+style="([^"]+)">|</span>'
    r'|<u(?:\s+style="[^"]*")?>|</u>|<b>|</b>'
)


def _term_plain(line: str) -> str:
    """Terminal line with official colour tags stripped (copy/typing)."""
    return html.unescape(_TERM_TAG_RE.sub("", line))


def _term_html(line: str) -> str:
    """Terminal output line keeping official colours, escaping the rest.

    Official termy blocks carry <font color>/<span style>/<b>/<u>
    markup inside the console fence; only colour/background styles
    survive, everything else is escaped text.
    """
    out: list[str] = []
    pos = 0
    for m in _TERM_TAG_RE.finditer(line):
        out.append(html.escape(line[pos:m.start()]))
        tag = m.group(0)
        if m.group(1) is not None:
            out.append(
                f'<span style="color:{html.escape(m.group(1), quote=True)}">'
            )
        elif m.group(2) is not None:
            styles = ";".join(
                part.strip()
                for part in m.group(2).split(";")
                if part.strip().split(":")[0].strip()
                in ("color", "background-color")
            )
            out.append(
                f'<span style="{html.escape(styles, quote=True)}">'
                if styles else "<span>"
            )
        elif tag in ("</font>", "</span>"):
            out.append("</span>")
        elif tag.startswith("<u"):
            out.append("<u>")
        else:
            out.append(tag)
        pos = m.end()
    out.append(html.escape(line[pos:]))
    return "".join(out)


def _render_terminal(
    code: str, lang: str = "console", in_tab: bool = False
) -> str:
    """Interactive terminal for shell/console blocks.

    Mac-style header (dots left, language centred, copy right),
    commands type out line by line, the ``---> 100%`` line becomes
    an animated segmented progress bar. Multi-line blocks get
    ``fast`` to skip to the finished state, which then turns into
    ``restart`` to replay (official style); single-line blocks show
    no such button. Platform-specific commands are shown verbatim
    under one shell label; only generic commands get tabs. Inside a
    content tab the platform is already chosen by the tab itself,
    so the command stays verbatim under its own shell (``console``
    ``$`` commands are bash, ``pwsh-session`` is PowerShell) with
    no PowerShell/Bash switcher.
    """
    lines = code.split("\n")
    has_prompt = any(
        ln.startswith(("$ ", "PS> ")) for ln in lines
    )
    if in_tab:
        only_shell = (
            "ps"
            if lang.lower()
            in ("powershell", "ps1", "pwsh", "pwsh-session", "posh")
            or any(ln.startswith("PS> ") for ln in lines)
            else "bash"
        )
    else:
        only_shell = _terminal_shell(code, lang.lower())
    rows = []
    commands_ps = []
    commands_bash = []
    for line in lines:
        if line.strip() == "---> 100%":
            rows.append(
                '<span class="term-line term-progress-row" data-kind="progress">'
                '<span class="term-progress"><span class="term-bar"></span></span>'
                '<span class="term-pct">0%</span></span>'
            )
        elif line.startswith(("$ ", "PS> ")) or (
            line.strip() and not has_prompt
        ):
            cmd = line[2:] if line.startswith("$ ") else (
                line[4:] if line.startswith("PS> ") else line
            )
            cmd = _term_plain(cmd)
            if only_shell == "bash":
                cmd_ps = cmd_bash = cmd
            elif only_shell == "ps":
                cmd_ps = cmd_bash = cmd
            else:
                cmd_ps = _to_powershell(cmd)
                cmd_bash = _to_bash(cmd)
            commands_ps.append(cmd_ps)
            commands_bash.append(cmd_bash)
            initial = (
                "$ " + cmd_bash if only_shell == "bash"
                else "PS> " + cmd_ps
            )
            rows.append(
                '<span class="term-line" data-kind="cmd" data-text="'
                + html.escape(initial, quote=True)
                + '" data-text-ps="'
                + html.escape("PS> " + cmd_ps, quote=True)
                + '" data-text-bash="'
                + html.escape("$ " + cmd_bash, quote=True)
                + '"></span>'
            )
        elif line.strip():
            rows.append(
                '<span class="term-line term-out" data-kind="out">'
                + _term_html(line) + "</span>"
            )
    copy_ps = html.escape("\n".join(commands_ps), quote=True)
    copy_bash = html.escape("\n".join(commands_bash), quote=True)
    copy_initial = copy_bash if only_shell == "bash" else copy_ps
    fast_button = (
        '<button type="button" class="term-fast" aria-label="fast">'
        'fast <span aria-hidden="true">→</span></button>'
        if len(rows) > 1 else ""
    )
    if only_shell:
        label = "bash" if only_shell == "bash" else "powershell"
        shell_control = f'<span class="code-lang">{label}</span>'
    else:
        shell_control = (
            '<span class="term-tabs" role="tablist">'
            '<button type="button" class="term-tab active" data-shell="ps" '
            'role="tab" aria-selected="true">powershell</button>'
            '<button type="button" class="term-tab" data-shell="bash" '
            'role="tab" aria-selected="false">bash</button></span>'
        )
    return (
        '<div class="code-block term-block" data-term>'
        '<div class="code-head term-head">'
        '<span class="term-dots"><i></i><i></i><i></i></span>'
        + shell_control
        + '<span class="code-actions">'
        f'<button type="button" class="code-copy" data-copy="{copy_initial}" '
        f'data-copy-ps="{copy_ps}" data-copy-bash="{copy_bash}" '
        'data-i18n="copy">复制</button></span></div>'
        '<pre class="term-pre"><code>' + "\n".join(rows) + "</code></pre>"
        + fast_button
        + "</div>"
    )


_REPL_OUT_RE = re.compile(r"^# 输出:\s?(.*)$")


def _render_repl_terminal(code: str) -> str:
    """Stage-0 REPL examples as an interactive terminal.

    The official Python tutorial examples are interpreter sessions:
    source lines type out (no ``>>>`` prompt), ``# 输出:`` lines
    appear as terminal output. Copy yields the pure code only.
    """
    lines = code.split("\n")
    rows = []
    commands = []
    for idx, line in enumerate(lines):
        out = _REPL_OUT_RE.match(line)
        if out:
            rows.append(
                '<span class="term-line term-out" data-kind="out">'
                + html.escape(out.group(1)) + "</span>"
            )
        elif not line.strip():
            # Blank separator before output is not part of the
            # session; other blanks stay as spacing rows.
            nxt = lines[idx + 1] if idx + 1 < len(lines) else ""
            if not _REPL_OUT_RE.match(nxt):
                rows.append(
                    '<span class="term-line term-out" '
                    'data-kind="out"></span>'
                )
                commands.append("")
        else:
            commands.append(line)
            rows.append(
                '<span class="term-line" data-kind="cmd" data-text="'
                + html.escape(line, quote=True) + '">'
                + html.escape(line) + "</span>"
            )
    while commands and not commands[-1].strip():
        commands.pop()
    copy = html.escape("\n".join(commands), quote=True)
    fast_button = (
        '<button type="button" class="term-fast" aria-label="fast">'
        'fast <span aria-hidden="true">→</span></button>'
        if len(rows) > 1 else ""
    )
    return (
        '<div class="code-block term-block" data-term>'
        '<div class="code-head term-head">'
        '<span class="term-dots"><i></i><i></i><i></i></span>'
        '<span class="code-lang">python</span>'
        '<span class="code-actions">'
        f'<button type="button" class="code-copy" data-copy="{copy}" '
        'data-i18n="copy">复制</button></span></div>'
        '<pre class="term-pre"><code>' + "\n".join(rows) + "</code></pre>"
        + fast_button
        + "</div>"
    )


# Must-learn marker: source Markdown keeps ⭐ for parsing, rendered
# pages show a text badge instead (必学 / Required via i18n).
_REQ_BADGE = '<span class="req-badge" data-i18n="required">必学</span>'


def _escape_text(text: str) -> str:
    """Escape prose, rendering ⭐ as the must-learn badge."""
    text = re.sub(r"⭐\s*（12 周计划必学）", "⭐", text)
    text = re.sub(r"⭐\s*12 周计划必学", "⭐", text)
    text = re.sub(r"⭐\s*必学", "⭐", text)
    return html.escape(text).replace("⭐", _REQ_BADGE)


def _plain_marker(text: str) -> str:
    """⭐ as plain 必学 text for titles, tooltips and nav labels."""
    text = re.sub(r"⭐\s*（12 周计划必学）", "必学", text)
    text = re.sub(r"⭐\s*必学", "必学", text)
    return text.replace("⭐", "必学")

_INLINE_RE = re.compile(
    r"(`+)(.+?)\1"  # code span
    r"|!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"  # image
    r"|\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"  # link
    # bold+italic ***x***; bold may wrap single-* italic
    # (**每个*路径操作*的详细信息**, **很多*路径操作***), so the
    # closing ** must not be followed by a third star.
    r"|\*\*\*(.+?)\*\*\*"
    r"|\*\*(?!\s)(.+?)(?<!\s)\*\*(?!\*)"  # bold
    # italic: CJK neighbours are \w, so no word-boundary guards;
    # *表模型***创建表** closes right before the bold opener.
    r"|\*(?!\s)([^*\n]+?)(?<!\s)\*"  # italic
    r"|~~([^~]+)~~"  # strike
)


# English slugs for Chinese path segments, so generated doc URLs are
# readable ASCII instead of percent-encoded Chinese.  Source files keep
# their Chinese names; only the published URL changes, and legacy URLs
# get redirect pages (see build_docs_site).
_SEGMENT_SLUGS = {
    "01-uv安装与更新-Windows": "01-uv-install-update-windows",
    "02-FastAPI技能安装与排障-Windows":
        "02-fastapi-skills-install-troubleshoot-windows",
    "03-VSCode安装Python扩展与环境配置": "03-vscode-python-extension-setup",
    "04-FastAPI应用入口配置-entrypoint详解": "04-fastapi-entrypoint",
    "05-FastAPICloud云部署实操-ai-lab": "05-fastapicloud-deploy-ai-lab",
    "06-Python装饰器详解": "06-python-decorators",
    "07-Python异步编程详解": "07-python-async",
    "08-Python标准类型注解详解": "08-python-type-annotations",
    "09-Pydantic数据校验详解": "09-pydantic-validation",
    "10-FastAPI官方教程练习截图": "10-fastapi-tutorial-screenshots",
    "99-FastAPI与uv日常命令速查": "99-fastapi-uv-cheatsheet",
}


def _slug_segment(segment: str) -> str:
    """English slug for one path segment (stem, without suffix)."""
    if segment in _SEGMENT_SLUGS:
        return _SEGMENT_SLUGS[segment]
    if segment.isascii():
        return segment
    # Fallback for future Chinese names: keep the ASCII parts.
    slug = re.sub(r"[^A-Za-z0-9]+", "-", segment).strip("-").lower()
    return slug or "doc"


def _slug_relpath(rel: PurePosixPath) -> PurePosixPath:
    parts = [_slug_segment(part) for part in rel.parts[:-1]]
    last = rel.parts[-1]
    stem, dot, suffix = last.rpartition(".")
    if dot and stem:
        last = _slug_segment(stem) + "." + suffix
    else:
        last = _slug_segment(last)
    return PurePosixPath(*parts, last)


def doc_page_relpath(md_relpath: str) -> str:
    """Map a repo-relative docs path to its in-site page path.

    ``docs/learning/README.md`` -> ``docs/learning/README.html``
    (relative to the Pages root, i.e. ``docs/workbench/``).  Chinese
    segments become English slugs: ``06-Python装饰器详解.md`` ->
    ``06-python-decorators.html``.  Stage docs sit flat in their stage
    directory, beside the stage README (学习计划).
    """
    rel = PurePosixPath(md_relpath)
    if rel.parts and rel.parts[0] == "docs":
        rel = PurePosixPath(*rel.parts[1:])
    return "docs/" + _slug_relpath(rel.with_suffix(".html")).as_posix()


def legacy_doc_page_relpath(md_relpath: str) -> str:
    """Pre-slug page path (Chinese segments kept), for redirects."""
    rel = PurePosixPath(md_relpath)
    if rel.parts and rel.parts[0] == "docs":
        rel = PurePosixPath(*rel.parts[1:])
    return "docs/" + rel.with_suffix(".html").as_posix()


def _slug(text: str, seen: dict[str, int]) -> str:
    slug = re.sub(r"[^\w\- ]", "", text.strip().lower(), flags=re.UNICODE)
    slug = re.sub(r"\s+", "-", slug) or "section"
    count = seen.get(slug, 0)
    seen[slug] = count + 1
    return slug if count == 0 else f"{slug}-{count}"


def _image_size(path: Path) -> tuple[int, int] | None:
    """Pixel size of a local PNG/JPEG/GIF/WebP, for CLS-free <img>."""
    try:
        data = path.read_bytes()[:65536]
    except OSError:
        return None
    try:
        if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
            return struct.unpack(">II", data[16:24])
        if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
            return struct.unpack("<HH", data[6:10])
        if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 30:
            if data[12:16] == b"VP8X":
                w = int.from_bytes(data[24:27], "little") + 1
                h = int.from_bytes(data[27:30], "little") + 1
                return w, h
            return None
        if data[:2] == b"\xff\xd8":  # JPEG: scan for SOF marker
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xC0, 0xC1, 0xC2):
                    h, w = struct.unpack(">HH", data[i + 5:i + 9])
                    return w, h
                length = struct.unpack(">H", data[i + 2:i + 4])[0]
                i += 2 + length
    except (struct.error, IndexError):
        return None
    return None


_HEADING_CACHE: dict[str, list[tuple[str, str]]] = {}


def heading_anchor(md_relpath: str, label: str) -> str | None:
    """Anchor slug of the heading matching ``label`` in a docs file.

    Sub-topic labels come from learning-doc headings, sometimes with
    numbering added or dropped; match on normalized text so search
    and mindmap links land on the section, not just the page.
    """
    if md_relpath not in _HEADING_CACHE:
        seen: dict[str, int] = {}
        headings: list[tuple[str, str]] = []
        try:
            text = (_REPO_ROOT / md_relpath).read_text(
                encoding="utf-8", errors="ignore"
            )
        except OSError:
            text = ""
        for line in text.splitlines():
            match = re.match(r"^#{1,6}\s+(.+)$", line)
            if match:
                raw = match.group(1)
                attr = re.search(r"\{\s*#([\w-]+)\s*\}\s*$", raw)
                if attr:
                    raw = raw[:attr.start()].rstrip()
                title = re.sub(r"[*`]", "", re.sub(r"</?(?:dfn|abbr)[^>]*>", "", raw)).strip()
                slug = attr.group(1) if attr else _slug(title, seen)
                headings.append((title, slug))
        _HEADING_CACHE[md_relpath] = headings

    def norm(value: str) -> str:
        value = re.sub(r"^\d+(?:\.\d+)?\s*[.、]?\s*", "", value.strip())
        return re.sub(r"[\s`*_：:，,。()（）\-—/]", "", value.lower())

    target = norm(re.sub(r"^\d+\s+", "", label))
    if not target:
        return None
    headings = _HEADING_CACHE[md_relpath]
    for title, slug in headings:
        if norm(title) == target:
            return slug
    for title, slug in headings:
        normalized = norm(title)
        if len(target) >= 3 and (
            target in normalized or normalized in target
        ):
            return slug
    return None


class _Renderer:
    def __init__(self, source: Path, lang: str = "zh") -> None:
        self.source = source  # repo-relative posix path of the .md
        # UI language for generated copy (code annotations, fold
        # summaries); "en" for the English twin pages.
        self.lang = lang
        self.toc: list[tuple[int, str, str]] = []
        self._slugs: dict[str, int] = {}
        self.images: set[Path] = set()
        self.has_mermaid = False
        self._tab_seq = 0
        self._doc_title = ""
        self._last_heading = ""
        self._in_annot_section = False
        self._render_depth = 0
        self._fold_seq = 0
        self._has_manual_fold = False
        self._manual_fold_depth = 0

    # -- link rewriting -------------------------------------------------
    def resolve(self, target: str) -> str:
        target = target.strip()
        if not target or target.startswith(("#", "mailto:", "tel:")):
            return target
        if target.startswith(_GITHUB_BLOB):
            inner = unquote(target[len(_GITHUB_BLOB):]).split("#")[0]
            if inner.startswith("docs/") and inner.endswith(".md"):
                anchor = target.split("#", 1)[1] if "#" in target else ""
                return self._rel_url(doc_page_relpath(inner)) + (
                    f"#{anchor}" if anchor else ""
                )
            return self._rel_url("index.html") + "?q=" + quote(
                PurePosixPath(inner).name
            )
        if re.match(r"^[a-z][a-z0-9+.-]*://", target):
            return target
        path_part, _, anchor = target.partition("#")
        decoded = unquote(path_part)
        base = PurePosixPath(self.source).parent
        joined = PurePosixPath(base, decoded)
        parts: list[str] = []
        for part in joined.parts:
            if part == "..":
                if parts:
                    parts.pop()
            elif part not in (".", ""):
                parts.append(part)
        repo_rel = PurePosixPath(*parts).as_posix()
        suffix = PurePosixPath(repo_rel).suffix.lower()
        if repo_rel.startswith("docs/") and suffix == ".md":
            return self._rel_url(doc_page_relpath(repo_rel)) + (
                f"#{anchor}" if anchor else ""
            )
        if repo_rel.startswith("docs/") and suffix in _IMAGE_SUFFIXES:
            self.images.add(_REPO_ROOT / repo_rel)
            inner = repo_rel[len("docs/"):]
            return self._rel_url(
                "docs/" + _slug_relpath(PurePosixPath(inner)).as_posix()
            )
        if (_REPO_ROOT / repo_rel).is_dir():
            if repo_rel == "docs/workbench":
                return self._rel_url("index.html")
            readme = f"{repo_rel}/README.md"
            if (_REPO_ROOT / readme).is_file():
                return self._rel_url(doc_page_relpath(readme))
            return self._rel_url("docs/README.html")
        # Non-doc files (labs, app/) open via in-site search so
        # document pages never bounce readers to GitHub.
        return self._rel_url("index.html") + "?q=" + quote(
            PurePosixPath(repo_rel).name
        )

    def _rel_url(self, page_relpath: str) -> str:
        """URL of a Pages-root-relative path from this doc page."""
        depth = len(PurePosixPath(doc_page_relpath(self.source)).parts) - 1
        return "../" * depth + quote(page_relpath)

    # -- inline ---------------------------------------------------------
    def inline(self, text: str) -> str:
        out: list[str] = []
        pos = 0
        pattern = re.compile(
            # linked image [![alt](src)](href) -- inline icon links
            r"\[!\[([^\]]*)\]\(([^)\s]+)\)\]\(([^)\s]+)\)"
            r"|(`+)(.+?)\4"  # code span
            r"|!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"  # image
            r"|\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"  # link
            # bold+italic ***x*** first; bold may wrap single-*
            # italic (**每个*路径操作*的详细信息**,
            # **很多*路径操作***), so its closing ** must not be
            # followed by a third star.  Inner-edge spaces are not
            # emphasis (** kwargs ** stays literal), which also
            # keeps bare **kwargs from pairing with a later bold.
            r"|\*\*\*(.+?)\*\*\*"
            r"|\*\*(?!\s)(.+?)(?<!\s)\*\*(?!\*)"  # bold
            # italic: CJK neighbours are \w, so no word-boundary
            # guards; *表模型***创建表** and *路径操作***名称**
            # close right before the bold opener.
            r"|\*(?!\s)([^*\n]+?)(?<!\s)\*"  # italic
            r"|~~([^~]+)~~"  # strike
            r"|[（(](https?://[^）)\s]+)[）)]"  # parenthesized bare URL
            # bare URL (e.g. 官方链接：https://...) -- clickable,
            # green + external icon via article a[href^="http"] CSS;
            # trailing sentence punctuation stays outside the link
            r"|(https?://[^\s（）)】」]*"
            r"[^\s（）)】」.,;:!?，。；：！？、])"
            # official <dfn>/<abbr title="...">term</...> -- tooltip
            # term; inner may carry *emphasis* / **bold** / <code>
            r'|<(dfn|abbr)\s+title="([^"]*)">(.+?)</(?:dfn|abbr)>'
            # raw anchor from the official docs
            # (<a href="#in-a-hurry">赶时间吗？</a>) and <https://…>
            # autolinks; href is resolved/escaped on output.
            r'|<a\s+href="([^"]*)">'
            r"|</a>"
            r"|<(https?://[^>\s]+)>"
            # whitelisted raw HTML inside prose / table cells
            # (metadata docs nest <details><table> in a cell);
            # attributes are stripped on output, so no injection.
            r"|<(/?)(small|details|summary|table|thead|tbody|tr"
            r"|th|td|code|strong|em|br|kbd)(?:\s[^>]*)?(/?)>"
        )
        for match in pattern.finditer(text):
            out.append(_escape_text(text[pos:match.start()]))
            if match.group(3) is not None:
                src = html.escape(self.resolve(match.group(2)), quote=True)
                alt = html.escape(match.group(1), quote=True)
                href = html.escape(self.resolve(match.group(3)), quote=True)
                ext = ' target="_blank" rel="noreferrer"' if (
                    match.group(3).startswith("http")
                ) else ""
                out.append(
                    f'<a href="{href}"{ext} aria-label="{alt}">'
                    f'<img class="inline-icon" src="{src}" alt="{alt}">'
                    "</a>"
                )
            elif match.group(5) is not None:
                out.append(f"<code>{html.escape(match.group(5))}</code>")
            elif match.group(7) is not None:
                src = html.escape(self.resolve(match.group(7)), quote=True)
                alt = html.escape(match.group(6), quote=True)
                dims = ""
                target = match.group(7)
                if not re.match(r"^[a-z][a-z0-9+.-]*://", target):
                    joined = PurePosixPath(
                        PurePosixPath(self.source).parent,
                        unquote(target.partition("#")[0]),
                    )
                    parts: list[str] = []
                    for part in joined.parts:
                        if part == "..":
                            if parts:
                                parts.pop()
                        elif part not in (".", ""):
                            parts.append(part)
                    size = _image_size(_REPO_ROOT.joinpath(*parts))
                    if size:
                        dims = f' width="{size[0]}" height="{size[1]}"'
                caption = match.group(6).strip()
                # Empty alt means the author wants the image alone,
                # with no caption line under it.
                if caption in ("官方示意图", "示意图", "图片"):
                    stem = PurePosixPath(
                        unquote(target.partition("#")[0])
                    ).stem
                    stem = re.sub(r"^\d+-", "", stem)
                    stem = re.sub(r"-?official-?", " ", stem)
                    stem = re.sub(r"[-_]+", " ", stem).strip()
                    caption = stem or "示意图"
                caption_html = (
                    f'<span class="fig-caption">'
                    f"{html.escape(caption)}</span>"
                    if caption
                    else ""
                )
                # Dark annotated PNGs ship generated -light/-dark
                # siblings: light mode shows the -light variant
                # (original screenshot, or near-white for generated
                # diagrams), dark mode the -dark variant (margin
                # filled with the window color, side labels light).
                img_html = (
                    f'<img src="{src}" alt="{alt}"{dims} '
                    f'loading="lazy" decoding="async">'
                )
                if not re.match(r"^[a-z][a-z0-9+.-]*://", target):
                    stem = PurePosixPath(
                        unquote(target.partition("#")[0])
                    )
                    light_rel = stem.with_name(stem.stem + "-light.png")
                    joined_light = PurePosixPath(
                        PurePosixPath(self.source).parent, light_rel
                    )
                    lparts: list[str] = []
                    for part in joined_light.parts:
                        if part == "..":
                            if lparts:
                                lparts.pop()
                        elif part not in (".", ""):
                            lparts.append(part)
                    light_repo = PurePosixPath(*lparts).as_posix()
                    if (_REPO_ROOT / light_repo).is_file():
                        light_src = html.escape(
                            self.resolve(light_rel.as_posix()), quote=True
                        )
                        dark_rel = stem.with_name(stem.stem + "-dark.png")
                        dark_repo = PurePosixPath(
                            *lparts[:-1], dark_rel.name
                        ).as_posix()
                        dark_src = (
                            html.escape(
                                self.resolve(dark_rel.as_posix()),
                                quote=True,
                            )
                            if (_REPO_ROOT / dark_repo).is_file()
                            else src
                        )
                        img_html = (
                            f'<img class="annot-img-light" '
                            f'src="{light_src}" alt="{alt}"{dims} '
                            f'loading="lazy" decoding="async">'
                            f'<img class="annot-img-dark" '
                            f'src="{dark_src}" '
                            f'alt="{alt}"{dims} loading="lazy" '
                            f'decoding="async">'
                        )
                out.append(
                    f'<span class="doc-figure">'
                    f"{img_html}"
                    f"{caption_html}</span>"
                )
            elif match.group(9) is not None:
                href = html.escape(self.resolve(match.group(9)), quote=True)
                # [url](url): recursing would nest an <a> inside the
                # <a>; browsers split it into an empty outer link
                # whose ::after icon lands before the link text.
                if re.fullmatch(r"https?://\S+", match.group(8).strip()):
                    label = _escape_text(match.group(8))
                else:
                    label = self.inline(match.group(8))
                ext = ' target="_blank" rel="noreferrer"' if (
                    match.group(9).startswith("http")
                ) else ""
                out.append(f'<a href="{href}"{ext}>{label}</a>')
            elif match.group(10) is not None:
                out.append(
                    f"<strong><em>{self.inline(match.group(10))}"
                    "</em></strong>"
                )
            elif match.group(11) is not None:
                out.append(f"<strong>{self.inline(match.group(11))}</strong>")
            elif match.group(12) is not None:
                out.append(f"<em>{self.inline(match.group(12))}</em>")
            elif match.group(13) is not None:
                out.append(f"<del>{self.inline(match.group(13))}</del>")
            elif match.group(14) is not None:
                url = html.escape(match.group(14), quote=True)
                out.append(
                    f'<a class="ext-link" href="{url}" target="_blank" '
                    f'rel="noreferrer" title="{url}" '
                    'aria-label="打开外链">'
                    '<svg viewBox="0 0 24 24" fill="none" '
                    'stroke="currentColor" stroke-width="2" '
                    'stroke-linecap="round" stroke-linejoin="round" '
                    'aria-hidden="true"><path d="M14 4h6v6"/>'
                    '<path d="M20 4 11 13"/>'
                    '<path d="M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5"/>'
                    "</svg></a>"
                )
            elif match.group(15) is not None:
                url = html.escape(match.group(15), quote=True)
                out.append(
                    f'<a href="{url}" target="_blank" '
                    f'rel="noreferrer">{url}</a>'
                )
            elif match.group(16) is not None:
                # data-tip + CSS tooltip (no title attr, so the
                # browser's native tooltip does not double up)
                tip = html.escape(match.group(17), quote=True)
                inner = re.sub(
                    r"<code>(.*?)</code>", r"`\1`", match.group(18)
                )
                inner = re.sub(
                    r"</?(?:strong|b)>", "**", inner
                )
                tag = match.group(16)
                out.append(
                    f'<{tag} class="dfn-tip" tabindex="0" '
                    f'data-tip="{tip}">{self.inline(inner)}</{tag}>'
                )
            elif match.group(19) is not None:
                href = html.escape(
                    self.resolve(match.group(19)), quote=True
                )
                out.append(f'<a href="{href}">')
            elif match.group(0) == "</a>":
                out.append("</a>")
            elif match.group(20) is not None:
                url = html.escape(match.group(20), quote=True)
                out.append(
                    f'<a href="{url}" target="_blank" '
                    f'rel="noreferrer">{url}</a>'
                )
            elif match.group(22) is not None:
                # Whitelisted raw tag, attributes stripped.
                tag = match.group(22)
                if tag == "br":
                    out.append("<br>")
                elif match.group(21):
                    out.append(f"</{tag}>")
                else:
                    out.append(f"<{tag}>")
            pos = match.end()
        out.append(_escape_text(text[pos:]))
        return "".join(out)

    # -- blocks ---------------------------------------------------------
    _TAB_RE = re.compile(r'^(\s*)=== "([^"]+)"\s*$')
    # pymdownx blocks leaking from the official docs:
    #   /// tip | 提示 ... ///        admonition
    #   //// tab | 标题 ... ////      content tab (consecutive
    #                                 blocks form one group)
    _ADMON_RE = re.compile(
        r"^///\s+(tip|note|info|warning|danger|caution)"
        r"\s*(?:\|\s*(.*))?$"
    )
    _PYTAB_RE = re.compile(r"^////\s+tab\s*\|\s*(.+?)\s*$")
    _ADMON_TITLES = {
        "tip": "提示", "note": "提示", "info": "提示",
        "warning": "注意", "danger": "危险", "caution": "注意",
    }

    def _tabs_html(self, tabs: list[tuple[str, str]]) -> str:
        self._tab_seq += 1
        group = self._tab_seq
        buttons = []
        panels = []
        for idx, (title, body) in enumerate(tabs):
            active = idx == 0
            buttons.append(
                f'<button type="button" class="content-tab'
                f'{" active" if active else ""}" role="tab" '
                f'id="content-tab-{group}-{idx}" '
                f'aria-selected="{"true" if active else "false"}" '
                f'aria-controls="content-panel-{group}-{idx}" '
                f'data-tab-index="{idx}">{html.escape(title)}</button>'
            )
            panels.append(
                f'<div class="content-tab-panel'
                f'{" active" if active else ""}" role="tabpanel" '
                f'id="content-panel-{group}-{idx}" '
                f'aria-labelledby="content-tab-{group}-{idx}"'
                f'{" hidden" if not active else ""}>'
                # in_tab keeps console blocks verbatim: a Bash /
                # PowerShell (or fastapi / uvicorn) tab pair must
                # not collapse into the ps/bash shell switcher.
                f"{self.render(body, in_tab=True)}</div>"
            )
        return (
            '<div class="content-tabs" data-content-tabs>'
            '<div class="content-tab-bar" role="tablist">'
            + "".join(buttons)
            + "</div>"
            + "".join(panels)
            + "</div>"
        )

    def _collect_until(
        self, lines: list[str], i: int, closer: str
    ) -> tuple[list[str], int]:
        """Body lines until a lone ``closer`` line (fence-aware)."""
        body: list[str] = []
        in_fence = False
        while i < len(lines):
            cur = lines[i]
            if cur.strip().startswith("```"):
                in_fence = not in_fence
            elif not in_fence and cur.strip() == closer:
                return body, i + 1
            body.append(cur)
            i += 1
        return body, i

    def _render_admonition(
        self, lines: list[str], i: int, in_tab: bool
    ) -> tuple[str, int]:
        header = self._ADMON_RE.match(lines[i].strip())
        kind = header.group(1)
        title = (header.group(2) or "").strip() or self._ADMON_TITLES[kind]
        body, i = self._collect_until(lines, i + 1, "///")
        inner = self.render(
            f"**{title}**\n\n" + "\n".join(body), in_tab=in_tab
        )
        cls = (
            ' class="quote-warn"'
            if kind in ("warning", "danger", "caution")
            else ""
        )
        return f"<blockquote{cls}>{inner}</blockquote>", i

    def _render_pymdownx_tabs(
        self, lines: list[str], i: int
    ) -> tuple[str, int]:
        tabs: list[tuple[str, str]] = []
        while i < len(lines):
            header = self._PYTAB_RE.match(lines[i].strip())
            if not header:
                break
            # Titles may be code-formatted: //// tab | `fastapi`
            title = header.group(1).strip().strip("`")
            body, i = self._collect_until(lines, i + 1, "////")
            tabs.append((title, "\n".join(body)))
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and self._PYTAB_RE.match(lines[j].strip()):
                i = j
            else:
                break
        return self._tabs_html(tabs), i

    def _render_content_tabs(
        self, lines: list[str], i: int, in_tab: bool
    ) -> tuple[str, int]:
        """Material-style content tabs: ``=== "title"`` + indented body.

        Consecutive tab headers at the same indent form one group
        (the official uv docs structure: macOS/Linux | Windows,
        Bash | Zsh | fish | Elvish | PowerShell). Each body is the
        following blank or four-space-indented lines, dedented and
        rendered recursively with ``in_tab=True`` so terminal blocks
        inside keep their own platform verbatim.
        """
        base = len(self._TAB_RE.match(lines[i]).group(1))
        tabs: list[tuple[str, str]] = []
        while i < len(lines):
            header = self._TAB_RE.match(lines[i])
            if not header or len(header.group(1)) != base:
                break
            title = header.group(2)
            i += 1
            body: list[str] = []
            while i < len(lines):
                cur = lines[i]
                if not cur.strip():
                    body.append("")
                    i += 1
                    continue
                indent = len(cur) - len(cur.lstrip())
                if indent < base + 4:
                    break
                body.append(cur[base + 4:])
                i += 1
            while body and not body[-1].strip():
                body.pop()
            tabs.append((title, "\n".join(body)))
            # Blank lines between tab headers do not split the group.
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            nxt = self._TAB_RE.match(lines[j]) if j < len(lines) else None
            if nxt and len(nxt.group(1)) == base:
                i = j
            else:
                break
        return self._tabs_html(tabs), i

    def render(self, text: str, in_tab: bool = False) -> str:
        self._render_depth += 1
        if self._render_depth == 1:
            self._has_manual_fold = 'class="fold-list"' in text
        # Official admonitions arrive as **提示：提示**; keep one label.
        # Titled variants like **注意：技术细节** stay untouched.
        text = re.sub(
            r"(?m)^(\s*(?:>\s*)?)\*\*(提示|注意|警告|危险)：\2\*\*",
            r"\1**\2**",
            text,
        )
        lines = text.replace("\r\n", "\n").split("\n")
        blocks: list[str] = []
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            if not stripped:
                i += 1
                continue
            if self._TAB_RE.match(line):
                tabs_html, i = self._render_content_tabs(
                    lines, i, in_tab
                )
                blocks.append(tabs_html)
                continue
            if self._PYTAB_RE.match(stripped):
                tabs_html, i = self._render_pymdownx_tabs(lines, i)
                blocks.append(tabs_html)
                continue
            if self._ADMON_RE.match(stripped):
                admon_html, i = self._render_admonition(
                    lines, i, in_tab
                )
                blocks.append(admon_html)
                continue
            fence = re.match(r"^```\s*([A-Za-z][\w-]*)?.*$", stripped)
            if fence:
                lang = fence.group(1) or ""
                if lang.startswith("hl_lines"):
                    lang = ""
                fence_indent = len(line) - len(line.lstrip())
                body: list[str] = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    cur = lines[i]
                    # A fence nested in a list item carries the item
                    # indent on every line; strip it so prompts and
                    # commands stay verbatim.
                    if fence_indent and cur.startswith(
                        " " * fence_indent
                    ):
                        cur = cur[fence_indent:]
                    body.append(cur)
                    i += 1
                i += 1
                if lang == "mermaid":
                    self.has_mermaid = True
                    blocks.append(
                        '<div class="mermaid">'
                        + html.escape("\n".join(body))
                        + "</div>"
                    )
                elif lang in _SHELL_LANGS:
                    blocks.append(
                        _render_terminal(
                            "\n".join(body), lang, in_tab=in_tab
                        )
                    )
                elif (
                    self.source.as_posix().startswith(
                        "docs/learning/stages/stage0/"
                    )
                    and lang in ("python", "text", "")
                    and any(_REPL_OUT_RE.match(ln) for ln in body)
                ):
                    # Stage 0 only: REPL examples with output render
                    # as interactive terminal; other stages untouched.
                    blocks.append(_render_repl_terminal("\n".join(body)))
                else:
                    cls = f' class="language-{lang}"' if lang else ""
                    code = "\n".join(body)
                    highlighted = _highlight_code(code, lang)
                    inner = highlighted if highlighted is not None \
                        else html.escape(code)
                    pre_cls = ' class="hl"' if highlighted is not None else ""
                    label = html.escape(lang or "text")
                    # No run button on doc code blocks (user decision
                    # 2026-12-30): running code lives in the code
                    # runner area only; copy button stays.
                    blocks.append(
                        '<div class="code-block"><div class="code-head">'
                        '<span class="term-dots"><i></i><i></i><i></i></span>'
                        f'<span class="code-lang">{label}</span>'
                        '<span class="code-actions">'
                        '<button type="button" class="code-copy" '
                        f'data-copy="{html.escape(code, quote=True)}" '
                        'data-i18n="copy">复制</button></span></div>'
                        f"<pre{pre_cls}><code{cls}>"
                        + inner
                        + "</code></pre></div>"
                    )
                    # Auto annotation diagram below multiline code
                    # blocks that teach something (code_annot judges
                    # necessity); skip inside content tabs (each tab
                    # is an alternative) and when a hand-written
                    # diagram already follows the block.
                    if not in_tab:
                        nxt = next(
                            (ln.strip() for ln in lines[i:]
                             if ln.strip()), "")
                        if not nxt.startswith(
                                '<div class="code-annot"'):
                            annot = auto_annot_html(
                                code, lang, ui_lang=self.lang)
                            if annot:
                                blocks.append(
                                    self._annot_card(annot))
                continue
            heading = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
            if heading:
                level = len(heading.group(1))
                raw_title = heading.group(2)
                # MkDocs attr syntax: #### 查看 { #check-it }
                attr = re.search(r"\{\s*#([\w-]+)\s*\}\s*$", raw_title)
                if attr:
                    raw_title = raw_title[:attr.start()].rstrip()
                title = re.sub(r"[*`]", "", re.sub(r"</?(?:dfn|abbr)[^>]*>", "", raw_title))
                if attr:
                    slug = attr.group(1)
                    self._slugs[slug] = self._slugs.get(slug, 0) + 1
                else:
                    slug = _slug(title, self._slugs)
                if level == 1 and not self._doc_title:
                    self._doc_title = title
                self._in_annot_section = title == "标注图"
                if title != "标注图":
                    self._last_heading = title
                if level <= 5:
                    self.toc.append((level, title, slug))
                heading_html = (
                    f'<h{level} id="{slug}">'
                    f"{self.inline(raw_title)}</h{level}>"
                )
                i += 1
                if title == "本节目标":
                    # Goals fold into a quote block so the list never
                    # blends into the official body that follows it.
                    j = i
                    while j < len(lines) and not lines[j].strip():
                        j += 1
                    if j < len(lines) and re.match(
                        r"^\s*([-*+]|\d+[.)])\s+", lines[j]
                    ):
                        lst, i = self._render_list(lines, j)
                        blocks.append(
                            '<details class="fold-quote goals-fold">'
                            f'<summary id="{slug}">本节目标</summary>'
                            f"{lst}</details>"
                        )
                        continue
                blocks.append(heading_html)
                continue
            if re.match(r"^(-{3,}|\*{3,}|_{3,})$", stripped):
                blocks.append("<hr>")
                i += 1
                continue
            if stripped.startswith("<details") or stripped.startswith(
                "</details"
            ) or stripped.startswith("<summary"):
                if stripped.startswith('<details class="fold-list"'):
                    self._manual_fold_depth += 1
                elif stripped.startswith("</details"):
                    self._manual_fold_depth = max(
                        0, self._manual_fold_depth - 1)
                blocks.append(stripped)
                i += 1
                continue
            if re.fullmatch(r"<!--.*-->", stripped):
                # Formatter directives (<!-- fmt:off -->) are not prose.
                i += 1
                continue
            if re.fullmatch(
                r'<div class="(?:termy|screenshot)">|</div>', stripped
            ):
                # Official wrapper around a console block / image;
                # the inner block renders on its own (interactive
                # terminal / centred figure), wrapper is not prose.
                i += 1
                continue
            if stripped.startswith(
                ('<div class="code-annot"', '<div class="project-tree"')
            ):
                # Dashed-box code annotation / project-tree diagram
                # authored as inline
                # HTML in the Markdown; pass through until divs balance
                # so it renders as a diagram, not escaped source.
                raw: list[str] = []
                depth = 0
                while i < len(lines):
                    raw.append(lines[i])
                    depth += lines[i].count("<div") - lines[i].count(
                        "</div>"
                    )
                    i += 1
                    if depth <= 0:
                        break
                blocks.append(self._annot_card("\n".join(raw)))
                continue
            if stripped.startswith(">"):
                quote_lines: list[str] = []
                while i < len(lines) and lines[i].strip().startswith(">"):
                    quote_lines.append(
                        re.sub(r"^\s*>\s?", "", lines[i])
                    )
                    i += 1
                inner = self.render(
                    "\n".join(quote_lines), in_tab=in_tab
                )
                first = next(
                    (ln.strip() for ln in quote_lines if ln.strip()), ""
                )
                warn = re.match(r"^\*\*(注意|警告|危险)", first)
                cls = ' class="quote-warn"' if warn else ""
                blocks.append(f"<blockquote{cls}>{inner}</blockquote>")
                continue
            if self._is_table_start(lines, i):
                table, i = self._render_table(lines, i)
                blocks.append(table)
                continue
            if re.match(r"^\s*([-*+]|\d+[.)])\s+", line):
                lst, i = self._render_list(lines, i, in_tab)
                # Top-level unordered lists fold into panels (first
                # group open); ordered steps, checklist items, tab /
                # quote / admonition innards and nav lists stay plain.
                count = len(re.findall(r"<li[ >]", lst))
                if (
                    lst.startswith("<ul>")
                    and count >= 2
                    and not in_tab
                    and self._render_depth == 1
                    and self._manual_fold_depth == 0
                ):
                    self._fold_seq += 1
                    open_attr = (
                        " open"
                        if self._fold_seq == 1
                        and not self._has_manual_fold
                        else ""
                    )
                    heading = self._last_heading
                    if self.lang == "en":
                        label = (
                            f"{heading} · Key points"
                            if heading
                            and heading != self._doc_title
                            else "Key points"
                        )
                        count_text = f"({count})"
                    else:
                        label = (
                            f"{heading} · 要点"
                            if heading
                            and heading != self._doc_title
                            else "要点"
                        )
                        count_text = f"{count} 项"
                    lst = (
                        f'<details class="fold-list"{open_attr}>'
                        f"<summary>{html.escape(label)}"
                        f'<span class="fold-count">{count_text}</span>'
                        f"</summary>{lst}</details>"
                    )
                blocks.append(lst)
                continue
            para: list[str] = []
            while i < len(lines):
                cur = lines[i]
                if (
                    not cur.strip()
                    or re.match(r"^(#{1,6})\s+", cur)
                    or self._TAB_RE.match(cur)
                    or self._PYTAB_RE.match(cur.strip())
                    or self._ADMON_RE.match(cur.strip())
                    or cur.strip().startswith("```")
                    or re.match(r"^\s*([-*+]|\d+[.)])\s+", cur)
                    or cur.strip().startswith(
                        (
                            ">",
                            "<details",
                            "</details",
                            "<!--",
                            "</div>",
                            '<div class="screenshot">',
                            '<div class="termy">',
                            '<div class="code-annot"',
                            '<div class="project-tree"',
                        )
                    )
                    or self._is_table_start(lines, i)
                ):
                    break
                para.append(cur.strip())
                i += 1
            if para:
                blocks.append(f"<p>{self.inline(' '.join(para))}</p>")
            else:
                # Unrecognized block start; emit as paragraph, never stall.
                blocks.append(f"<p>{self.inline(stripped)}</p>")
                i += 1
        self._render_depth -= 1
        return "\n".join(blocks)

    def _split_legend(self, raw: str) -> tuple[str, str]:
        """Split annotation diagram and its legend fold block.

        The diagram card stands alone; the legend (second top-level
        child of .code-annot) goes in a details.fold-quote titled
        这些命令的作用 placed below, outside the card.
        """
        tags = list(re.finditer(r"<div\b[^>]*>|</div>", raw))
        if len(tags) < 4:
            return raw, ""
        depth = 0
        children: list[tuple[int, int]] = []
        start = None
        for m in tags[1:]:
            if m.group().startswith("</"):
                depth -= 1
                if depth == 0 and start is not None:
                    children.append((start, m.end()))
                    start = None
            else:
                if depth == 0:
                    start = m.start()
                depth += 1
        if len(children) < 2:
            return raw, ""
        s, e = children[-1]
        legend = raw[s:e]
        legend = re.sub(
            r"^<div\b", '<div class="annot-legend"', legend, count=1
        )
        title_match = re.search(
            r'data-legend-title="([^"]+)"', raw
        )
        title = (
            title_match.group(1) if title_match else ("What these commands do" if self.lang == "en" else "这些命令的作用")
        )
        folded = (
            '<details class="fold-quote annot-fold">'
            f"<summary>{html.escape(title)}</summary>"
            f"{legend}</details>"
        )
        return raw[:s] + raw[e:], folded

    def _annot_card(self, raw: str) -> str:
        """Window-card frame for annotation diagrams.

        Figure name sits top-right of the card header; annotation
        diagrams carry no caption below (image captions stay).
        """
        # Drop any bottom caption line authored inside the diagram.
        caption = ""
        cap = re.search(
            r'<div[^>]*>\s*图[：:]\s*([^<]+)</div>', raw
        )
        if cap:
            caption = cap.group(1).strip()
            raw = raw[: cap.start()] + raw[cap.end():]
        if 'class="project-tree"' in raw:
            # Already a window card: move the figure name top-right,
            # replacing the generic header note.
            name = caption or ("Project layout" if self.lang == "en" else "项目目录结构")
            raw = re.sub(
                r'(<span style="margin-left:auto[^"]*">)[^<]*(</span>)',
                lambda m: m.group(1) + html.escape(name) + m.group(2),
                raw,
                count=1,
            )
            return raw
        # Top-right card name is always 标注图 -- never the section
        # heading (e.g. 本节目标) or the document title.
        name = "Annotated" if self.lang == "en" else "标注图"
        raw, folded = self._split_legend(raw)
        dots = "".join(
            f'<span class="annot-dot" style="background:{c}"></span>'
            for c in ("#ef4444", "#f59e0b", "#22c55e")
        )
        return (
            '<div class="annot-card">'
            f'<div class="annot-head">{dots}'
            f'<span class="annot-name">{html.escape(name)}</span>'
            "</div>"
            f'<div class="annot-body">{raw}</div></div>{folded}'
        )

    def _is_table_start(self, lines: list[str], i: int) -> bool:
        if i + 1 >= len(lines) or "|" not in lines[i]:
            return False
        sep = lines[i + 1].strip()
        return bool(re.match(r"^\|?[\s:|-]+\|?$", sep)) and "-" in sep

    def _render_table(
        self, lines: list[str], i: int
    ) -> tuple[str, int]:
        def cells(row: str) -> list[str]:
            row = row.strip()
            if row.startswith("|"):
                row = row[1:]
            if row.endswith("|") and not row.endswith("\\|"):
                row = row[:-1]
            # Split on real separators only: \| is an escaped pipe
            # (`int \| str` in a code span) and a pipe inside a
            # code span is content, not a column boundary.
            out: list[str] = []
            buf: list[str] = []
            in_code = False
            idx = 0
            while idx < len(row):
                ch = row[idx]
                if ch == "\\" and idx + 1 < len(row) and row[idx + 1] == "|":
                    buf.append("|")
                    idx += 2
                    continue
                if ch == "`":
                    in_code = not in_code
                elif ch == "|" and not in_code:
                    out.append("".join(buf).strip())
                    buf = []
                    idx += 1
                    continue
                buf.append(ch)
                idx += 1
            out.append("".join(buf).strip())
            return out

        head = cells(lines[i])
        i += 2
        rows: list[list[str]] = []
        while i < len(lines) and "|" in lines[i] and lines[i].strip():
            rows.append(cells(lines[i]))
            i += 1
        thead = "".join(f"<th>{self.inline(c)}</th>" for c in head)
        body = "".join(
            "<tr>"
            + "".join(f"<td>{self.inline(c)}</td>" for c in row)
            + "</tr>"
            for row in rows
        )
        # No caption line above the table: the header row says it.
        return (
            f'<div class="table-wrap"><table><thead><tr>{thead}</tr>'
            f"</thead><tbody>{body}</tbody></table></div>",
            i,
        )

    def _render_list(
        self, lines: list[str], i: int, in_tab: bool = False
    ) -> tuple[str, int]:
        # indent, ordered, text, block-continuation Markdown chunks
        items: list[tuple[int, bool, str, list[str]]] = []

        def indent_of(line: str) -> int:
            return len(line) - len(line.lstrip())

        def is_block_start(line: str) -> bool:
            stripped = line.strip()
            return (
                stripped.startswith(("```", ">"))
                or bool(self._TAB_RE.match(line))
                or bool(self._PYTAB_RE.match(stripped))
                or bool(self._ADMON_RE.match(stripped))
                or bool(re.match(r"^#{1,6}\s+", stripped))
            )

        while i < len(lines):
            match = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", lines[i])
            if match:
                items.append(
                    (
                        len(match.group(1)),
                        bool(re.match(r"\d", match.group(2))),
                        match.group(3),
                        [],
                    )
                )
                i += 1
                continue
            if not items:
                break
            item_indent = items[-1][0]
            # A loose list: blank line(s) before the next item at the
            # base indent keep one list (numbering continues).
            if not lines[i].strip():
                j = i
                while j < len(lines) and not lines[j].strip():
                    j += 1
                nxt = (
                    re.match(
                        r"^(\s*)([-*+]|\d+[.)])\s+", lines[j]
                    )
                    if j < len(lines)
                    else None
                )
                if (
                    nxt
                    and len(nxt.group(1)) == items[0][0]
                    and bool(re.match(r"\d", nxt.group(2)))
                    == items[0][1]
                ):
                    i = j
                    continue
            # A blank line followed by an indented block (fence,
            # blockquote, content tabs) still belongs to the item,
            # e.g. the uninstall steps in the uv install guide.
            j = i
            while j < len(lines) and not lines[j].strip():
                j += 1
            if (
                j < len(lines)
                and indent_of(lines[j]) > item_indent
                and is_block_start(lines[j])
                and not re.match(
                    r"^\s*([-*+]|\d+[.)])\s+", lines[j]
                )
            ):
                dedent = indent_of(lines[j])
                block: list[str] = []
                i = j
                while i < len(lines):
                    cur = lines[i]
                    if not cur.strip():
                        # Keep the blank only if the block continues.
                        k = i
                        while k < len(lines) and not lines[k].strip():
                            k += 1
                        if (
                            k < len(lines)
                            and indent_of(lines[k]) > item_indent
                            and not re.match(
                                r"^\s*([-*+]|\d+[.)])\s+",
                                lines[k],
                            )
                        ):
                            block.append("")
                            i += 1
                            continue
                        break
                    if indent_of(cur) <= item_indent or re.match(
                        r"^\s*([-*+]|\d+[.)])\s+", cur
                    ):
                        break
                    block.append(
                        cur[dedent:]
                        if cur.startswith(" " * dedent)
                        else cur.lstrip()
                    )
                    i += 1
                items[-1][3].append("\n".join(block))
                continue
            # Continuation line indented under the previous item.
            if (
                lines[i].strip()
                and indent_of(lines[i]) > item_indent
                and not re.match(r"^(#{1,6})\s+", lines[i])
            ):
                indent, ordered, text, blocks = items[-1]
                items[-1] = (
                    indent,
                    ordered,
                    text + " " + lines[i].strip(),
                    blocks,
                )
                i += 1
                continue
            break

        def build(start: int, base_indent: int) -> tuple[str, int]:
            ordered = items[start][1]
            tag = "ol" if ordered else "ul"
            parts = [f"<{tag}>"]
            idx = start
            while idx < len(items):
                indent, is_ordered, text, blocks = items[idx]
                if indent < base_indent:
                    break
                if indent > base_indent:
                    nested, idx = build(idx, indent)
                    parts[-1] = parts[-1].removesuffix("</li>") + nested + "</li>"
                    continue
                if is_ordered != ordered:
                    break
                check = re.match(r"^\[([ xX])\]\s+(.*)$", text)
                if check:
                    done = check.group(1).lower() == "x"
                    mark = "☑" if done else "☐"
                    cls = "task-done" if done else "task-open"
                    parts.append(
                        f'<li class="{cls}"><span class="check">{mark}</span> '
                        f"{self.inline(check.group(2))}</li>"
                    )
                else:
                    parts.append(f"<li>{self.inline(text)}</li>")
                if blocks:
                    inner = "".join(
                        self.render(block, in_tab=in_tab)
                        for block in blocks
                    )
                    parts[-1] = (
                        parts[-1].removesuffix("</li>")
                        + inner
                        + "</li>"
                    )
                idx += 1
            parts.append(f"</{tag}>")
            return "".join(parts), idx

        rendered, _ = build(0, items[0][0])
        return rendered, i


_CHROME_STRINGS = {
    "zh": {
        "home": "工作台", "mindmap": "思维导图", "notes": "学习笔记", "board": "项目看板",
        "docs": "文档", "arch": "架构", "badge": "工作台", "searchPh": "搜清单、知识点、文档…（ / ）",
        "repo": "仓库", "toc": "本页目录", "prev": "上一篇",
        "next": "下一篇", "back": "返回工作台", "dark": "深色",
        "light": "浅色", "lang": "EN",
        "menu": "菜单", "nav": "文档导航", "copy": "复制", "copied": "已复制",
        "required": "必学", "run": "▶", "running": "…",
        "loadingPy": "首次运行需下载 Python 运行时（约 10MB）…",
        "noOutput": "（无输出）", "runError": "运行出错",
        "needsLocal": "这段代码依赖浏览器里装不上的包或本地服务，请在本地 IDE 运行。",
        "needsInput": "这段代码需要键盘输入，浏览器里跑不了，请在本地运行。",
        "snippetHint": "这是片段代码，`{name}` 依赖上文的定义，浏览器里单独跑不了。建议在本地 IDE 运行对应的完整示例。",
        "scaffoldNote": "（已自动补齐脚手架：{defs}）",
        "collapseNav": "收起文档导航", "expandNav": "展开文档导航",
        "collapseToc": "收起本页目录", "expandToc": "展开本页目录",
        "readingMeta": "创建于 {c} · 约 {a} 字 · 预计阅读 {b} 分钟",
        "readingMetaNoDate": "约 {a} 字 · 预计阅读 {b} 分钟",
        "checkProgress": "本地勾选 {a}/{b}（保存在本机浏览器）",
        "exportCheck": "导出勾选变更", "exportCopied": "已复制变更文本",
        "exportNone": "与仓库清单一致，没有本地变更。",
        "routesTitle": "已注册路由：", "code": "代码运行区", "search": "索引",
        "codeTitle": "代码运行区", "codeDesc": "全部 168 个示例文件（python-lab / ai-lab / app-lab / agent-lab / companion-lab / misc-lab），站内看源码、复制、直接运行。",
        "codeFiles": "{a} 个文件", "codeLines": "{a} 行",
        "backCode": "返回代码运行区", "codeList": "文件列表", "learningDoc": "学习文档",
        "runAll": "运行全部", "codeCells": "{a} 个 cell",
        "stage0": "阶段 0 Python 学习", "stage1": "教程-用户指南",
        "stage2": "高级用户指南", "stage3": "部署",
        "stageHowto": "如何操作 - 诀窍", "stageApp": "阶段 2 项目实战",
        "stageAgent": "阶段 3 Agent 开发", "stageFrontend": "阶段 4 前端开发", "stageMisc": "配套知识",
        "stage4": "配套知识",
    },
    "en": {
        "home": "Workbench", "mindmap": "Mindmap", "notes": "Learning notes", "board": "Project board",
        "docs": "Docs", "arch": "Architecture", "badge": "Learning hub", "searchPh": "Search checklist, topics, docs… ( / )",
        "repo": "Repository", "toc": "On this page", "prev": "Previous",
        "next": "Next", "back": "Back to hub", "dark": "Dark",
        "light": "Light", "lang": "中文",
        "menu": "Menu", "nav": "Documentation", "copy": "Copy", "copied": "Copied",
        "required": "Required", "run": "▶", "running": "…",
        "loadingPy": "First run downloads the Python runtime (~10MB)…",
        "noOutput": "(no output)", "runError": "Run failed",
        "needsLocal": "This snippet needs packages or local services unavailable in the browser; run it in your local IDE.",
        "needsInput": "This snippet needs keyboard input; run it locally.",
        "snippetHint": "This is a code snippet: `{name}` is defined earlier in the text, so it cannot run alone in the browser. Run the full example in your local IDE instead.",
        "scaffoldNote": "(Scaffold auto-added: {defs})",
        "collapseNav": "Collapse navigation", "expandNav": "Expand navigation",
        "collapseToc": "Collapse contents", "expandToc": "Expand contents",
        "readingMeta": "Created {c} · ~{a} words · {b} min read",
        "readingMetaNoDate": "~{a} words · {b} min read",
        "checkProgress": "Local checks {a}/{b} (saved in this browser)",
        "exportCheck": "Export check changes",
        "exportCopied": "Change text copied",
        "exportNone": "Matches the repository checklist; no local changes.",
        "routesTitle": "Registered routes:", "code": "Code playground", "search": "Index",
        "codeTitle": "Code playground", "codeDesc": "All 168 example files (python-lab / ai-lab / app-lab / agent-lab / companion-lab / misc-lab): read, copy and run in-site.",
        "codeFiles": "{a} files", "codeLines": "{a} lines",
        "backCode": "Back to code playground", "codeList": "Files", "learningDoc": "Learning doc",
        "runAll": "Run all", "codeCells": "{a} cells",
        "stage0": "Stage 0 · Python", "stage1": "Tutorial - User Guide",
        "stage2": "Advanced User Guide", "stage3": "Deployment",
        "stageHowto": "How-To Recipes", "stageApp": "Stage 2 · Project Practice",
        "stageAgent": "Stage 3 · Agent Development",
        "stageMisc": "Appendix · Misc",
        "stage4": "Companion topics",
    },
}


# Minimal fastapi/starlette stand-in injected into Pyodide's
# sys.modules: micropip cannot install fastapi in the browser (its
# dependency chain has no wasm wheels), so snippets get this stub
# instead. It only registers routes; it is not an HTTP server.
_FASTAPI_STUB = r"""
import sys as _sys, types as _types, re as _re

class _Route:
    def __init__(self, path, methods, endpoint=None):
        self.path = path
        self.methods = set(methods or [])
        self.endpoint = endpoint

class _Router:
    def __init__(self, *args, prefix="", **kwargs):
        self.prefix = (prefix or "").rstrip("/")
        self.routes = []
    def _register(self, methods, path):
        def deco(fn):
            self.routes.append(
                _Route(self.prefix + path, methods, fn))
            return fn
        return deco
    def get(self, path, **kw): return self._register({"GET"}, path)
    def post(self, path, **kw): return self._register({"POST"}, path)
    def put(self, path, **kw): return self._register({"PUT"}, path)
    def delete(self, path, **kw):
        return self._register({"DELETE"}, path)
    def patch(self, path, **kw):
        return self._register({"PATCH"}, path)
    def head(self, path, **kw): return self._register({"HEAD"}, path)
    def options(self, path, **kw):
        return self._register({"OPTIONS"}, path)
    def websocket(self, path, **kw):
        return self._register({"WEBSOCKET"}, path)
    def api_route(self, path, methods=None, **kw):
        return self._register(set(methods or ["GET"]), path)
    def include_router(self, router, prefix="", **kw):
        base = self.prefix + (prefix or "").rstrip("/")
        for r in getattr(router, "routes", []):
            self.routes.append(_Route(base + r.path, r.methods,
                                      r.endpoint))
    def middleware(self, *a, **kw):
        return lambda fn: fn
    def on_event(self, *a, **kw):
        return lambda fn: fn
    def exception_handler(self, *a, **kw):
        return lambda fn: fn
    def add_middleware(self, *a, **kw): pass
    def add_api_route(self, path, endpoint=None, methods=None, **kw):
        self.routes.append(_Route(self.prefix + path,
                                  set(methods or ["GET"]), endpoint))
    def mount(self, *a, **kw): pass

class FastAPI(_Router):
    pass

class APIRouter(_Router):
    pass

class HTTPException(Exception):
    def __init__(self, status_code=500, detail=None, **kw):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail

class _Placeholder:
    def __init__(self, *a, **kw):
        self.args, self.kwargs = a, kw
    def __call__(self, *a, **kw):
        if len(a) == 1 and callable(a[0]) and not kw:
            return a[0]
        return _Placeholder(*a, **kw)

def _param(default=None, *a, **kw):
    return default

def _depends(dep=None, *a, **kw):
    return dep

class _Status:
    def __getattr__(self, name):
        m = _re.search(r"(\d{3})", name)
        return int(m.group(1)) if m else 200

class _StubModule(_types.ModuleType):
    __wb_stub__ = True
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        cls = type(name, (_Placeholder,), {})
        setattr(self, name, cls)
        return cls

def _make(name, **attrs):
    mod = _StubModule(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    _sys.modules[name] = mod
    return mod

if not getattr(_sys.modules.get("fastapi"), "__wb_stub__", False) \
        and "fastapi" not in _sys.modules:
    _status = _Status()
    _common = dict(
        FastAPI=FastAPI, APIRouter=APIRouter,
        HTTPException=HTTPException, Depends=_depends,
        Security=_depends, Query=_param, Path=_param, Body=_param,
        Header=_param, Cookie=_param, Form=_param, File=_param,
        status=_status,
    )
    for _n in ("Request", "Response", "WebSocket", "UploadFile",
               "BackgroundTasks", "WebSocketDisconnect"):
        _common[_n] = type(_n, (_Placeholder,), {})
    _fa = _make("fastapi", **_common)
    _make("starlette", status=_status)
    for _sub in ("responses", "security", "exceptions", "encoders",
                 "params", "routing", "applications", "datastructures",
                 "requests", "websockets", "background", "concurrency",
                 "dependencies", "middleware", "middleware.cors",
                 "middleware.gzip", "staticfiles", "templating",
                 "testclient"):
        _m = _make("fastapi." + _sub)
        setattr(_fa, _sub.split(".")[0], _m)
        _make("starlette." + _sub)
    _sys.modules["fastapi.responses"].JSONResponse = type(
        "JSONResponse", (_Placeholder,), {})
    _sys.modules["fastapi.security"].OAuth2PasswordBearer = type(
        "OAuth2PasswordBearer", (_Placeholder,), {})
    _sys.modules["fastapi.middleware.cors"].CORSMiddleware = type(
        "CORSMiddleware", (_Placeholder,), {})
"""

# Simple pydantic stand-in, used only when micropip cannot install
# the real pydantic (which normally has wasm wheels).
_PYDANTIC_STUB = r"""
import sys as _sys, types as _types

class ValidationError(Exception):
    pass

def Field(default=None, *a, default_factory=None, **kw):
    if default_factory is not None:
        return default_factory()
    return None if default is Ellipsis else default

def _validator(*a, **kw):
    if len(a) == 1 and callable(a[0]) and not kw:
        return a[0]
    return lambda fn: fn

class BaseModel:
    def __init__(self, **data):
        fields = {}
        for klass in reversed(type(self).__mro__):
            fields.update(getattr(klass, "__annotations__", {}) or {})
        for name, ann in fields.items():
            if name.startswith("_"):
                continue
            if name in data:
                value = data[name]
            elif hasattr(type(self), name):
                value = getattr(type(self), name)
            else:
                raise ValidationError(
                    "missing required field: " + name)
            if isinstance(ann, type) and ann in (int, float, str,
                                                 bool) \
                    and value is not None \
                    and not isinstance(value, ann):
                try:
                    value = ann(value)
                except Exception:
                    raise ValidationError(
                        "invalid value for field: " + name)
            setattr(self, name, value)
        for name, value in data.items():
            if not hasattr(self, name):
                setattr(self, name, value)
    def model_dump(self, **kw):
        return {k: v for k, v in self.__dict__.items()
                if not k.startswith("_")}
    def dict(self, **kw):
        return self.model_dump(**kw)
    def __repr__(self):
        inner = ", ".join("%s=%r" % kv
                          for kv in self.model_dump().items())
        return "%s(%s)" % (type(self).__name__, inner)
    def __eq__(self, other):
        return type(self) is type(other) and \
            self.model_dump() == other.model_dump()

class _StubModule(_types.ModuleType):
    __wb_stub__ = True
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        cls = type(name, (str,), {})
        setattr(self, name, cls)
        return cls

if "pydantic" not in _sys.modules:
    _mod = _StubModule("pydantic")
    _mod.BaseModel = BaseModel
    _mod.RootModel = BaseModel
    _mod.Field = Field
    _mod.ValidationError = ValidationError
    _mod.field_validator = _validator
    _mod.model_validator = _validator
    _mod.computed_field = property
    _mod.ConfigDict = dict
    _sys.modules["pydantic"] = _mod
"""

_DOC_CSS = """
:root{--bg:#f4f1ea;--surface:#faf7f0;--surface-2:#ede8dd;--text:#33302a;
--muted:#5f5a4f;--border:#ddd6c7;--accent:#2f5fb3;--strong:#b91c1c;--link:#047857;
--code-bg:#efeadf;--inline-code-bg:#efeadf;--inline-code-border:#ddd6c7;
--quote-bg:#faf7f0;--shadow:0 1px 2px rgba(60,50,30,.06);
--tok-k:#cf222e;--tok-s:#0a3069;--tok-c:#6e7781;--tok-n:#0550ae;
--tok-f:#8250df;--tok-d:#953800;--tok-b:#0550ae;--tok-t:#116329;
--req-fg:#92400e;--req-bg:#fef3c7;--req-border:#fcd34d;--cb-bg:#efeadf;--cb-head:#e7e1d2;--cb-border:#d8d0bd;--cb-text:#33302a;--cb-muted:#5f5a4f;--cb-ctl:#faf7f0;--cb-ctl-border:#d8d0bd;--cb-ctl-hover:#e7e1d2;--cb-hover-text:#33302a;--cb-tab-active:#faf7f0;--cb-tab-active-text:#33302a;--cb-progress:#ddd6c7;--cb-bar:#6f6a5e;
--font-code:"JetBrains Mono","Noto Sans SC","PingFang SC",
"Microsoft YaHei",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
:root[data-theme="dark"]{--bg:#09090b;--surface:#101012;--surface-2:#18181b;
--text:#fafafa;--muted:#a1a1aa;--border:#27272a;--accent:#60a5fa;
--strong:#f87171;--link:#34d399;--code-bg:#141416;--inline-code-bg:#303038;
--inline-code-border:#4b4b55;--quote-bg:#101012;--shadow:0 1px 2px rgba(0,0,0,.4);
--tok-k:#ff7b72;--tok-s:#a5d6ff;--tok-c:#8b949e;--tok-n:#79c0ff;
--tok-f:#d2a8ff;--tok-d:#ffa657;--tok-b:#79c0ff;--tok-t:#7ee787;
--req-fg:#fcd34d;--req-bg:rgba(245,158,11,.14);--req-border:rgba(245,158,11,.45);--cb-bg:#1e1e24;--cb-head:#2a2a32;--cb-border:#3a3a42;--cb-text:#e6e6eb;--cb-muted:#a1a1aa;--cb-ctl:#2a2a32;--cb-ctl-border:#4b4b55;--cb-ctl-hover:#3a3a42;--cb-hover-text:#ffffff;--cb-tab-active:#3a3a42;--cb-tab-active-text:#ffffff;--cb-progress:#2a2a32;--cb-bar:#ffffff;}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
--bg:#09090b;--surface:#101012;--surface-2:#18181b;--text:#fafafa;
--muted:#a1a1aa;--border:#27272a;--accent:#60a5fa;--strong:#f87171;--link:#34d399;
--code-bg:#141416;--inline-code-bg:#303038;--inline-code-border:#4b4b55;
--quote-bg:#101012;--shadow:0 1px 2px rgba(0,0,0,.4);
--tok-k:#ff7b72;--tok-s:#a5d6ff;--tok-c:#8b949e;--tok-n:#79c0ff;
--tok-f:#d2a8ff;--tok-d:#ffa657;--tok-b:#79c0ff;--tok-t:#7ee787;
--req-fg:#fcd34d;--req-bg:rgba(245,158,11,.14);--req-border:rgba(245,158,11,.45);--cb-bg:#1e1e24;--cb-head:#2a2a32;--cb-border:#3a3a42;--cb-text:#e6e6eb;--cb-muted:#a1a1aa;--cb-ctl:#2a2a32;--cb-ctl-border:#4b4b55;--cb-ctl-hover:#3a3a42;--cb-hover-text:#ffffff;--cb-tab-active:#3a3a42;--cb-tab-active-text:#ffffff;--cb-progress:#2a2a32;--cb-bar:#ffffff;}}
*{box-sizing:border-box;scrollbar-width:thin;
scrollbar-color:color-mix(in srgb,var(--muted) 35%,transparent) transparent}
*::-webkit-scrollbar{width:6px;height:6px}
*::-webkit-scrollbar-thumb{border-radius:3px;
background:color-mix(in srgb,var(--muted) 30%,transparent)}
*::-webkit-scrollbar-thumb:hover{
background:color-mix(in srgb,var(--muted) 55%,transparent)}
*::-webkit-scrollbar-track{background:transparent}
html{scroll-behavior:smooth;scroll-padding-top:76px;scrollbar-gutter:stable;
overflow-anchor:none}
body{margin:0;background:var(--bg);color:var(--text);
font:400 15.5px/1.75 var(--font-code);
-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline;text-underline-offset:3px}
::selection{background:color-mix(in srgb,var(--accent) 22%,transparent)}
.site-header{position:sticky;top:0;z-index:10;display:flex;gap:16px;
align-items:center;min-height:56px;padding:0 20px;
background:color-mix(in srgb,var(--bg) 88%,transparent);
backdrop-filter:blur(12px);border-bottom:1px solid var(--border)}
.brand{font-weight:700;color:var(--text);display:flex;gap:9px;align-items:center;
font-size:14.5px;letter-spacing:-.01em}
.brand:hover{text-decoration:none}
.brand-mark{background:var(--text);color:var(--bg);border-radius:7px;
padding:3px 7px;font-size:12px;font-weight:700;letter-spacing:.03em}
.top-nav{margin-left:auto;display:flex;gap:16px;align-items:center;font-size:13.5px}
.top-nav a{color:var(--muted);font-weight:500}
.top-nav a,.top-nav button,.lang-menu{display:inline-flex;align-items:center;gap:5px}
.nav-icon{width:15px;height:15px;flex:none}
.top-nav a:hover{color:var(--text);text-decoration:none}
.top-nav a[aria-current="page"]{color:var(--text);font-weight:700}
.brand-badge{padding:2px 8px;border:1px solid var(--border);border-radius:999px;
color:var(--muted);font-size:11px;font-weight:500}
.header-search{position:relative;flex:1;max-width:420px;margin:0 auto}
.header-search input{width:100%;min-height:36px;font:inherit;font-size:13px;
padding:6px 12px;border:1px solid var(--border);border-radius:8px;
background:var(--surface);color:var(--text)}
.theme-toggle{font:inherit;font-size:12.5px;border:1px solid var(--border);
background:var(--surface);color:var(--text);border-radius:8px;
padding:5px 11px;cursor:pointer;box-shadow:var(--shadow)}
.theme-toggle:hover{background:var(--surface-2)}
.menu-toggle{display:none}
.layout{display:grid;grid-template-columns:300px minmax(0,800px) 292px;gap:32px;
justify-content:center;max-width:1580px;margin:0 auto;padding:32px 24px 72px}
.side-nav{position:sticky;top:72px;align-self:start;
height:calc(100vh - 96px);overflow-y:auto;overscroll-behavior:contain;
font-size:13px;line-height:1.55;padding:2px 10px 24px 2px;
scrollbar-width:thin;scrollbar-gutter:stable;border-right:1px solid var(--border)}
.side-nav h2{font-size:11.5px;font-weight:700;color:var(--muted);
text-transform:uppercase;letter-spacing:.08em;margin:2px 0 12px}
.side-nav details{margin:1px 0}
.side-nav summary{cursor:pointer;list-style:none;padding:5px 8px;
border-radius:8px;font-weight:600;color:var(--text);display:flex;
align-items:center;gap:6px;white-space:nowrap;overflow:hidden;
text-overflow:ellipsis}
.side-nav summary::-webkit-details-marker{display:none}
.side-nav summary::before{content:"›";color:var(--muted);font-size:15px;
line-height:1;transition:transform .15s ease;flex:none;width:12px;
text-align:center}
.side-nav details[open]>summary::before{transform:rotate(90deg)}
.side-nav summary:hover{background:var(--surface-2)}
.side-nav .nav-children{margin-left:13px;padding-left:9px;
border-left:1px solid var(--border)}
.side-nav a{display:block;padding:4px 8px 4px 26px;border-radius:8px;
color:var(--muted);
white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.side-nav a:hover{color:var(--text);background:var(--surface-2);
text-decoration:none}
.side-nav a.active{color:var(--accent);background:
color-mix(in srgb,var(--accent) 10%,transparent);font-weight:700}
.side-nav summary a{display:inline;padding:0;color:inherit;
background:none}
.side-nav summary a:hover{color:var(--accent);background:none}
.side-nav summary a.active{background:none}
.side-nav a.nav-title{font-weight:600;color:var(--text);padding:5px 8px 5px 26px}
.side-nav a.nav-title.active{color:var(--accent);background:none;font-weight:700}
/* Standalone titles hover exactly like stage titles: accent text
   on the same surface-2 background as a hovered summary. */
.side-nav a.nav-title:hover{color:var(--accent);
background:var(--surface-2);text-decoration:none}
/* Every left-nav title (stage groups, 部署/配套知识/参考资料/
   其他文档, nested groups, standalone FastAPI CLI etc.) uses the
   exact stage-title font; do not rely on summary/a inheritance. */
.side-nav summary,.side-nav summary a,.side-nav a.nav-title{
font-family:var(--font-code);font-size:13px;font-weight:600;
line-height:1.55}
.side-nav summary a.active,.side-nav a.nav-title.active{font-weight:700}
.nav-overlay{display:none}
.toc{position:sticky;top:80px;align-self:start;
max-height:calc(100vh - 104px);overflow:auto;font-size:13px;line-height:1.5;
padding-right:6px;scrollbar-width:thin;scrollbar-gutter:stable}
.toc h2{font-size:11.5px;font-weight:700;color:var(--muted);
text-transform:uppercase;letter-spacing:.08em;margin:2px 0 12px}
.toc ul{list-style:none;margin:0;padding:0;border-left:1px solid var(--border)}
.toc li{margin:2px 0}
.toc a{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;
overflow:hidden;padding:5px 8px 5px 16px;margin-left:-1px;color:var(--muted);
border-left:2px solid transparent;border-radius:0 8px 8px 0;
overflow-wrap:anywhere}
.toc a:hover{color:var(--text);text-decoration:none;border-left-color:var(--accent)}
body.arch-page .layout{grid-template-columns:minmax(0,800px) 292px}
body.arch-page .menu-toggle{display:none!important}
@media (max-width:1380px){body.arch-page .layout{
grid-template-columns:minmax(0,800px)}}
.toc a.active{color:var(--text);border-left-color:var(--accent);
background:color-mix(in srgb,var(--accent) 8%,transparent)}
.toc .lvl3 a{padding-left:32px;font-size:12.5px}
article{min-width:0;max-width:800px}
article h1,article h2,article h3,article h4,article h5,article h6{
scroll-margin-top:76px}
article>*:first-child{margin-top:0}
article h1{font-size:29px;font-weight:700;line-height:1.35;
letter-spacing:-.01em;margin:6px 0 22px}
article h2{font-size:21px;font-weight:700;line-height:1.4;
margin:40px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--border)}
article h3{font-size:17px;font-weight:600;line-height:1.45;margin:30px 0 10px}
article h4{font-size:15.5px;font-weight:600;margin:24px 0 8px}
article h5,article h6{font-size:14.5px;font-weight:600;margin:20px 0 8px}
article details.goals-fold{margin:26px 0 30px}
article details.goals-fold ul,article details.goals-fold ol{margin:0}
article p{margin:0 0 16px}
article ul,article ol{margin:0 0 16px;padding-left:26px}
article li{margin:5px 0}
article li>ul,article li>ol{margin:5px 0 8px}
article strong{font-weight:700;color:var(--strong)}
article a{color:var(--link)}
article .dfn-tip{position:relative;font-style:normal;cursor:help;
text-decoration:underline dotted var(--accent) 1.5px;
text-underline-offset:4px}
article .dfn-tip::after{content:attr(data-tip);position:absolute;
left:50%;bottom:calc(100% + 8px);transform:translate(-50%,2px);
width:max-content;max-width:min(320px,80vw);white-space:normal;
background:var(--text);color:var(--bg);font-size:12.5px;font-weight:400;
line-height:1.55;text-align:left;padding:7px 10px;border-radius:8px;
box-shadow:0 4px 16px rgba(0,0,0,.25);opacity:0;pointer-events:none;
transition:opacity .15s ease,transform .15s ease;z-index:30}
article .dfn-tip:hover::after,article .dfn-tip:focus::after{
opacity:1;transform:translate(-50%,0)}
article a[href^="http"]:not(.ext-link):not(:has(img))::after,
article a:has(img.inline-icon)::after,
article a[href*="uv-install"]:has(>code)::after{content:"";
display:inline-block;width:.8em;height:.8em;margin-left:2px;
vertical-align:-.08em;background:currentColor;
-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 4h6v6'/%3E%3Cpath d='M20 4 11 13'/%3E%3Cpath d='M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5'/%3E%3C/svg%3E") center/contain no-repeat;
mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M14 4h6v6'/%3E%3Cpath d='M20 4 11 13'/%3E%3Cpath d='M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5'/%3E%3C/svg%3E") center/contain no-repeat}
article code,article kbd,article samp{font-family:var(--font-code);
font-size:.92em;font-variant-ligatures:contextual}
article code{background:var(--inline-code-bg);
border:1px solid var(--inline-code-border);
border-radius:6px;padding:1px 6px;overflow-wrap:anywhere}
article a[href*="uv-install"] code{background:#303038;
border-color:#4b4b55;color:#34d399;font-weight:700}
.mermaid{background:var(--surface);border:1px solid var(--border);
border-radius:12px;padding:16px;margin:16px 0;overflow-x:auto;text-align:center}
.mermaid svg{max-width:100%;height:auto}
article pre{background:var(--code-bg);border:1px solid var(--border);
border-radius:12px;padding:16px 18px;overflow-x:auto;margin:0 0 18px;
font-family:var(--font-code);font-size:13.5px;line-height:1.7;
tab-size:4;box-shadow:var(--shadow)}
.code-block{border:1px solid var(--cb-border);border-radius:12px;
overflow:hidden;margin:0 0 18px;box-shadow:var(--shadow);
background:var(--cb-bg);color:var(--cb-text)}
.code-head{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;
padding:7px 10px 7px 14px;background:var(--cb-head);
border-bottom:1px solid var(--cb-border)}
.code-lang{font-family:var(--font-code);font-size:12.5px;color:var(--cb-muted);
text-transform:lowercase;text-align:center}
.code-actions{justify-self:end;display:inline-flex;gap:4px}
.code-copy{font:inherit;font-size:12.5px;color:var(--cb-muted);
background:none;border:1px solid transparent;border-radius:7px;
padding:3px 10px;cursor:pointer}
.code-copy:hover{color:var(--cb-hover-text);border-color:var(--cb-ctl-border);background:var(--cb-ctl-hover)}
.code-block pre{border:none;border-radius:0;margin:0;
box-shadow:none;background:var(--cb-bg);color:var(--cb-text);padding:16px 18px;
overflow-x:auto;font-family:var(--font-code);font-size:13.5px;
line-height:1.7;tab-size:4}
pre,code,kbd,samp{font-family:var(--font-code)}
.code-output{font-family:var(--font-code);font-size:13.5px;
line-height:1.7;tab-size:4;white-space:pre-wrap}
.code-block pre code,article pre code{background:none;border:none;padding:0;
font-family:var(--font-code);font-size:inherit;line-height:inherit;
overflow-wrap:normal;white-space:pre}
.term-block{position:relative}
.code-line{display:block;min-height:1.7em}
.code-line.reveal{opacity:0;transform:translateY(3px)}
.code-line.reveal.shown{opacity:1;transform:none;transition:opacity .25s ease,transform .25s ease}
@media (prefers-reduced-motion: reduce){.code-line.reveal{opacity:1;transform:none;transition:none}}
.term-tabs{display:inline-flex;gap:2px;background:var(--cb-bg);border:1px solid var(--cb-border);
border-radius:8px;padding:2px;justify-self:center}
.term-tab{font:inherit;font-family:var(--font-code);font-size:12px;color:var(--cb-muted);
background:none;border:none;border-radius:6px;padding:2px 12px;cursor:pointer}
.term-tab.active{background:var(--cb-tab-active);color:var(--cb-tab-active-text);box-shadow:0 1px 3px rgba(0,0,0,.18)}

.term-dots{display:inline-flex;gap:6px}
.term-dots i{width:11px;height:11px;border-radius:50%;background:#ff5f57}
.term-dots i:nth-child(2){background:#febc2e}
.term-dots i:nth-child(3){background:#28c840}

.code-block .term-pre{line-height:1.35;padding-top:10px;padding-bottom:10px}
.term-line{display:block;min-height:1.35em;white-space:pre-wrap;word-break:break-all}
.term-line[data-kind="cmd"]{color:var(--cb-text)}
.term-out{color:var(--cb-muted)}
.term-progress-row{display:flex;align-items:center;gap:10px}
.term-progress{flex:none;width:60%;height:14px;border:1px solid var(--cb-ctl-border);
border-radius:3px;overflow:hidden;background:var(--cb-progress)}
.term-bar{display:block;height:100%;width:0;background:var(--cb-bar);
-webkit-mask:repeating-linear-gradient(90deg,#000 0 10px,transparent 10px 12px);
mask:repeating-linear-gradient(90deg,#000 0 10px,transparent 10px 12px)}
.term-pct{min-width:3.2em;text-align:right;color:var(--cb-muted)}
.term-fast{position:absolute;right:10px;top:64px;z-index:2;font:inherit;
font-size:12.5px;color:var(--cb-muted);background:var(--cb-ctl);
border:1px solid var(--cb-ctl-border);border-radius:7px;padding:2px 10px;cursor:pointer}
.term-fast:hover{color:var(--cb-hover-text);background:var(--cb-ctl-hover)}
.term-fast.done{top:auto;bottom:8px}
.term-caret::after{content:"▋";color:var(--cb-muted);animation:term-blink 1s steps(1) infinite}
@keyframes term-blink{50%{opacity:0}}
pre .tok-k,pre .tok-kc,pre .tok-kd,
pre .tok-kn,pre .tok-kp,pre .tok-kr,
pre .tok-kt,pre .tok-o,pre .tok-ow
{color:var(--tok-k)}
pre .tok-s,pre .tok-s1,pre .tok-s2,
pre .tok-sa,pre .tok-sb,pre .tok-sc,
pre .tok-sd,pre .tok-se,pre .tok-sh,
pre .tok-si,pre .tok-sr,pre .tok-ss,
pre .tok-sx{color:var(--tok-s)}
pre .tok-c,pre .tok-c1,pre .tok-cm,
pre .tok-cp,pre .tok-cs,pre .tok-ch
{color:var(--tok-c);font-style:italic}
pre .tok-m,pre .tok-mi,pre .tok-mf,
pre .tok-mh,pre .tok-mo,pre .tok-mb
{color:var(--tok-n)}
pre .tok-nf,pre .tok-nc,pre .tok-fm
{color:var(--tok-f)}
pre .tok-nd,pre .tok-na{color:var(--tok-d)}
pre .tok-nb,pre .tok-bp,pre .tok-nn,
pre .tok-no{color:var(--tok-b)}
pre .tok-nt{color:var(--tok-t)}
pre .tok-nv,pre .tok-vi,pre .tok-vg,
pre .tok-vc{color:var(--tok-d)}
pre .tok-gp{color:var(--tok-b);font-weight:700}
pre .tok-go{color:var(--tok-c)}
pre .tok-err{color:inherit;background:none}
.req-badge{display:inline-block;vertical-align:2px;margin:0 2px;
padding:0 7px;border-radius:999px;font-size:11.5px;font-weight:700;
line-height:1.7;color:var(--req-fg);background:var(--req-bg);
border:1px solid var(--req-border);white-space:nowrap}
.table-wrap{overflow-x:auto;margin:0 0 18px;border:1px solid var(--border);
border-radius:12px;box-shadow:var(--shadow)}
article table{border-collapse:collapse;font-size:13.5px;line-height:1.6;
width:max-content;min-width:100%}
article th,article td{padding:9px 14px;text-align:left;vertical-align:top;
border-bottom:1px solid var(--border)}
article th{background:var(--surface-2);font-weight:700;white-space:nowrap}
article td:not(:last-child){white-space:nowrap;min-width:6em}
article td:last-child{min-width:250px;max-width:560px;
overflow-wrap:anywhere}
article td:only-child{min-width:0;max-width:none;white-space:normal}
article tbody tr:nth-child(even){background:var(--surface)}
article tbody tr:last-child td{border-bottom:none}
article blockquote{margin:0 0 18px;padding:12px 18px;color:var(--muted);
background:color-mix(in srgb,var(--accent) 10%,var(--bg));
border-left:3px solid var(--accent);border-radius:10px}
article blockquote p:last-child{margin-bottom:0}
article blockquote.quote-warn{padding:16px 20px;color:var(--text);
background:color-mix(in srgb,var(--strong) 10%,var(--bg));
border-left:3px solid var(--strong);border-radius:12px}
.content-tabs{margin:0 0 18px}
.content-tab-bar{display:flex;flex-wrap:wrap;gap:2px;
border-bottom:1px solid var(--border)}
.content-tab{font:inherit;font-size:14.5px;font-weight:600;
color:var(--muted);background:none;border:none;cursor:pointer;
padding:8px 14px;margin-bottom:-1px;
border-bottom:2px solid transparent}
.content-tab:hover{color:var(--text)}
.content-tab.active{color:var(--accent);
border-bottom-color:var(--accent)}
.content-tab:focus-visible{outline:2px solid var(--accent);
outline-offset:-2px}
.content-tab-panel{padding-top:14px}
.content-tab-panel[hidden]{display:none}
.content-tab-panel>*:last-child{margin-bottom:0}
article blockquote .content-tabs{margin-bottom:6px}
article li>.content-tabs{margin:8px 0 10px}
article img{max-width:100%;height:auto;border-radius:10px;
border:1px solid var(--border);display:block;margin:0 auto;cursor:zoom-in}
article img.inline-icon{display:inline-block;height:1.45em;width:auto;
vertical-align:-0.38em;border:none;border-radius:5px;margin:0 1px;
cursor:pointer}
.img-lightbox{position:fixed;inset:0;z-index:200;display:none;
align-items:center;justify-content:center;background:rgba(0,0,0,.82);
cursor:zoom-out;padding:24px}
.img-lightbox.open{display:flex}
.img-lightbox img{max-width:96vw;max-height:92vh;width:auto;height:auto;
border-radius:10px}
.doc-figure{display:block;text-align:center;margin:0 0 18px}
.annot-img-light,.annot-img-dark{border:none}
.annot-img-dark{display:none}
:root[data-theme="dark"] .annot-img-light{display:none}
:root[data-theme="dark"] .annot-img-dark{display:block}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .annot-img-light{display:none}
:root:not([data-theme="light"]) .annot-img-dark{display:block}}
.fig-caption{display:block;text-align:center;color:var(--muted);
font-size:12.5px;margin-top:8px;line-height:1.5}
.annot-card{margin:0 0 18px;background:var(--surface);
border:1px solid var(--border);border-radius:14px;overflow:hidden;
box-shadow:0 8px 24px rgba(0,0,0,.08)}
.annot-head{display:flex;align-items:center;gap:8px;
padding:10px 14px;background:var(--code-bg);
border-bottom:1px solid var(--border)}
.annot-dot{width:12px;height:12px;border-radius:50%;flex:none}
.annot-name{margin-left:auto;font-size:12px;color:var(--muted);
text-align:right}
.annot-body{padding:16px 18px 4px}
.annot-body .code-annot{margin:0 0 14px!important}
.annot-body .code-annot>div:first-child{border:none!important;
background:transparent!important;padding:2px 0!important}
.annot-legend>div{padding:5px 10px;
border:1px solid var(--border);border-radius:10px;
background:var(--code-bg)}
.annot-body .code-annot b{border:1.5px dashed currentColor;
border-radius:999px;padding:0 9px;white-space:nowrap}
article hr{border:none;border-top:1px solid var(--border);margin:32px 0}
article details{border:1px solid var(--border);border-radius:12px;
padding:12px 18px;margin:0 0 16px;background:var(--surface);
box-shadow:var(--shadow);overflow-anchor:none}
.side-nav,.toc,article{overflow-anchor:none}
article summary{cursor:pointer;font-weight:600}
article details[open] summary{margin-bottom:10px}
article details.fold-quote{border:none;
border-left:3px solid var(--accent);border-radius:12px;
padding:16px 20px;background:color-mix(in srgb,var(--accent) 10%,var(--bg));
box-shadow:none}
article details.fold-quote summary{display:flex;align-items:center;gap:10px;
color:var(--accent);font-size:15px;list-style:none}
article details.fold-quote summary::-webkit-details-marker{display:none}
article details.fold-quote summary::before{content:"";flex:none;width:18px;
height:18px;background:var(--accent);
-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48'/%3E%3C/svg%3E") center/contain no-repeat;
mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48'/%3E%3C/svg%3E") center/contain no-repeat}
article details.fold-quote summary::after{content:"";margin-left:auto;flex:none;
width:9px;height:9px;border-right:2px solid var(--text);
border-bottom:2px solid var(--text);transform:rotate(45deg);
transition:transform .2s}
article details.fold-quote[open] summary{margin-bottom:14px}
article details.fold-quote[open] summary::after{transform:rotate(225deg)}
article details.fold-quote p{margin:0 0 12px}
article details.fold-quote p:last-child{margin-bottom:0}
article details.fold-list summary{display:flex;align-items:center;gap:10px;
list-style:none}
article details.fold-list summary::-webkit-details-marker{display:none}
article details.fold-list summary::after{content:"";margin-left:auto;flex:none;
width:9px;height:9px;border-right:2px solid var(--text);
border-bottom:2px solid var(--text);transform:rotate(45deg);
transition:transform .2s}
article details.fold-list[open] summary::after{transform:rotate(225deg)}
article details.fold-list ul{margin:0}
article details.fold-list .fold-count{color:var(--muted);font-size:12px;font-weight:500}
article details.index-group{margin:0 0 18px;border:none;background:none;box-shadow:none;padding:0}
article details.index-group>summary{font-size:22px;font-weight:700;
padding:6px 0 12px;border-bottom:1px solid var(--border);margin-bottom:14px}
article details.index-group>summary .fold-count{font-size:13px}
@media (max-width:640px){article details.index-group>summary{
font-size:19px;flex-wrap:wrap}}
details.annot-fold{margin:0 0 16px;text-align:left}
.annot-legend{display:grid;gap:8px}
.task-done{color:var(--muted);list-style:none;margin-left:-22px}
.task-open{list-style:none;margin-left:-22px}
.check{font-size:14px;margin-right:2px}
.pager{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:52px;
padding-top:22px;border-top:1px solid var(--border);font-size:13.5px}
.pager a{display:block;padding:14px 16px;border:1px solid var(--border);
border-radius:12px;background:var(--surface);box-shadow:var(--shadow);
color:var(--text);line-height:1.55}
.pager a:hover{border-color:var(--muted);text-decoration:none}
.pager a:last-child{text-align:right}
.pager span[data-i18n]{color:var(--muted);font-size:12px}
.crumb{font-size:12.5px;color:var(--muted);margin:0 0 18px;word-break:break-all}
@media (max-width:1380px){.layout{grid-template-columns:264px minmax(0,800px)}
.toc{display:none}}
@media (max-width:900px){.layout{grid-template-columns:minmax(0,800px);
padding:28px 18px 56px}.toc{display:none}
.menu-toggle{display:inline-block}
.side-nav{position:fixed;top:0;left:0;z-index:30;width:min(320px,86vw);
height:100dvh;background:var(--bg);border-right:1px solid var(--border);
padding:20px 16px 32px;transform:translateX(-105%);
transition:transform .22s ease;box-shadow:8px 0 32px rgba(0,0,0,.16)}
body.nav-open .side-nav{transform:none}
.nav-overlay{display:block;position:fixed;inset:0;z-index:20;
background:rgba(0,0,0,.42);opacity:0;pointer-events:none;
transition:opacity .22s ease}
body.nav-open .nav-overlay{opacity:1;pointer-events:auto}
.top-nav{gap:11px;font-size:12.5px}.top-nav a:nth-child(3){display:none}
article table{min-width:620px}}
.reading-progress{position:fixed;top:0;left:0;height:3px;width:0;z-index:40;
background:var(--accent);transition:width .1s linear}
.code-actions{display:flex;gap:4px}
.code-run{font:inherit;font-size:12.5px;color:var(--accent);background:none;
border:1px solid transparent;border-radius:7px;padding:3px 10px;cursor:pointer}
.code-run:hover{border-color:var(--border);background:var(--surface)}
.code-run:disabled{color:var(--muted);cursor:wait}
.code-output{border-top:1px dashed var(--border);border-radius:0;
margin:0;background:var(--surface);font-size:13.5px;line-height:1.7;
white-space:pre-wrap;
overflow-wrap:anywhere}
.code-output.error{color:#dc2626}
:root[data-theme="dark"] .code-output.error{color:#f87171}
@media (max-width:640px){
body{font-size:15px}
.site-header{flex-wrap:wrap;gap:8px 12px;padding:8px 14px;min-height:0}
.header-search{order:3;flex-basis:100%;max-width:none}
.top-nav{margin-left:0;overflow-x:auto;white-space:nowrap;max-width:100%;
padding-bottom:2px}
.brand-badge{display:none}
.layout{padding:22px 14px 48px}
article h1{font-size:24px}article h2{font-size:19px}
article pre{font-size:12.5px;padding:13px 14px}
.pager{grid-template-columns:1fr}
article table{min-width:540px}
.crumb{word-break:break-all}}

.side-head,.toc-head{display:flex;align-items:center;
justify-content:space-between;gap:8px}
.side-head h2,.toc-head h2{margin:2px 0 12px}
.rail-toggle{font:inherit;font-size:14px;line-height:1;color:var(--muted);
background:none;border:1px solid var(--border);border-radius:7px;
padding:3px 8px;cursor:pointer;flex:none;margin-bottom:10px}
.rail-toggle:hover{color:var(--text);background:var(--surface-2)}
.toc li{position:relative}
.toc-fold{position:absolute;left:6px;top:50%;width:18px;height:18px;
display:inline-flex;align-items:center;justify-content:center;
transform:translateY(-50%);transform-origin:center;
font:inherit;font-size:11px;line-height:1;color:var(--muted);
background:none;border:none;padding:0;cursor:pointer;
transition:transform .15s ease}
.toc li.folded .toc-fold{transform:translateY(-50%) rotate(-90deg)}
.toc li.toc-hidden{display:none}
html[data-nav-collapsed="1"] .layout{
grid-template-columns:38px minmax(0,960px) 292px}
html[data-toc-collapsed="1"] .layout{
grid-template-columns:300px minmax(0,960px) 38px}
html[data-nav-collapsed="1"][data-toc-collapsed="1"] .layout{
grid-template-columns:38px minmax(0,1080px) 38px}
html[data-nav-collapsed="1"] article,
html[data-toc-collapsed="1"] article{max-width:960px}
html[data-nav-collapsed="1"][data-toc-collapsed="1"] article{
max-width:1080px}
html[data-nav-collapsed="1"] .side-nav{overflow:hidden;
padding:2px 4px 24px}
html[data-nav-collapsed="1"] .side-nav h2,
html[data-nav-collapsed="1"] .side-nav details,
html[data-nav-collapsed="1"] .side-nav>a{display:none}
html[data-nav-collapsed="1"] .side-head{justify-content:center}
html[data-toc-collapsed="1"] .toc{overflow:hidden;padding-right:0}
html[data-toc-collapsed="1"] .toc h2,
html[data-toc-collapsed="1"] .toc ul{display:none}
html[data-toc-collapsed="1"] .toc-head{justify-content:center}
@media (max-width:1380px){
html[data-nav-collapsed="1"] .layout{
grid-template-columns:38px minmax(0,960px)}
html[data-toc-collapsed="1"] .layout{
grid-template-columns:264px minmax(0,800px)}
html[data-nav-collapsed="1"][data-toc-collapsed="1"] .layout{
grid-template-columns:38px minmax(0,960px)}
.toc{display:none}}
@media (max-width:900px){
html[data-nav-collapsed="1"] .layout,
html[data-toc-collapsed="1"] .layout,
html[data-nav-collapsed="1"][data-toc-collapsed="1"] .layout{
grid-template-columns:minmax(0,800px)}
html[data-nav-collapsed="1"] .side-nav{overflow-y:auto;
padding:20px 16px 32px}
html[data-nav-collapsed="1"] .side-nav h2,
html[data-nav-collapsed="1"] .side-nav details,
html[data-nav-collapsed="1"] .side-nav>a{display:block}
html[data-nav-collapsed="1"] .side-nav h2{display:block}
.side-nav .rail-toggle{display:none}}

/* --- Mobile/tablet polish: phone <=640, tablet 641-1024 --- */
html,body{overflow-x:clip}
.nav-burger{display:none;font:inherit;font-size:18px;line-height:1;
color:var(--text);background:var(--surface);
border:1px solid var(--border);border-radius:8px;padding:8px 12px;
cursor:pointer;min-width:44px;min-height:44px}
@media (min-width:641px) and (max-width:1024px){
.layout{grid-template-columns:240px minmax(0,1fr);gap:24px;
padding:28px 20px 64px}
.toc{display:none}
article{max-width:none}
html[data-nav-collapsed="1"] .layout{
grid-template-columns:38px minmax(0,1fr)}
html[data-toc-collapsed="1"] .layout{
grid-template-columns:240px minmax(0,1fr)}
html[data-nav-collapsed="1"][data-toc-collapsed="1"] .layout{
grid-template-columns:38px minmax(0,1fr)}
.side-nav{font-size:13px}
.top-nav{gap:12px;font-size:13px}
.header-search{max-width:280px}
article pre{font-size:13px}}
@media (max-width:900px){
body.nav-open{overflow:hidden}
.side-nav{width:min(320px,86vw);touch-action:pan-y}}
@media (max-width:640px){
body{font-size:15px;line-height:1.8}
.site-header{position:relative;flex-wrap:wrap;gap:8px 10px;
padding:8px 14px}
.brand-badge{display:none}
.nav-burger{display:inline-flex;align-items:center;
justify-content:center;margin-left:auto}
.header-search{order:3;flex-basis:100%;max-width:none;margin:0}
.top-nav{display:none;position:absolute;top:100%;right:10px;z-index:50;
flex-direction:column;align-items:stretch;gap:2px;min-width:200px;
margin-left:0;padding:8px;background:var(--bg);
border:1px solid var(--border);border-radius:12px;
box-shadow:0 12px 32px rgba(0,0,0,.18);white-space:normal;
overflow:visible}
body.menu-open .top-nav{display:flex}
.top-nav a,.top-nav button{display:flex;align-items:center;
min-height:44px;padding:8px 12px;border-radius:8px;font-size:14.5px}
.menu-toggle{min-height:44px;padding:8px 14px}
.layout{padding:20px 14px 48px}
article h1{font-size:23px;line-height:1.4}
article h2{font-size:19px;margin:32px 0 12px}
article h3{font-size:16px}
article pre{font-size:12.5px;line-height:1.65;padding:13px 14px;
overflow-x:auto;-webkit-overflow-scrolling:touch}
.code-head{padding:4px 6px 4px 14px}
.code-run,.code-copy{min-height:40px;padding:8px 14px;font-size:13.5px}
.table-wrap{-webkit-overflow-scrolling:touch}
article table{min-width:520px}
/* Touch height on nav rows only: the link inside a clickable
   summary must not get it, or as a flex item it stretches to
   40px with its text at the top while the arrow centers. */
.side-nav .nav-children a,.side-nav>a,.side-nav summary{
min-height:40px;display:flex;align-items:center}
.side-nav summary a{min-height:0;align-self:center}
.pager{grid-template-columns:1fr;gap:10px}
.crumb{word-break:break-all}}

.reading-meta{color:var(--muted);font-size:12.5px;margin:-12px 0 22px}
.check-item{list-style:none;margin-left:-22px}
.check-label{cursor:pointer;display:flex;gap:8px;align-items:baseline}
.check-box{appearance:none;-webkit-appearance:none;width:18px;height:18px;
flex:none;margin:0;transform:translateY(3px);display:inline-grid;
place-content:center;border:1.5px solid
color-mix(in srgb,var(--muted) 55%,transparent);border-radius:5px;
background:var(--surface-2);accent-color:#16a34a;cursor:pointer;
transition:background .15s ease,border-color .15s ease}
.check-box:hover{border-color:#16a34a}
.check-box:focus-visible{outline:2px solid
color-mix(in srgb,#16a34a 55%,transparent);outline-offset:2px}
.check-box:checked{background:#16a34a url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 12 12'%3E%3Cpath d='M2.5 6.8 4.9 9.2 9.5 3' fill='none' stroke='%23fff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/12px 12px no-repeat;border-color:#16a34a}
.check{color:var(--muted)}
.check-item.is-done{color:var(--muted)}
.check-item.is-done [data-check-label]{text-decoration:none}
.task-done .check{color:#16a34a}
.check-toolbar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;
margin:0 0 20px;padding:12px 14px;border:1px solid var(--border);
border-radius:12px;background:var(--surface);box-shadow:var(--shadow);
font-size:13px}
.check-toolbar button{font:inherit;font-size:13px;color:var(--text);
background:var(--surface-2);border:1px solid var(--border);
border-radius:8px;padding:7px 14px;cursor:pointer;min-height:40px}
.check-toolbar button:hover{border-color:var(--muted)}
.search-results{position:absolute;top:calc(100% + 8px);left:0;right:0;
z-index:60;max-height:min(70vh,560px);overflow:auto;padding:6px;
border:1px solid var(--border);border-radius:12px;background:var(--bg);
box-shadow:0 12px 32px rgba(0,0,0,.16)}
.search-hit{display:flex;flex-direction:column;gap:1px;padding:8px 10px;
border-radius:8px;color:var(--text)}
.search-hit:hover,.search-hit.is-active{background:var(--surface-2);
text-decoration:none;outline:1px solid var(--border)}
.search-hit-title{font-size:13.5px;font-weight:600}
.search-hit-meta{color:var(--muted);font-size:11.5px;overflow:hidden;
text-overflow:ellipsis;white-space:nowrap}
.search-empty,.search-count{margin:6px 10px;color:var(--muted);
font-size:12.5px}
.code-main{max-width:1280px;margin:0 auto;padding:24px 24px 56px}
.code-layout{display:grid;grid-template-columns:300px minmax(0,1fr);
gap:20px;align-items:start}
/* Code file list mirrors the docs .side-nav exactly: same sticky
   rail, group arrows, indent guide, active tint and scrollbar. */
.code-list{position:sticky;top:72px;align-self:start;
height:calc(100vh - 96px);overflow-y:auto;overscroll-behavior:contain;
font-size:13px;line-height:1.55;padding:2px 10px 24px 2px;
scrollbar-width:thin;scrollbar-gutter:stable;
border-right:1px solid var(--border)}
.code-list h2{font-size:11.5px;font-weight:700;color:var(--muted);
text-transform:uppercase;letter-spacing:.08em;margin:2px 0 12px}
.code-list details{margin:1px 0}
.code-list summary{cursor:pointer;list-style:none;padding:5px 8px;
border-radius:8px;font-family:var(--font-code);font-size:13px;
font-weight:600;line-height:1.55;color:var(--text);display:flex;
align-items:center;gap:6px;white-space:nowrap;overflow:hidden;
text-overflow:ellipsis}
.code-list summary::-webkit-details-marker{display:none}
.code-list summary::before{content:"›";color:var(--muted);font-size:15px;
line-height:1;transition:transform .15s ease;flex:none}
.code-list details[open]>summary::before{transform:rotate(90deg)}
.code-list summary:hover{background:var(--surface-2)}
.code-list summary .code-count{color:var(--muted);font-weight:400;
font-size:12px}
.code-list .nav-children{margin-left:13px;padding-left:9px;
border-left:1px solid var(--border)}
.code-file{display:block;width:100%;text-align:left;font:inherit;
font-family:var(--font-code);font-size:12.5px;color:var(--muted);
background:none;border:none;border-radius:8px;padding:4px 8px;
cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.code-file:hover{background:var(--surface-2);color:var(--text)}
.code-file.is-active{color:var(--accent);background:
color-mix(in srgb,var(--accent) 10%,transparent);font-weight:700}
.code-pane{min-width:0}
.code-pane-head{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;
margin:2px 0 12px}
.code-pane-head h1{font-size:20px;margin:0;font-family:var(--font-code);
word-break:break-all}
.code-pane-head .code-meta{color:var(--muted);font-size:12.5px}
.code-list-btn{display:none;font:inherit;font-size:13px;color:var(--text);
background:var(--surface);border:1px solid var(--border);
border-radius:9px;padding:8px 14px;cursor:pointer;margin-bottom:12px}
.code-scrim{display:none}
@media (max-width:900px){.code-layout{grid-template-columns:1fr}
.code-list-btn{display:inline-block}
.code-list{position:fixed;top:0;left:0;bottom:0;width:min(320px,86vw);
height:auto;max-height:none;z-index:60;background:var(--bg);
padding:20px 16px 32px;transform:translateX(-105%);
transition:transform .22s ease}
body.code-list-open .code-list{transform:none}
.code-scrim{display:block;position:fixed;inset:0;z-index:55;
background:rgba(0,0,0,.4);opacity:0;pointer-events:none;
transition:opacity .22s ease}
body.code-list-open .code-scrim{opacity:1;pointer-events:auto}
.code-main{padding:18px 14px 48px}.code-file{min-height:40px}}
/* Jupyter-style notebook cells in the code playground: code cells
   (In[n]: gutter, highlighted source) and output cells (Out[n]:,
   distinct surface + accent edge) are visually separate. */
.nb-toolbar{display:flex;align-items:center;gap:12px;margin:0 0 12px}
.nb-run-all{display:inline-flex;align-items:center;justify-content:center;
width:38px;height:28px;min-height:28px;padding:0 0 0 2px;
border-radius:999px;color:#fff;background:#16a34a;
border:1px solid #15803d;box-shadow:0 1px 3px rgba(22,163,74,.4);
cursor:pointer;transition:background .15s ease,transform .1s ease,
box-shadow .15s ease}
.nb-run-all:hover{background:#15803d;border-color:#166534;
box-shadow:0 2px 6px rgba(22,163,74,.45)}
.nb-run-all:active{transform:scale(.94)}
.nb-run-all:focus-visible{outline:2px solid #16a34a;outline-offset:2px}
.nb-run-all:disabled{background:var(--muted);border-color:var(--muted);
box-shadow:none;cursor:wait}
.nb-cells{color:var(--muted);font-size:12.5px}
.notebook{display:flex;flex-direction:column;gap:14px}
.nb-cell{margin:0}
.nb-cell.code-block{background:transparent;border:none;box-shadow:none;
overflow:visible}
.nb-row{display:grid;grid-template-columns:92px minmax(0,1fr);gap:10px}
.nb-gutter{display:flex;flex-direction:column;align-items:flex-end;
gap:6px;padding-top:14px;text-align:right}
.nb-in-label,.nb-out-label{font-family:var(--font-code);font-size:12.5px;
line-height:1.5;white-space:nowrap}
.nb-in-label{color:#303f9f;font-weight:600}
.nb-out-label{color:#d84315;font-weight:600}
:root[data-theme="dark"] .nb-in-label{color:#8ab4f8}
:root[data-theme="dark"] .nb-out-label{color:#ffab91}
.nb-gutter .code-run{border:1px solid var(--border);border-radius:7px;
padding:3px 10px;background:var(--surface)}
.nb-code{position:relative;border:1px solid var(--border);
border-radius:10px;overflow:hidden;background:var(--code-bg);
box-shadow:var(--shadow)}
.nb-code pre{border:none;border-radius:0;margin:0;box-shadow:none;
background:var(--code-bg);padding:14px 16px;overflow-x:auto;
font-family:var(--font-code);font-size:13.5px;line-height:1.7;tab-size:4}
.nb-copy{position:absolute;top:6px;right:6px;z-index:2;
background:var(--surface);border:1px solid var(--border)}
.nb-out{margin-top:6px}
.nb-out .nb-gutter{padding-top:10px}
.nb-out .code-output{border:1px solid var(--border);
border-left:3px solid #d84315;border-radius:10px;background:var(--surface);
padding:10px 16px;margin:0;overflow-x:auto;min-height:0}
:root[data-theme="dark"] .nb-out .code-output{border-left-color:#ffab91}
.nb-md{display:grid;grid-template-columns:92px minmax(0,1fr);gap:10px}
.nb-md-body{border-left:3px solid var(--border);padding:4px 0 4px 14px;
color:var(--muted);font-size:14px;line-height:1.7}
@media (max-width:640px){
.nb-row,.nb-md{grid-template-columns:64px minmax(0,1fr);gap:6px}
.nb-in-label,.nb-out-label{font-size:11px}
.nb-gutter .code-run{padding:6px 8px;min-height:36px}
.nb-code pre{font-size:12.5px;padding:12px}}
.ext-link{display:inline-block;vertical-align:-.08em;margin-left:2px;
color:var(--link)}
.ext-link:hover{color:var(--link)}
.ext-link svg{display:block;width:.8em;height:.8em}
/* TOC polish: stage hierarchy, one-line titles, clear active. */
.toc{font-size:13px;line-height:1.45}
.toc ul{border-left:none}
.toc li{margin:1px 0}
.toc a{display:block;white-space:nowrap;overflow:hidden;
text-overflow:ellipsis;padding:5px 10px 5px 28px;margin-left:0;
border-left:2px solid var(--border);border-radius:0 8px 8px 0}
.toc .lvl2{margin-top:10px}
.toc .lvl2:first-child{margin-top:0}
.toc .lvl2>a{font-weight:700;color:var(--text);font-size:13.5px;
border-left-color:transparent}
/* Every row reserves arrow width, folded or not, so same-level
   text aligns on one line (no-children rows keep empty space). */
.toc .lvl3>a{padding-left:44px;font-size:12.5px}
.toc .lvl4>a{padding-left:58px;font-size:12px}
.toc .lvl5>a{padding-left:72px;font-size:12px}
.toc-fold{border-radius:5px}
.toc .lvl3>.toc-fold{left:22px}
.toc .lvl4>.toc-fold{left:36px}
.toc .lvl5>.toc-fold{left:50px}
.toc-fold:hover{background:var(--surface-2);color:var(--text)}
.toc a:hover{background:var(--surface-2)}
.toc a.active{color:var(--accent);font-weight:700;
border-left-color:var(--accent);
background:color-mix(in srgb,var(--accent) 10%,transparent)}
/* Notebook polish: Jupyter/VS Code-like cells.  The run-button
   rules below must outrank the earlier .nb-gutter .code-run base
   rule, otherwise its pale surface background wins over the green
   and the white play glyph is nearly invisible. */
.notebook{gap:18px}
.nb-row,.nb-md{grid-template-columns:76px minmax(0,1fr);gap:12px}
.nb-gutter{padding-top:13px;gap:7px}
.nb-in-label,.nb-out-label{font-size:11.5px;font-weight:500;
line-height:1.6;letter-spacing:-.02em;opacity:.9;
font-variant-numeric:tabular-nums}
.nb-in-label{color:#4f5fb8}
.nb-out-label{color:#c2512f}
:root[data-theme="dark"] .nb-in-label{color:#8ab4f8}
:root[data-theme="dark"] .nb-out-label{color:#ffab91}
.nb-code{border-radius:8px;box-shadow:none;
border-color:color-mix(in srgb,var(--border) 80%,transparent);
transition:border-color .15s ease,box-shadow .15s ease}
.nb-cell:hover .nb-code,.nb-cell:focus-within .nb-code{
border-color:var(--muted);
box-shadow:inset 3px 0 0 var(--accent),0 1px 6px rgba(0,0,0,.06)}
.nb-code pre{padding:12px 16px}
.nb-gutter .code-run,.code-actions .code-run{display:inline-flex;
align-items:center;justify-content:center;width:28px;height:28px;
min-height:28px;padding:0 0 0 2px;border-radius:50%;font-size:11px;
line-height:1;color:#fff;background:#16a34a;border:1px solid #15803d;
box-shadow:0 1px 3px rgba(22,163,74,.4);cursor:pointer;
transition:background .15s ease,transform .1s ease,box-shadow .15s ease}
.nb-gutter .code-run:hover,.code-actions .code-run:hover{
background:#15803d;border-color:#166534;color:#fff;
box-shadow:0 2px 6px rgba(22,163,74,.45)}
.nb-gutter .code-run:active,.code-actions .code-run:active{
transform:scale(.94)}
.nb-gutter .code-run:focus-visible,.code-actions .code-run:focus-visible{
outline:2px solid #16a34a;outline-offset:2px}
.nb-gutter .code-run:disabled,.code-actions .code-run:disabled{
background:var(--muted);border-color:var(--muted);color:#fff;
box-shadow:none;cursor:wait}
.code-actions{align-items:center}
.code-actions .code-run{width:26px;height:26px;min-height:26px}
/* Output reads as terminal output, not code: smaller, dark grey. */
.code-block .code-output,.nb-out .code-output{font-size:12.5px;
line-height:1.6;color:#3f3f46;padding:10px 16px}
:root[data-theme="dark"] .code-block .code-output,
:root[data-theme="dark"] .nb-out .code-output{color:#d4d4d8}
.code-block .code-output.error{color:#dc2626}
:root[data-theme="dark"] .code-block .code-output.error{color:#f87171}
.nb-out{margin-top:6px}
.nb-out .nb-gutter{padding-top:9px}
.nb-out .code-output{border:none;
border-left:2px solid color-mix(in srgb,#d84315 65%,transparent);
border-radius:0 8px 8px 0;
background:color-mix(in srgb,var(--surface-2) 55%,transparent);
padding:8px 14px}
:root[data-theme="dark"] .nb-out .code-output{
border-left-color:color-mix(in srgb,#ffab91 65%,transparent)}
.nb-md-body{border-left:none;padding:2px 0}
.nb-copy{opacity:0;transition:opacity .15s ease}
.nb-cell:hover .nb-copy,.nb-cell:focus-within .nb-copy{opacity:1}
@media (max-width:640px){
.nb-row,.nb-md{grid-template-columns:60px minmax(0,1fr);gap:8px}
.nb-in-label,.nb-out-label{font-size:10.5px}
.nb-gutter .code-run{width:32px;height:32px;min-height:32px}}
.code-doc-links{display:inline-flex;gap:8px;margin-left:auto}
.code-doc-links a{font-size:12.5px;font-weight:600;color:var(--text);
border:1px solid var(--border);border-radius:8px;padding:5px 12px;
background:var(--surface);text-decoration:none}
.code-doc-links a:hover{border-color:var(--muted);background:var(--surface-2)}
/* Collapsible code file list (desktop); state in localStorage. */
.code-list-head{display:flex;align-items:center;justify-content:space-between}
.code-list-head h2{margin:2px 0 12px}
.code-collapse-btn,.code-expand-btn{font:inherit;font-size:14px;
color:var(--muted);background:var(--surface);border:1px solid var(--border);
border-radius:8px;width:28px;height:28px;cursor:pointer;line-height:1}
.code-collapse-btn:hover,.code-expand-btn:hover{color:var(--text);
border-color:var(--muted)}
.code-expand-btn{display:none;margin-bottom:12px}
@media (min-width:901px){
body.code-list-collapsed .code-layout{grid-template-columns:minmax(0,1fr)}
body.code-list-collapsed .code-list{display:none}
body.code-list-collapsed .code-expand-btn{display:inline-block}}
@media (max-width:900px){.code-collapse-btn{display:none}}
.check-export{flex-basis:100%;width:100%;font-family:var(--font-code);
font-size:12.5px;line-height:1.6;color:var(--text);
background:var(--code-bg);border:1px solid var(--border);
border-radius:8px;padding:10px 12px}
/* Phone pass (<=640px), appended last so it wins over the desktop
   rules above. Long bare-URL link text (80+ in the generated docs)
   and long path tokens wrap instead of being clipped by
   overflow-x:clip; hover-only copy buttons stay visible on touch;
   terminal/content tabs and checklist rows get real tap targets;
   tables only scroll as wide as their content actually is. */
article a{overflow-wrap:anywhere}
article h1,article h2,article h3,article h4,article h5,article h6,
article p,article li,article blockquote,article summary{
overflow-wrap:break-word}
.annot-legend>div>span:last-child{min-width:0;overflow-wrap:anywhere}
@media (max-width:640px){
input,select,textarea{font-size:16px}
article details{padding:10px 14px}
article details.fold-quote{padding:12px 14px}
article summary{padding:8px 0}
article blockquote{padding:10px 14px}
article blockquote.quote-warn{padding:12px 14px}
article ul,article ol{padding-left:22px}
.content-tab{min-height:44px;padding:10px 12px}
.code-head{grid-template-columns:auto minmax(0,1fr) auto}
.term-tab{min-height:36px;padding:6px 14px;font-size:13px}
.term-fast{min-height:36px;padding:6px 12px;top:56px}
.term-fast.done{top:auto}
.annot-body{padding:12px 12px 2px}
.annot-body .code-annot>div:first-child{font-size:12.5px!important}
.annot-name{overflow-wrap:anywhere}
.mermaid{padding:10px}
.img-lightbox{padding:12px}
article table{min-width:100%}
article th,article td{padding:8px 10px}
article td:last-child{min-width:200px}
.check-label{padding:6px 0;align-items:flex-start}
.check-box{width:22px;height:22px;transform:translateY(2px)}
.check-toolbar button{min-height:44px}
.nb-copy{opacity:1;min-height:40px;padding:6px 12px}
.nb-run-all{width:44px;height:36px;min-height:36px}
.code-list-btn{min-height:44px}
.code-list summary{min-height:40px}
.code-doc-links a{display:inline-flex;align-items:center;
min-height:40px}
.pager a{padding:12px 14px;overflow-wrap:anywhere}
.side-nav{padding-bottom:calc(32px + env(safe-area-inset-bottom))}}

/* Gradient arrow cursor (user request). */
body{cursor:url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20width%3D%2228%22%20height%3D%2228%22%20viewBox%3D%220%200%2024%2024%22%3E%3Cdefs%3E%3ClinearGradient%20id%3D%22g%22%20x1%3D%220%22%20y1%3D%220%22%20x2%3D%221%22%20y2%3D%221%22%3E%3Cstop%20offset%3D%220%22%20stop-color%3D%22%233b82f6%22%2F%3E%3Cstop%20offset%3D%221%22%20stop-color%3D%22%23000%22%2F%3E%3C%2FlinearGradient%3E%3C%2Fdefs%3E%3Cpath%20fill%3D%22url%28%23g%29%22%20stroke%3D%22%23fff%22%20stroke-width%3D%221.4%22%20d%3D%22M5%203l14%208-6.2%201.6L16%2019l-2.8%201.4-3.1-6.2L5%2018z%22%2F%3E%3C%2Fsvg%3E") 5 3,auto}
a,button,summary,label,[role="button"],input[type="checkbox"]{cursor:url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20width%3D%2228%22%20height%3D%2228%22%20viewBox%3D%220%200%2024%2024%22%3E%3Cdefs%3E%3ClinearGradient%20id%3D%22g%22%20x1%3D%220%22%20y1%3D%220%22%20x2%3D%221%22%20y2%3D%221%22%3E%3Cstop%20offset%3D%220%22%20stop-color%3D%22%233b82f6%22%2F%3E%3Cstop%20offset%3D%221%22%20stop-color%3D%22%23000%22%2F%3E%3C%2FlinearGradient%3E%3C%2Fdefs%3E%3Cpath%20fill%3D%22url%28%23g%29%22%20stroke%3D%22%23fff%22%20stroke-width%3D%221.3%22%20stroke-linejoin%3D%22round%22%20d%3D%22M9%2011V4.5a1.8%201.8%200%200%201%203.6%200V10l.4.1V6a1.7%201.7%200%200%201%203.4%200v4.2l.4.1V7a1.6%201.6%200%200%201%203.2%200v7.5c0%203.6-2.9%206.5-6.5%206.5h-1.2c-2%200-3.9-.9-5.1-2.5L4%2014.8c-.6-.8-.5-1.9.3-2.5.7-.6%201.8-.5%202.4.2L9%2014.5z%22%2F%3E%3C%2Fsvg%3E") 11 3,pointer}
input,textarea,[contenteditable],pre,code{cursor:text}
"""

_DOC_JS = """
(function(){
var STR=__STRINGS__;
var lang=document.body.dataset.pageLang==='en'?'en':
  (localStorage.getItem('workbench-lang')==='en'?'en':'zh');
var storedLang=localStorage.getItem('workbench-lang');
if(document.body.dataset.twin&&storedLang&&
   storedLang!==document.body.dataset.pageLang){
  location.replace(document.body.dataset.twin+location.hash);}
if(document.body.dataset.pageLang)localStorage.setItem('workbench-lang',lang);
function apply(){
  document.documentElement.lang=lang==='en'?'en':'zh-CN';
  document.querySelectorAll('[data-i18n]').forEach(function(el){
    var v=STR[lang][el.getAttribute('data-i18n')];if(v)el.textContent=v;});
  document.querySelectorAll('[data-i18n-tpl]').forEach(function(el){
    var v=STR[lang][el.getAttribute('data-i18n-tpl')];
    if(v)el.textContent=v.replace('{a}',el.dataset.a)
      .replace('{b}',el.dataset.b).replace('{c}',el.dataset.c||'');});
  document.querySelectorAll('[data-i18n-ph]').forEach(function(el){
    var v=STR[lang][el.getAttribute('data-i18n-ph')];if(v)el.placeholder=v;});
  document.querySelectorAll('[data-i18n-title]').forEach(function(el){
    var v=STR[lang][el.getAttribute('data-i18n-title')];
    if(v){el.title=v;el.setAttribute('aria-label',v);}});
  if(typeof railLabels==='function')railLabels();
  var lb=document.getElementById('lang-select');
  if(lb)lb.value=lang;
  var tb=document.getElementById('theme-toggle');
  var dark=document.documentElement.dataset.theme==='dark'||
    (!document.documentElement.dataset.theme&&
     matchMedia('(prefers-color-scheme: dark)').matches);
  if(tb)tb.querySelector('.theme-label').textContent=dark?STR[lang].light:STR[lang].dark;
}
var stored=localStorage.getItem('workbench-theme');
if(stored)document.documentElement.dataset.theme=stored;
document.getElementById('lang-select').onchange=function(){
  lang=this.value==='en'?'en':'zh';
  localStorage.setItem('workbench-lang',lang);apply();
  document.dispatchEvent(new Event('workbench-lang'));
  var twin=document.body.dataset.twin;
  if(twin&&lang!==document.body.dataset.pageLang)
    location.href=twin+location.hash;};
document.getElementById('theme-toggle').onclick=function(){
  var dark=document.documentElement.dataset.theme==='dark'||
    (!document.documentElement.dataset.theme&&
     matchMedia('(prefers-color-scheme: dark)').matches);
  var next=dark?'light':'dark';
  document.documentElement.dataset.theme=next;
  localStorage.setItem('workbench-theme',next);apply();};
var menuBtn=document.getElementById('menu-toggle');
if(menuBtn)menuBtn.onclick=function(){
  document.body.classList.toggle('nav-open');};
var overlay=document.getElementById('nav-overlay');
if(overlay)overlay.onclick=function(){
  document.body.classList.remove('nav-open');};
document.querySelectorAll('.side-nav a').forEach(function(a){
  a.addEventListener('click',function(){
    document.body.classList.remove('nav-open');});});
document.addEventListener('keydown',function(e){
  if(e.key==='Escape')document.body.classList.remove('nav-open');});
var lightbox=document.createElement('div');
lightbox.className='img-lightbox';
lightbox.innerHTML='<img alt="">';
document.body.appendChild(lightbox);
lightbox.onclick=function(){lightbox.classList.remove('open');};
document.querySelectorAll('article img:not(.inline-icon)').forEach(function(img){
  img.addEventListener('click',function(){
    lightbox.querySelector('img').src=img.currentSrc||img.src;
    lightbox.querySelector('img').alt=img.alt||'';
    lightbox.classList.add('open');});});
document.addEventListener('keydown',function(e){
  if(e.key==='Escape')lightbox.classList.remove('open');});
var active=document.querySelector('.side-nav a.active');
if(active&&innerWidth>900){var nav=document.getElementById('side-nav');
  if(nav)nav.scrollTop+=active.getBoundingClientRect().top-
    nav.getBoundingClientRect().top-nav.clientHeight/2;}
var tocLinks={};
document.querySelectorAll('.toc a[href^="#"]').forEach(function(a){
  tocLinks[decodeURIComponent(a.getAttribute('href').slice(1))]=a;});
var tocHeadings=Object.keys(tocLinks).map(function(id){
  return document.getElementById(id);}).filter(Boolean);
function setTocActive(id){
  Object.values(tocLinks).forEach(function(a){
    a.classList.remove('active');a.removeAttribute('aria-current');});
  var link=tocLinks[id];if(!link)return;
  link.classList.add('active');link.setAttribute('aria-current','true');
  if(window.__workbenchTocExpand)window.__workbenchTocExpand(id);
  var toc=document.getElementById('toc');
  if(toc){var lr=link.getBoundingClientRect();
    var tr=toc.getBoundingClientRect();
    if(lr.top<tr.top+40||lr.bottom>tr.bottom-40)
      toc.scrollTop+=lr.top-tr.top-toc.clientHeight/2;}
}
// Clicking a TOC entry selects it immediately (the last section
// may be too short to ever enter the scrollspy band).
Object.keys(tocLinks).forEach(function(id){
  tocLinks[id].addEventListener('click',function(){
    tocLockUntil=Date.now()+900;setTocActive(id);});});
if(tocHeadings.length&&'IntersectionObserver' in window){
  var tocObserver=new IntersectionObserver(function(entries){
    entries.forEach(function(entry){
      if(entry.isIntersecting&&Date.now()>=tocLockUntil)
        setTocActive(entry.target.id);
    });},{rootMargin:'-76px 0px -70% 0px'});
  tocHeadings.forEach(function(h){tocObserver.observe(h);});
}
// Scroll fallback: nearest heading above the fold wins, and at
// page bottom the last heading is selected even if its section
// is shorter than the viewport (e.g. 架构「刻意的边界」).
var tocTick=false,tocLockUntil=0;
function tocScrollspy(){
  tocTick=false;if(!tocHeadings.length||Date.now()<tocLockUntil)return;
  var doc=document.documentElement;
  if(window.scrollY+innerHeight>=doc.scrollHeight-4){
    setTocActive(tocHeadings[tocHeadings.length-1].id);return;}
  var current=null;
  tocHeadings.forEach(function(h){
    if(h.getBoundingClientRect().top<=120)current=h;});
  if(current)setTocActive(current.id);
}
addEventListener('scroll',function(){
  if(!tocTick){tocTick=true;requestAnimationFrame(tocScrollspy);}
},{passive:true});
tocScrollspy();
// Expanding an answer must not move the page or the sticky side nav:
// scroll anchoring can shift scrollY when content below grows, which
// drags the sticky nav with it. Pin both positions across the toggle.
document.querySelectorAll('article details').forEach(function(d){
  var summary=d.querySelector(':scope > summary');
  if(!summary)return;
  summary.addEventListener('click',function(){
    var y=window.scrollY;
    var nav=document.getElementById('side-nav');
    var navTop=nav?nav.scrollTop:0;
    requestAnimationFrame(function(){
      if(window.scrollY!==y)window.scrollTo(window.scrollX,y);
      if(nav&&nav.scrollTop!==navTop)nav.scrollTop=navTop;
    });
  });
});
document.querySelectorAll('[data-term]').forEach(function(term){
  var lines=[].slice.call(term.querySelectorAll('.term-line'));
  var btn=term.querySelector('.term-fast');
  var timers=[],raf=0,done=false;
  function clearAll(){timers.forEach(clearTimeout);timers=[];cancelAnimationFrame(raf);}
  function finish(){
    clearAll();done=true;
    lines.forEach(function(ln){
      ln.style.visibility='visible';ln.classList.remove('term-caret');
      if(ln.dataset.kind==='cmd')ln.textContent=ln.dataset.text;
      if(ln.dataset.kind==='progress'){
        ln.querySelector('.term-bar').style.width='100%';
        ln.querySelector('.term-pct').textContent='100%';}
    });
    if(btn){btn.classList.add('done');
    btn.innerHTML='restart <span aria-hidden="true">↻</span>';
    btn.setAttribute('aria-label','restart');}
  }
  function play(){
    clearAll();done=false;
    if(btn){btn.classList.remove('done');
    btn.innerHTML='fast <span aria-hidden="true">→</span>';
    btn.setAttribute('aria-label','fast');}
    lines.forEach(function(ln){
      ln.style.visibility='hidden';ln.classList.remove('term-caret');
      if(ln.dataset.kind==='cmd')ln.textContent='';
      if(ln.dataset.kind==='progress'){
        ln.querySelector('.term-bar').style.width='0';
        ln.querySelector('.term-pct').textContent='0%';}
    });
    var delay=150;
    lines.forEach(function(ln){
      if(ln.dataset.kind==='cmd'){
        var text=ln.dataset.text;
        timers.push(setTimeout(function(){
          ln.style.visibility='visible';ln.classList.add('term-caret');
          var i=0;
          (function type(){
            if(done)return;
            ln.textContent=text.slice(0,++i);
            if(i<text.length)timers.push(setTimeout(type,24));
            else ln.classList.remove('term-caret');
          })();
        },delay));
        delay+=text.length*24+260;
      }else if(ln.dataset.kind==='progress'){
        timers.push(setTimeout(function(){
          if(done)return;
          ln.style.visibility='visible';
          var bar=ln.querySelector('.term-bar'),pct=ln.querySelector('.term-pct');
          var start=performance.now();
          (function step(now){
            if(done)return;
            var p=Math.min(1,(now-start)/1100);
            bar.style.width=(p*100)+'%';
            pct.textContent=Math.round(p*100)+'%';
            if(p<1)raf=requestAnimationFrame(step);
          })(start);
        },delay));
        delay+=1350;
      }else{
        timers.push(setTimeout(function(){
          if(!done)ln.style.visibility='visible';
        },delay));
        delay+=220;
      }
    });
    timers.push(setTimeout(finish,delay+100));
  }
  term.querySelectorAll('.term-tab').forEach(function(tab){
    tab.addEventListener('click',function(){
      if(tab.classList.contains('active'))return;
      term.querySelectorAll('.term-tab').forEach(function(x){
        x.classList.toggle('active',x===tab);
        x.setAttribute('aria-selected',x===tab?'true':'false');});
      var shell=tab.dataset.shell;
      lines.forEach(function(ln){
        if(ln.dataset.kind==='cmd')
          ln.dataset.text=ln.dataset[shell==='bash'?'textBash':'textPs'];});
      var copy=term.querySelector('.code-copy');
      if(copy)copy.dataset.copy=copy.dataset[shell==='bash'?'copyBash':'copyPs'];
      play();
    });
  });
  if(btn)btn.addEventListener('click',function(){done?play():finish();});
  if(matchMedia('(prefers-reduced-motion: reduce)').matches){finish();return;}
  lines.forEach(function(ln){ln.style.visibility='hidden';});
  new IntersectionObserver(function(es,obs){
    if(es[0].isIntersecting){obs.disconnect();play();}
  },{threshold:0,rootMargin:'0px 0px -10% 0px'}).observe(term);
});
// Content tabs (=== "title"): underline-selected tab bar, one
// panel visible at a time, scoped per tab group.
document.querySelectorAll('[data-content-tabs]').forEach(function(group){
  var tabs=group.querySelectorAll(':scope > .content-tab-bar > .content-tab');
  var panels=group.querySelectorAll(':scope > .content-tab-panel');
  tabs.forEach(function(tab){
    tab.addEventListener('click',function(){
      if(tab.classList.contains('active'))return;
      var idx=tab.dataset.tabIndex;
      tabs.forEach(function(x){
        var on=x===tab;
        x.classList.toggle('active',on);
        x.setAttribute('aria-selected',on?'true':'false');});
      panels.forEach(function(panel,n){
        var on=String(n)===idx;
        panel.classList.toggle('active',on);
        panel.hidden=!on;});
    });
  });
});
// Multi-line code blocks reveal line by line on scroll into view
// (same feel as terminal blocks); copy uses data-copy, unaffected.
if(!matchMedia('(prefers-reduced-motion: reduce)').matches){
  document.querySelectorAll('.code-block:not(.term-block) pre code').forEach(function(code){
    if(code.textContent.split('\\n').length<3)return;
    var lines=[document.createElement('span')];
    lines[0].className='code-line reveal';
    Array.prototype.slice.call(code.childNodes).forEach(function(node){
      var parts=node.textContent.split('\\n');
      parts.forEach(function(part,idx){
        if(idx>0){var sp=document.createElement('span');
          sp.className='code-line reveal';lines.push(sp);}
        if(part){var clone=node.cloneNode(false);
          clone.textContent=part;lines[lines.length-1].appendChild(clone);}
      });
    });
    code.textContent='';
    lines.forEach(function(ln){code.appendChild(ln);});
    new IntersectionObserver(function(es,obs){
      if(!es[0].isIntersecting)return;
      obs.disconnect();
      var step=Math.min(90,1400/Math.max(1,lines.length));
      lines.forEach(function(ln,i){
        setTimeout(function(){ln.classList.add('shown');},i*step);});
    },{threshold:.2}).observe(code);
  });
}
document.querySelectorAll('.code-copy').forEach(function(btn){
  btn.addEventListener('click',function(){
    var code=btn.closest('.code-block').querySelector('code');
    var text=btn.dataset.copy||(code?codeTextOf(code):'');
    function done(){btn.textContent=STR[lang].copied;
      setTimeout(function(){btn.textContent=STR[lang].copy;},1600);}
    if(navigator.clipboard&&navigator.clipboard.writeText){
      navigator.clipboard.writeText(text).then(done,function(){});
    }else{
      var ta=document.createElement('textarea');ta.value=text;
      ta.style.position='fixed';ta.style.opacity='0';
      document.body.appendChild(ta);ta.select();
      try{document.execCommand('copy');done();}catch(e){}
      ta.remove();
    }
  });
});
// Reading progress + remember last position for the homepage card.
var progressBar=document.getElementById('reading-progress');
var saveTimer=null;
function currentSection(){
  var best='';document.querySelectorAll('article h2[id],article h3[id]')
  .forEach(function(h){if(h.getBoundingClientRect().top<120)best=h.textContent;});
  return best;}
function onScroll(){
  var max=document.documentElement.scrollHeight-innerHeight;
  var pct=max>0?Math.min(100,Math.round(scrollY/max*100)):100;
  if(progressBar)progressBar.style.width=pct+'%';
  clearTimeout(saveTimer);
  saveTimer=setTimeout(function(){
    try{localStorage.setItem('workbench-last-read',JSON.stringify({
      url:location.pathname,title:document.title.replace(/ · Agent Starter$/,''),
      y:Math.round(scrollY),pct:pct,section:currentSection(),
      ts:Date.now()}));}catch(e){}
  },300);
}
addEventListener('scroll',onScroll,{passive:true});onScroll();
if(new URLSearchParams(location.search).get('resume')==='1'){
  try{var last=JSON.parse(localStorage.getItem('workbench-last-read')||'null');
    if(last&&last.url===location.pathname&&last.y>0)
      setTimeout(function(){scrollTo(0,last.y);},60);}catch(e){}
}
// In-browser Python via Pyodide, lazy-loaded on first Run click only.
var pyodidePromise=null;
function loadPyodideOnce(){
  if(!pyodidePromise){
    pyodidePromise=new Promise(function(resolve,reject){
      var s=document.createElement('script');
      s.src='https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js';
      s.onload=function(){
        loadPyodide({indexURL:'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/'})
        .then(resolve,reject);};
      s.onerror=reject;document.head.appendChild(s);
    });
  }
  return pyodidePromise;
}
// fastapi/starlette are never micropip-installed (no wasm wheels
// for their dependency chain); a minimal stub is injected into
// sys.modules instead. pydantic has wasm wheels, stub is fallback.
var BROWSER_PKGS={pydantic:'pydantic',httpx:'httpx',
sqlalchemy:'sqlalchemy'};
var FASTAPI_STUB=__FASTAPI_STUB__;
var PYDANTIC_STUB=__PYDANTIC_STUB__;
// Snippet scaffold: uses app/router (e.g. @app.get) but never defines
// it, so it depends on definitions earlier in the text. Instead of
// refusing to run, auto-prepend the missing definitions (fresh
// FastAPI()/APIRouter()) so the snippet runs as-is in the browser.
function scaffoldNames(code){
  var names=['app','router'],missing=[];
  for(var i=0;i<names.length;i++){
    var n=names[i];
    var used=new RegExp('(^|\\\\n)\\\\s*@'+n+'\\\\.|\\\\b'+n+
      '\\\\.(get|post|put|patch|delete|head|options|websocket|'+
      'include_router|middleware|on_event)\\\\s*\\\\(').test(code);
    if(!used)continue;
    var defined=new RegExp('(^|\\\\n)\\\\s*'+n+'\\\\s*(:[^=\\\\n]+)?=[^=]').test(code)||
      new RegExp('(^|\\\\n)\\\\s*(from\\\\s+\\\\S+\\\\s+import\\\\s+[^\\\\n]*\\\\b'+n+
        '\\\\b|import\\\\s+[^\\\\n]*\\\\bas\\\\s+'+n+'\\\\b)').test(code)||
      new RegExp('\\\\bfor\\\\s+'+n+'\\\\s+in\\\\b|\\\\bas\\\\s+'+n+'\\\\b|'+
        '\\\\(\\\\s*'+n+'\\\\s*[,)=:]').test(code);
    if(!defined)missing.push(n);
  }
  return missing;
}
function scaffoldPrelude(missing){
  if(!missing.length)return '';
  var lines=['from fastapi import FastAPI, APIRouter'];
  if(missing.indexOf('app')>=0)lines.push('app = FastAPI()');
  if(missing.indexOf('router')>=0)lines.push('router = APIRouter()');
  return lines.join('\\n')+'\\n';
}
// After the run, list user-registered routes (skipping FastAPI's
// built-in docs/openapi routes) so snippet runs show a result.
var ROUTES_EPILOGUE=[
'try:',
'    _wb_found=[]',
"    for _wb_name in ('app','router'):",
'        _wb_obj=globals().get(_wb_name)',
"        for _wb_r in getattr(_wb_obj,'routes',[]) or []:",
"            _wb_path=getattr(_wb_r,'path',None)",
"            if not _wb_path or _wb_path in ('/openapi.json','/docs',"+
"'/docs/oauth2-redirect','/redoc'):",
'                continue',
"            _wb_m=','.join(sorted(getattr(_wb_r,'methods',None) or []))",
"            _wb_found.append(_wb_name+': '+(_wb_m+' ' if _wb_m else '')"+
'+_wb_path)',
'    if _wb_found:',
"        print('__WB_ROUTES__')",
"        print('\\\\n'.join(_wb_found))",
'except Exception:',
'    pass'].join('\\n');
function snippetHint(name){
  return STR[lang].snippetHint.replace('{name}',name);
}
// Only the key exception line, never Pyodide internal stack frames.
function friendlyRunError(e){
  var lines=String(e&&e.message||e).split('\\n')
    .map(function(s){return s.trim();})
    .filter(function(s){return s&&s.indexOf('_pyodide')<0&&
      s.indexOf('File "')!==0;});
  var key='';
  for(var i=lines.length-1;i>=0;i--){
    if(/^[A-Za-z_][\\w.]*(Error|Exception|Interrupt|Exit)(:.*)?$/
        .test(lines[i])){key=lines[i];break;}
  }
  if(!key)key=lines.length?lines[lines.length-1]:'';
  if(key.length>200)key=key.slice(0,200)+'…';
  var hint='';
  var nameMatch=key.match(/^NameError: name '([^']+)' is not defined/);
  if(nameMatch)hint=snippetHint(nameMatch[1]);
  else if(/^(ModuleNotFoundError|ImportError)/.test(key))
    hint=STR[lang].needsLocal;
  return STR[lang].runError+':\\n'+key+(hint?'\\n'+hint:'');
}
// Notebook cells share one namespace per file (like Jupyter):
// running cells in order accumulates state; switching files (or
// Run all) resets globals. In[n]/Out[n] share the execution count.
var nbExec=0;
var nbNamespaceKey=null;
function nbKeyOf(block){
  var pane=block.closest('.code-pane-file');
  return pane?pane.dataset.key:location.pathname;
}
// Line-reveal wraps each line in a .code-line span and drops the
// newline text nodes, so textContent concatenates lines (a leading
// comment then swallows the rest). Re-join lines explicitly.
function codeTextOf(codeEl){
  var lines=codeEl.querySelectorAll(':scope > .code-line');
  if(!lines.length)return codeEl.textContent;
  return Array.prototype.map.call(lines,function(ln){
    return ln.textContent;}).join('\\n');
}
async function runBlock(btn){
    var block=btn.closest('.code-block');
    var code=codeTextOf(block.querySelector('code'));
    var out=block.querySelector('.code-output');
    var outWrap=block.querySelector('.nb-out');
    if(outWrap)outWrap.hidden=false;
    out.hidden=false;out.classList.remove('error');
    if(block.dataset.nb){
      nbExec+=1;
      var inLabel=block.querySelector('.nb-in-label');
      var outLabel=block.querySelector('.nb-out-label');
      if(inLabel)inLabel.textContent='In ['+nbExec+']:';
      if(outLabel)outLabel.textContent='Out['+nbExec+']:';
    }
    if(/\\binput\\s*\\(/.test(code)){out.textContent=STR[lang].needsInput;return false;}
    var missing=scaffoldNames(code);
    btn.disabled=true;btn.textContent=STR[lang].running;
    out.textContent=pyodidePromise?'':STR[lang].loadingPy;
    try{
      var py=await loadPyodideOnce();
      if(block.dataset.nb&&nbNamespaceKey!==nbKeyOf(block)){
        await py.runPythonAsync(
          "for _wb_k in list(globals()):\\n"+
          "    if _wb_k not in ('__builtins__','__name__'):"+
          " del globals()[_wb_k]\\n__name__='__main__'");
        nbNamespaceKey=nbKeyOf(block);
      }
      var wanted=Object.keys(BROWSER_PKGS).filter(function(m){
        return new RegExp('(^|\\n)\\s*(import|from)\\s+'+m+'\\b').test(code);});
      var needsStub=missing.length>0||
        /(^|\\n)\\s*(import|from)\\s+(fastapi|starlette)\\b/.test(code);
      var pydanticStub=false;
      if(wanted.length){
        await py.loadPackage('micropip');
        var micropip=py.pyimport('micropip');
        for(var i=0;i<wanted.length;i++){
          try{await micropip.install(BROWSER_PKGS[wanted[i]]);}
          catch(e){
            if(wanted[i]==='pydantic'){pydanticStub=true;continue;}
            out.classList.add('error');
            out.textContent=STR[lang].needsLocal+' ('+wanted[i]+')';
            btn.disabled=false;btn.textContent=STR[lang].run;return false;}
        }
      }
      if(needsStub)await py.runPythonAsync(FASTAPI_STUB);
      if(pydanticStub)await py.runPythonAsync(PYDANTIC_STUB);
      if(block.dataset.nb&&missing.length){
        // app/router may already exist from an earlier cell; only
        // scaffold what the notebook namespace really lacks.
        missing=missing.filter(function(n){
          try{return !py.globals.get(n);}catch(e){return true;}});
      }
      var buf=[];
      py.setStdout({batched:function(line){buf.push(line);}});
      py.setStderr({batched:function(line){buf.push(line);}});
      var showRoutes=missing.length>0||
        /(^|\\n)\\s*(app|router)\\s*(:[^=\\n]+)?=[^=]/.test(code)||
        (block.dataset.nb&&/@(app|router)\\./.test(code));
      // Capture print output in ONE runPythonAsync call and take
      // the output as its return value. Earlier multi-call schemes
      // (setStdout, then StringIO via globals) showed
      // "(no output)" for intermediate cells in the browser.
      var fullCode=scaffoldPrelude(missing)+code+
        (showRoutes?'\\n'+ROUTES_EPILOGUE:'');
      var wrapped=[
        'import sys as _wb_sys, io as _wb_io, ast as _wb_ast',
        'import json as _wb_json, traceback as _wb_tb',
        '_wb_out=_wb_io.StringIO(); _wb_err=_wb_io.StringIO()',
        '_wb_old=_wb_sys.stdout, _wb_sys.stderr',
        '_wb_sys.stdout=_wb_out; _wb_sys.stderr=_wb_err',
        '_wb_exc=""',
        'try:',
        '    _wb_code=compile('+JSON.stringify(fullCode)+
          ', "<cell>", "exec",',
        '        flags=_wb_ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)',
        '    _wb_res=eval(_wb_code, globals())',
        '    if _wb_res is not None:',
        '        await _wb_res',
        'except BaseException:',
        '    _wb_exc=_wb_tb.format_exc()',
        'finally:',
        '    _wb_sys.stdout, _wb_sys.stderr=_wb_old',
        '_wb_json.dumps([_wb_out.getvalue(), _wb_err.getvalue(),',
        '    _wb_exc])'
      ].join('\\n');
      var captured=JSON.parse(await py.runPythonAsync(wrapped));
      var capturedOut=captured[0]||'', capturedErr=captured[1]||'';
      if(captured[2]){
        if(capturedOut)buf=[capturedOut.replace(/\\n$/,'')];
        throw new Error(captured[2]);
      }
      var text=(capturedOut+capturedErr).replace(/\\n$/,'')||
        buf.join('\\n');
      var marker=text.indexOf('__WB_ROUTES__');
      if(marker>=0)text=text.slice(0,marker)+STR[lang].routesTitle+'\\n'+
        text.slice(marker+'__WB_ROUTES__'.length).replace(/^\\n/,'');
      if(missing.length){
        var defs=missing.map(function(n){
          return n==='app'?'app = FastAPI()':'router = APIRouter()';
        }).join(', ');
        text=STR[lang].scaffoldNote.replace('{defs}',defs)+
          (text?'\\n'+text:'');
      }
      out.textContent=text||STR[lang].noOutput;
      btn.disabled=false;btn.textContent=STR[lang].run;
      return true;
    }catch(e){
      out.classList.add('error');
      var prior=(typeof buf!=='undefined'&&buf.length)?
        buf.join('\\n')+'\\n':'';
      out.textContent=prior+friendlyRunError(e);
    }
    btn.disabled=false;btn.textContent=STR[lang].run;
    return false;
}
document.querySelectorAll('.code-run').forEach(function(btn){
  btn.addEventListener('click',function(){runBlock(btn);});
});
document.querySelectorAll('.nb-run-all').forEach(function(btn){
  btn.addEventListener('click',async function(){
    var scope=btn.closest('.code-pane-file')||document;
    var cells=scope.querySelectorAll('.nb-cell .code-run');
    btn.disabled=true;
    nbNamespaceKey=null;  // Run all starts from a fresh namespace
    for(var i=0;i<cells.length;i++){
      if(!await runBlock(cells[i]))break;  // stop at first error
    }
    btn.disabled=false;
  });
});
// Collapsible sidebars: whole-column state + group/level folding,
// all remembered in localStorage. Column state also lives on <html>
// dataset (set pre-paint by the head script) to avoid layout flash.
function railLabels(){
  var nb=document.getElementById('nav-collapse');
  if(nb){var nc=document.documentElement.dataset.navCollapsed==='1';
    nb.textContent=nc?'»':'«';
    nb.title=nc?STR[lang].expandNav:STR[lang].collapseNav;
    nb.setAttribute('aria-label',nb.title);
    nb.setAttribute('aria-expanded',nc?'false':'true');}
  var tb2=document.getElementById('toc-collapse');
  if(tb2){var tc=document.documentElement.dataset.tocCollapsed==='1';
    tb2.textContent=tc?'«':'»';
    tb2.title=tc?STR[lang].expandToc:STR[lang].collapseToc;
    tb2.setAttribute('aria-label',tb2.title);
    tb2.setAttribute('aria-expanded',tc?'false':'true');}
}
function toggleRail(attr,key){
  var on=document.documentElement.dataset[attr]==='1';
  if(on)delete document.documentElement.dataset[attr];
  else document.documentElement.dataset[attr]='1';
  try{localStorage.setItem(key,on?'0':'1');}catch(e){}
  railLabels();
}
var navRail=document.getElementById('nav-collapse');
if(navRail)navRail.onclick=function(){
  toggleRail('navCollapsed','workbench-nav-collapsed');};
var tocRail=document.getElementById('toc-collapse');
if(tocRail)tocRail.onclick=function(){
  toggleRail('tocCollapsed','workbench-toc-collapsed');};
// Left nav groups: remember open/closed per group label; the group
// containing the current page always starts open.
(function(){
  var saved={};
  try{saved=JSON.parse(localStorage.getItem(
    'workbench-nav-groups')||'{}');}catch(e){}
  var restoring=true;
  document.querySelectorAll('.side-nav details').forEach(function(d){
    var sum=d.querySelector(':scope > summary');
    if(!sum)return;
    var key=sum.textContent.trim();
    if(!d.querySelector('a.active')&&key in saved)d.open=!!saved[key];
    d.addEventListener('toggle',function(){
      if(restoring)return;
      saved[key]=d.open;
      try{localStorage.setItem('workbench-nav-groups',
        JSON.stringify(saved));}catch(e){}
    });
  });
  restoring=false;
})();
// Right TOC: every parent entry (levels 2-4) folds its subtree,
// nested, remembered per page + heading. Branches start collapsed
// except the path down to the current reading position; scrolling
// auto-expands ancestors of the active heading.
(function(){
  var items=[].slice.call(document.querySelectorAll('.toc li'));
  if(!items.length)return;
  var saved={};
  try{saved=JSON.parse(localStorage.getItem(
    'workbench-toc-folds')||'{}');}catch(e){}
  function levelOf(li){
    for(var n=2;n<=6;n++)
      if(li.classList.contains('lvl'+n))return n;
    return 2;
  }
  var levels=items.map(levelOf);
  var parents=[];var stack=[];
  items.forEach(function(li,idx){
    while(stack.length&&levels[stack[stack.length-1]]>=levels[idx])
      stack.pop();
    parents[idx]=stack.length?stack[stack.length-1]:-1;
    stack.push(idx);
  });
  var hasKids=items.map(function(_,idx){
    return idx+1<items.length&&levels[idx+1]>levels[idx];});
  var folded=items.map(function(){return false;});
  var keys=items.map(function(li,idx){
    var link=li.querySelector('a');
    return location.pathname+'#'+(link?
      link.getAttribute('href').slice(1):idx);});
  var btns={};
  function refresh(){
    items.forEach(function(li,idx){
      var hidden=false;var p=parents[idx];
      while(p>=0){if(folded[p]){hidden=true;break;}p=parents[p];}
      li.classList.toggle('toc-hidden',hidden);
      li.classList.toggle('folded',!!folded[idx]);
      if(btns[idx])btns[idx].setAttribute('aria-expanded',
        folded[idx]?'false':'true');
    });
  }
  function persist(){
    try{localStorage.setItem('workbench-toc-folds',
      JSON.stringify(saved));}catch(e){}
  }
  function ancestorsOf(idx){
    var out=[];var p=parents[idx];
    while(p>=0){out.push(p);p=parents[p];}
    return out;
  }
  function indexOfId(id){
    for(var i=0;i<items.length;i++){
      var link=items[i].querySelector('a');
      if(link&&decodeURIComponent(
        link.getAttribute('href').slice(1))===id)return i;
    }
    return -1;
  }
  function expandTo(id){
    var idx=indexOfId(id);
    if(idx<0)return;
    ancestorsOf(idx).forEach(function(p){folded[p]=false;});
    if(hasKids[idx])folded[idx]=false;
    refresh();
  }
  window.__workbenchTocExpand=expandTo;
  items.forEach(function(li,idx){
    if(!hasKids[idx])return;
    li.classList.add('has-fold');
    var btn=document.createElement('button');
    btn.type='button';btn.className='toc-fold';btn.textContent='▾';
    btn.setAttribute('aria-label',STR[lang].collapseToc);
    li.insertBefore(btn,li.firstChild);
    btns[idx]=btn;
    btn.onclick=function(){
      folded[idx]=!folded[idx];
      saved[keys[idx]]=folded[idx];persist();refresh();
    };
  });
  // Default: collapsed, except saved-open branches and the path to
  // the current position (hash first, else last heading passed).
  items.forEach(function(li,idx){
    if(hasKids[idx])folded[idx]=keys[idx] in saved?
      !!saved[keys[idx]]:true;
  });
  var currentId='';
  if(location.hash){
    try{currentId=decodeURIComponent(location.hash.slice(1));}
    catch(e){}
  }
  if(!currentId||indexOfId(currentId)<0){
    currentId='';
    items.forEach(function(li){
      var link=li.querySelector('a');if(!link)return;
      var id=decodeURIComponent(link.getAttribute('href').slice(1));
      var el=document.getElementById(id);
      if(el&&el.getBoundingClientRect().top<=120)currentId=id;
    });
  }
  if(currentId)expandTo(currentId);else refresh();
  items.forEach(function(li){
    var link=li.querySelector('a');if(!link)return;
    link.addEventListener('click',function(){
      expandTo(decodeURIComponent(
        link.getAttribute('href').slice(1)));});
  });
})();
railLabels();

// Mobile hamburger: top nav collapses into a dropdown panel.
var burger=document.getElementById('nav-burger');
if(burger){
  burger.onclick=function(){
    var open=document.body.classList.toggle('menu-open');
    burger.setAttribute('aria-expanded',open?'true':'false');};
  document.querySelectorAll('.top-nav a').forEach(function(a){
    a.addEventListener('click',function(){
      document.body.classList.remove('menu-open');});});
  document.addEventListener('click',function(e){
    if(!e.target.closest('.site-header'))
      document.body.classList.remove('menu-open');});
}
// Doc drawer gestures (phone/tablet): swipe from the left edge to
// open, swipe left on the drawer/overlay to close.
(function(){
  var startX=null,startY=null;
  document.addEventListener('touchstart',function(e){
    if(innerWidth>900)return;
    var t=e.touches[0];startX=t.clientX;startY=t.clientY;
  },{passive:true});
  document.addEventListener('touchend',function(e){
    if(innerWidth>900||startX===null)return;
    var t=e.changedTouches[0];
    var dx=t.clientX-startX,dy=t.clientY-startY;
    if(Math.abs(dx)>56&&Math.abs(dx)>Math.abs(dy)*1.6){
      if(dx>0&&startX<28)document.body.classList.add('nav-open');
      else if(dx<0)document.body.classList.remove('nav-open');
    }
    startX=null;
  },{passive:true});
})();

apply();
railLabels();
})();
"""


def _short_nav_label(title: str, filename: str) -> str:
    """Menu label without group-redundant prefixes / checklist suffix."""
    label = re.sub(r"（清单[^）]*）", "", title)
    label = re.sub(r"⭐.*$", "", label).strip()
    label = re.sub(r"^阶段\s*\d+ Python 学习 · \d+\s*[：:]\s*", "", label)
    label = re.sub(r"^阶段\s*\d+-\d+\s*[：:]\s*", "", label)
    label = re.sub(r"^Stage\s*\d+[^·:]*[·:]\s*\d+\s*:\s*", "", label)
    label = re.sub(r"^Stage\s*\d+\s*[·-]\s*", "", label)
    # Numbered titles read "01 uv 安装", never "01-uv 安装"
    # (00-async keeps its slug-like hyphen).
    label = re.sub(r"^(0[1-9]|[1-9]\d)[-_]\s*", r"\1 ", label)
    number = re.match(r"(\d+)[-_]", filename)
    # Official-tutorial titles already carry their chapter number
    # ("1. 课前甜点" in 01-appetizer.md); don't prefix a second one.
    titled = re.match(r"(\d+)\.", label)
    if number and not label.startswith(number.group(1)) and not (
        titled and int(titled.group(1)) == int(number.group(1))
    ):
        label = f"{number.group(1)} {label}"
    return label.strip() or title


class _NavNode:
    """One left-menu node: a group (children) or a doc leaf (page)."""

    def __init__(
        self,
        label: str,
        page: str | None = None,
        children: list["_NavNode"] | None = None,
        title: str | None = None,
        title_style: bool = False,
    ) -> None:
        self.label = label
        self.title = title or label  # full title, for the tooltip
        self.page = page  # Pages-root-relative path, leaves only
        self.children = children or []
        self.title_style = title_style  # standalone title, stage-title font

    def contains(self, page: str) -> bool:
        return self.page == page or any(
            child.contains(page) for child in self.children
        )


def _build_nav_tree(
    md_files: list[Path], titles: dict[Path, str]
) -> list[_NavNode]:
    """Group every docs page into the left-menu tree."""
    by_rel = {
        path.relative_to(_REPO_ROOT).as_posix(): path for path in md_files
    }
    included: set[str] = set()

    def leaf(rel: str, label: str | None = None) -> _NavNode | None:
        path = by_rel.get(rel)
        if path is None:
            return None
        included.add(rel)
        full = titles[path]
        short = label or _short_nav_label(full, path.name)
        return _NavNode(short, doc_page_relpath(rel), title=full)

    def leaves(prefix: str) -> list[_NavNode]:
        nodes = []
        for rel in sorted(by_rel):
            if (
                rel not in included
                and rel.startswith(prefix)
                and "/" not in rel[len(prefix):]
            ):
                node = leaf(rel)
                if node:
                    nodes.append(node)
        return nodes

    def group(label: str, children: list[_NavNode | None]) -> _NavNode:
        return _NavNode(label, children=[c for c in children if c])

    # 学习索引 is one flat top-level item, no parent/child pair.
    index_leaf = leaf("docs/learning/README.md", "学习索引")
    if index_leaf is not None:
        index_leaf.title_style = True
    tree: list[_NavNode] = [index_leaf] if index_leaf else []
    tree.append(group("工具", leaves("docs/learning/tools/")))
    stage_names = {
        0: "阶段 0 Python 学习",
        1: "教程-用户指南",
        2: "高级用户指南",
        3: "部署",
        "howto": "如何操作 - 诀窍",
        "app": "阶段 2 项目实战",
        "agent": "阶段 3 Agent 开发",
        "frontend": "阶段 4 前端开发",
        4: "配套知识",
        "misc": "配套知识",
    }
    fastapi_nodes: list[_NavNode] = []
    for stage, name in stage_names.items():
        # Everything FastAPI (guides, CLI/editor/AI, deployment,
        # how-to recipes) sits under one "阶段 1 FastAPI 学习" parent;
        # stage 0, 阶段 2/3, 配套知识 and 附录 stay outside it.  The
        # parent node is inserted just before 阶段 2 项目实战, once
        # every FastAPI child has been collected.
        target = fastapi_nodes if stage in (1, 2, 3, "howto") else tree
        if stage == "app" and fastapi_nodes:
            tree.append(_NavNode(
                "阶段 1 FastAPI 学习",
                doc_page_relpath(
                    "docs/learning/stages/stage1/README.md"),
                children=fastapi_nodes,
                title="阶段 1 FastAPI 学习",
            ))
        dirname = f"stage{stage}" if isinstance(stage, int) else stage
        base = f"docs/learning/stages/{dirname}/"
        # Docs sit flat beside the stage README (学习计划); no
        # version subgroups.  Stages 1-2 are one flat list under a
        # clickable group title: "教程-用户指南" links to the
        # standalone 00-tutorial doc (01-50 together; 学习计划 /
        # FastAPI 特性 / 类型提示 / 并发 stand alone above it),
        # "高级用户指南" links to the standalone 00-advanced doc
        # (学习计划, 01-35 together).  Stage 2 docs
        # 36-38 are pulled out as their own clickable top-level
        # titles right after the stage 2 group: FastAPI CLI,
        # 编辑器支持, 使用 AI 开发.  "配套知识" links to its README.
        overview = {0: "README.md", 1: "00-tutorial.md", 2: "00-advanced.md", 3: "00-index.md", "howto": "00-index.md", "app": "README.md", "agent": "README.md", "frontend": "README.md", 4: "README.md", "misc": "README.md"}.get(stage)
        standalone = [
            ("36-fastapi-cli.md", "FastAPI CLI"),
            ("37-editor-support.md", "编辑器支持"),
            ("38-ai-development.md", "使用 AI 开发"),
        ] if stage == 2 else []
        standalone_files = {f for f, _ in standalone}
        if overview is not None:
            overview_rel = base + overview
            overview_path = by_rel.get(overview_rel)
            # 阶段 2 / 阶段 3 / 配套知识 titles open the 学习计划 README
            # themselves, so no duplicate 学习计划 child there;
            # 阶段 0 与阶段 1 一样，学习计划单独成项排最前，
            # 组标题也链同一页，允许该页在导航出现两次。  阶段 1 的学习计划单独成项（见下，排在
            # FastAPI 特性上面），教程组内不再重复；阶段 1 父标题
            # 也链同一页，允许该页在导航出现两次。
            # 高级用户指南不设学习计划：阶段 1 学习计划统一覆盖。
            children = [] if stage in (
                1, 2, 4, "app", "agent", "frontend", "misc"
            ) else [
                leaf(base + "README.md", "学习计划")
            ]
            if stage == "howto":
                # 通用页作子项出现；组标题不再链接同一页，避免重复。
                children.append(
                    leaf(base + "00-index.md", "通用 - 如何操作 - 诀窍")
                )

            children += [
                node
                for rel in sorted(by_rel)
                if rel.startswith(base)
                and "/" not in rel[len(base):]
                and rel[len(base):] not in standalone_files
                and re.match(r"(?:0[1-9]|[1-4]\d|50)-", rel[len(base):])
                for node in [leaf(rel)]
                if node
            ]
            if stage == 0 and children and children[0]:
                # 阶段 0 学习计划单独成项，排在第 1 章上面（仿阶段 1）。
                children[0].title_style = True
            if stage == 1:
                # 学习计划单独成项，排在 FastAPI 特性上面。
                plan = leaf(base + "README.md", "学习计划")
                if plan:
                    plan.title_style = True
                    target.append(plan)
                for fname, label in (
                    ("00-features.md", "FastAPI 特性"),
                    ("00-python-types.md", "Python 类型提示简介"),
                    ("00-async.md", "并发 async / await"),
                ):
                    node = leaf(base + fname, label)
                    if node:
                        node.title_style = True
                        target.append(node)
            if overview_path is not None and stage != "howto":
                included.add(overview_rel)
                if stage == "misc":
                    # 杂项并入配套知识一组，不再单独成组。
                    companion = next(
                        n for n in tree if n.label == "配套知识")
                    companion.children.extend(
                        c for c in children if c)
                else:
                    target.append(_NavNode(
                        name,
                        doc_page_relpath(overview_rel),
                        children=[c for c in children if c],
                        title=titles[overview_path],
                    ))
            elif stage == "misc":
                companion = next(
                    n for n in tree if n.label == "配套知识")
                companion.children.extend(c for c in children if c)
            else:
                target.append(group(name, children))
            for filename, label in standalone:
                rel = base + filename
                path = by_rel.get(rel)
                if path is not None:
                    included.add(rel)
                    target.append(_NavNode(
                        label,
                        doc_page_relpath(rel),
                        title=titles[path],
                        title_style=True,
                    ))
            continue
        children = [leaf(base + "README.md", "学习计划")]
        children += leaves(base)
        target.append(group(name, children))
    reference = [leaf("docs/learning/reference/windows-fastapi-setup/README.md")]
    reference += leaves("docs/learning/reference/windows-fastapi-setup/")
    reference.append(
        leaf("docs/learning/reference/fastapi-15min-video/README.md")
    )
    reference.append(
        leaf("docs/learning/reference/fastapi-official-guides/README.md")
    )
    tree.append(group("参考资料", reference))
    # 其他文档只留 ADR / Five-Minute Demo（架构独立页，
    # 不进侧栏/顶栏）；workflow、docs 索引、RAG 语料不进导航。
    rest = [
        leaf(rel) for rel in sorted(by_rel)
        if rel not in included and (
            rel.startswith("docs/adr/")
            or rel in {"docs/demo.md"}
        )
    ]
    tree.append(group("其他文档", rest))
    return [node for node in tree if node.children or node.page]


_NAV_LABEL_EN = {
    "学习索引": "Learning index", "工具": "Tools",
    "阶段 0 Python 学习": "Stage 0 · Python",
    "阶段 1 FastAPI 学习": "Stage 1 · FastAPI",
    "教程-用户指南": "Tutorial - User Guide",
    "高级用户指南": "Advanced User Guide", "部署": "Deployment",
    "如何操作 - 诀窍": "How-To Recipes",
    "阶段 2 项目实战": "Stage 2 · Project Practice",
    "阶段 3 Agent 开发": "Stage 3 · Agent Development",
    "阶段 4 前端开发": "Stage 4 · Frontend",
    "配套知识": "Companion topics", "参考资料": "Reference",
    "其他文档": "Other docs", "学习计划": "Study plan",
    "FastAPI 特性": "FastAPI features",
    "Python 类型提示简介": "Python type hints",
    "并发 async / await": "Concurrency: async / await",
    "通用 - 如何操作 - 诀窍": "How-To Recipes · Overview",
}


def _nav_tree_en(tree, en_titles):
    """Clone the nav tree with English labels and .en.html links."""
    def clone(node):
        page = node.page
        label = _NAV_LABEL_EN.get(node.label)
        title = node.title
        if page and page in en_titles:
            en_page, title = en_titles[page]
            if True:
                if label is None:
                    label = _short_nav_label(title, "")
                page = en_page
        return _NavNode(label or node.label, page,
                        children=[clone(c) for c in node.children],
                        title=title, title_style=node.title_style)
    return [clone(n) for n in tree]



def _learning_index_html(
    nav_tree: list[_NavNode], md_files: list[Path], up: str,
    lang: str = "zh",
) -> str:
    """Expandable index panels for the 学习索引 page.

    Every entry is a fold panel: click to preview the doc summary
    in place, then 打开正文 for the full page. Built from the same
    nav tree as the side menu so the two never drift apart.
    """
    page_to_md = {
        doc_page_relpath(path.relative_to(_REPO_ROOT).as_posix()): path
        for path in md_files
    }

    def summary(page: str) -> str:
        path = page_to_md.get(page)
        if path is None:
            return ""
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return ""
        for line in text.splitlines():
            line = line.strip()
            if (
                len(line) >= 16
                and not line.startswith(
                    ("#", "```", "|", "- [", ">", "<", "清单", "学习索引",
                     "索引：", "官方链接")
                )
            ):
                clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
                clean = re.sub(r"[`*_]", "", clean)
                clean = re.sub(r"\s+", " ", clean).strip()
                return clean[:180] + ("…" if len(clean) > 180 else "")
        return ""

    seen: set[str] = set()
    first = True

    def panel(node: _NavNode) -> str:
        nonlocal first
        parts: list[str] = []
        if node.page and node.page not in seen:
            seen.add(node.page)
            open_attr = " open" if first else ""
            first = False
            desc = summary(node.page)
            parts.append(
                f'<details class="fold-list index-panel"{open_attr}>'
                f"<summary>{html.escape(_plain_marker(node.title))}"
                "</summary>"
                + (f"<p>{html.escape(desc)}</p>" if desc else "")
                + f'<p><a href="{up}{quote(node.page)}">'
                + ("Open →" if lang == "en" else "打开正文 →") + "</a></p>"
                "</details>"
            )
        for child in node.children:
            parts.append(panel(child))
        return "".join(parts)

    # Stages first, tools/reference/other docs last.
    tail = {"工具", "参考资料", "其他文档", "Tools", "Reference", "Other docs"}
    ordered = sorted(
        nav_tree, key=lambda n: n.label in tail)
    blocks: list[str] = []
    for node in ordered:
        if node.label in ("学习索引", "Learning index"):
            continue
        before = len(seen)
        inner = panel(node)
        if inner:
            # Stage/group title is itself a fold panel wrapping its
            # entries; only the first group starts expanded.
            count = len(seen) - before
            open_attr = " open" if not blocks else ""
            unit = "items" if lang == "en" else "项"
            blocks.append(
                f'<details class="fold-list index-group"{open_attr}>'
                f"<summary>{html.escape(_plain_marker(node.label))}"
                f' <span class="fold-count">{count} {unit}</span>'
                f"</summary>{inner}</details>"
            )
    return "".join(blocks)


def _nav_html(tree: list[_NavNode], current_page: str, up: str) -> str:
    def render(node: _NavNode) -> str:
        if node.page is not None and not node.children:
            active = node.page == current_page
            classes = []
            if node.title_style:
                classes.append("nav-title")
            if active:
                classes.append("active")
            cls = f' class="{" ".join(classes)}"' if classes else ""
            cls += ' aria-current="page"' if active else ""
            return (
                f'<a href="{up}{quote(node.page)}"{cls} '
                f'title="{html.escape(_plain_marker(node.title), quote=True)}">'
                f"{html.escape(_plain_marker(node.label))}</a>"
            )
        opened = " open" if node.contains(current_page) else ""
        children = "".join(render(child) for child in node.children)
        if node.page is not None:
            # Parent doc (e.g. 阶段 1 教程-用户指南): the summary
            # label links to the doc itself; arrow toggles children.
            active = node.page == current_page
            cls = ' class="active" aria-current="page"' if active else ""
            label = (
                f'<a href="{up}{quote(node.page)}"{cls} '
                f'title="{html.escape(_plain_marker(node.title), quote=True)}">'
                f"{html.escape(_plain_marker(node.label))}</a>"
            )
        else:
            label = html.escape(_plain_marker(node.label))
        return (
            f"<details{opened}><summary>{label}</summary>"
            f'<div class="nav-children">{children}</div></details>'
        )

    items = "".join(render(node) for node in tree)
    return (
        '<aside class="side-nav" id="side-nav">'
        '<div class="side-head"><h2 data-i18n="nav">文档导航</h2>'
        '<button class="rail-toggle" id="nav-collapse" type="button"'
        ' aria-controls="side-nav">«</button></div>'
        f"{items}</aside>"
    )


def _page_html(
    *,
    title: str,
    body: str,
    toc: list[tuple[int, str, str]],
    source_rel: str,
    prev_page: tuple[str, str] | None,
    next_page: tuple[str, str] | None,
    nav_tree: list[_NavNode],
    has_mermaid: bool = False,
    word_count: int = 0,
    reading_minutes: int = 0,
    created_date: str = "",
    lang: str = "zh",
    twin_page: str = "",
) -> str:
    depth = len(PurePosixPath(doc_page_relpath(source_rel)).parts) - 1
    up = "../" * depth
    toc_items = "".join(
        f'<li class="lvl{level}"><a href="#{slug}" '
        f'title="{html.escape(_plain_marker(text), quote=True)}">'
        f"{_escape_text(text)}</a></li>"
        for level, text, slug in toc
        if level >= 2
    )
    if word_count:
        if created_date:
            meta = (
                '<p class="reading-meta" data-i18n-tpl="readingMeta" '
                f'data-a="{word_count}" data-b="{reading_minutes}" '
                f'data-c="{created_date}">'
                f"创建于 {created_date} · 约 {word_count} 字 · "
                f"预计阅读 {reading_minutes} 分钟</p>"
            )
        else:
            meta = (
                '<p class="reading-meta" '
                'data-i18n-tpl="readingMetaNoDate" '
                f'data-a="{word_count}" data-b="{reading_minutes}">'
                f"约 {word_count} 字 · 预计阅读 {reading_minutes} 分钟</p>"
            )
        body = re.sub(r"(</h1>)", r"\1" + meta, body, count=1)
    toc_html = (
        '<aside class="toc" id="toc"><div class="toc-head">'
        '<h2 data-i18n="toc">本页目录</h2>'
        '<button class="rail-toggle" id="toc-collapse" type="button"'
        ' aria-controls="toc">»</button></div>'
        f"<ul>{toc_items}</ul></aside>"
        if toc_items
        else '<aside class="toc"></aside>'
    )

    def pager_link(page: tuple[str, str] | None, key: str) -> str:
        if page is None:
            return "<span></span>"
        href = up + quote(page[0])
        return (
            f'<a href="{href}"><span data-i18n="{key}">'
            f"{_CHROME_STRINGS['zh'][key]}</span> · "
            f"{html.escape(_plain_marker(page[1]))}</a>"
        )

    import json

    js = (
        _DOC_JS.replace(
            "__STRINGS__",
            json.dumps(_CHROME_STRINGS, ensure_ascii=False),
        )
        .replace("__FASTAPI_STUB__", json.dumps(_FASTAPI_STUB))
        .replace("__PYDANTIC_STUB__", json.dumps(_PYDANTIC_STUB))
    )
    is_arch = source_rel in (
        "docs/architecture.md", "docs/architecture.en.md")
    notes_current = "" if is_arch else ' aria-current="page"'
    # Architecture is a standalone page: no left document nav.
    side_nav = "" if is_arch else _nav_html(
        nav_tree, doc_page_relpath(source_rel), up)
    body_class = ' class="arch-page"' if is_arch else ""
    mermaid_script = (
        '<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/'
        'mermaid.min.js"></script><script>'
        "mermaid.initialize({startOnLoad:true,securityLevel:'strict',"
        "theme:document.documentElement.dataset.theme==='dark'?"
        "'dark':'neutral'});</script>"
        if has_mermaid else ""
    )
    page = f"""<!doctype html>
<html lang="{"en" if lang == "en" else "zh-CN"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(_plain_marker(title))} · Agent Starter</title>
<link rel="icon" type="image/svg+xml" href="{up}favicon.svg">
<link rel="stylesheet" href="{up}fonts.css">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700&display=swap">
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;600;700&display=swap" rel="stylesheet">
<script>try{{var t=localStorage.getItem('workbench-theme');if(t)document.documentElement.dataset.theme=t;}}catch(e){{}}</script>
<style>{_DOC_CSS}</style>
<link rel="stylesheet" href="{up}header.css">
</head>
<body{body_class} data-page-lang="{lang}" data-twin="{html.escape(twin_page, quote=True)}">
<header class="site-header">
  <button id="menu-toggle" class="theme-toggle menu-toggle" type="button"
    data-i18n="menu" aria-controls="side-nav">菜单</button>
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
    <a href="{up}docs/learning/README.html"{notes_current}><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 3h14v18H5z"/><path d="M9 8h6M9 12h6M9 16h4"/></svg><span data-i18n="notes">学习笔记</span></a>
    <a href="{up}code/"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 6l-6 6 6 6"/><path d="M16 6l6 6-6 6"/></svg><span data-i18n="code">代码运行区</span></a>
    <a href="{up}search/"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 5h16M4 12h16M4 19h10"/></svg><span data-i18n="search">索引</span></a>
    <div class="lang-menu"><button type="button" class="lang-btn" aria-haspopup="listbox" aria-expanded="false" aria-label="语言 / Language"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.7 3.8 9S14.5 18.4 12 21c-2.5-2.6-3.8-5.7-3.8-9S9.5 5.6 12 3z"/></svg><span class="lang-current">中文</span><svg class="lang-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button><div class="lang-options" role="listbox" hidden><button type="button" role="option" data-lang="zh" aria-selected="true"><span>中文</span><span class="lang-check" aria-hidden="true">✓</span></button><button type="button" role="option" data-lang="en" aria-selected="false"><span>English</span><span class="lang-check" aria-hidden="true">✓</span></button></div><select id="lang-select" hidden tabindex="-1" aria-hidden="true"><option value="zh">中文</option><option value="en">English</option></select></div>
    <button id="theme-toggle" class="theme-toggle" type="button"><svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 13.5A8.5 8.5 0 1 1 10.5 4a7 7 0 0 0 9.5 9.5z"/></svg><span class="theme-label">深色</span></button>
  </nav>
</header>
<div class="reading-progress" id="reading-progress"></div>
<div class="nav-overlay" id="nav-overlay"></div>
<div class="layout">
{side_nav}
<article>
<p class="crumb"><a href="{up}index.html" data-i18n="back">返回工作台</a>
 · {html.escape(source_rel)}</p>
{body}
<nav class="pager">{pager_link(prev_page, "prev")}{pager_link(next_page, "next")}</nav>
</article>
{toc_html}
</div>
<script>{js}</script>
<script src="{up}search.js" data-root="{up}" defer></script>
<script src="{up}context-menu.js" data-root="{up}" defer></script>
{mermaid_script}
</body>
</html>
"""
    if lang == "en":
        en = _CHROME_STRINGS["en"]
        page = re.sub(
            r'(data-i18n="([A-Za-z]+)"[^>]*>)[^<]*(</)',
            lambda m: m.group(1) + en.get(m.group(2), m.group(0)) + m.group(3)
            if m.group(2) in en else m.group(0), page)
        page = page.replace(
            'placeholder="搜清单、知识点、文档…（ / ）"',
            f'placeholder="{en["searchPh"]}"')
        page = page.replace('aria-label="搜索学习内容"',
                            'aria-label="Search learning content"')
        page = page.replace('aria-label="菜单"', 'aria-label="Menu"')
        page = page.replace('<span class="lang-current">中文</span>',
                            '<span class="lang-current">English</span>')
        page = page.replace("docs/learning/README.html",
                            "docs/learning/README.en.html")
        page = page.replace("必学", "Required")
        page = page.replace('<span class="theme-label">深色</span>',
                            '<span class="theme-label">Dark</span>')
        page = re.sub(r"创建于 ([\d-]+) · 约 (\d+) 字 · 预计阅读 (\d+) 分钟",
                      r"Created \1 · ~\2 words · \3 min read", page)
        page = re.sub(r"约 (\d+) 字 · 预计阅读 (\d+) 分钟",
                      r"~\1 words · \2 min read", page)
    return page


def _reading_stats(markdown: str) -> tuple[int, int]:
    """Word count and reading minutes (Chinese ~400 chars/min)."""
    text = re.sub(r"```.*?```", " ", markdown, flags=re.S)
    text = re.sub(r"`[^`]*`", " ", text)
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    words = len(re.findall(r"[A-Za-z0-9]+", text))
    total = cjk + words
    minutes = max(1, round(cjk / 400 + words / 200))
    return total, minutes



def _created_dates() -> dict[str, str]:
    """First-commit date per docs path (renames carry the original).

    One ``git log`` pass; empty when git/history is unavailable
    (e.g. a source tarball), in which case pages omit the date.
    CI must checkout with ``fetch-depth: 0`` for real dates.
    """
    try:
        out = subprocess.run(
            ["git", "-c", "core.quotepath=false", "log", "--reverse",
             "--diff-filter=AR", "--format=@%ad", "--date=short",
             "--name-status", "--", "docs"],
            cwd=_REPO_ROOT, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60,
        ).stdout or ""
    except (OSError, subprocess.TimeoutExpired):
        return {}
    dates: dict[str, str] = {}
    current = ""
    for line in out.splitlines():
        if line.startswith("@"):
            current = line[1:]
        elif line.startswith("A\t"):
            dates.setdefault(line[2:], current)
        elif line.startswith("R"):
            parts = line.split("\t")
            if len(parts) == 3:
                dates[parts[2]] = dates.get(parts[1], current)
    return dates


def build_docs_site(
    docs_root: Path = _DOCS_ROOT, out_root: Path = _OUT_ROOT
) -> int:
    """Render all docs Markdown into ``out_root``; return page count."""
    all_md = sorted(
        p
        for p in docs_root.rglob("*.md")
        if "workbench" not in p.relative_to(docs_root).parts
    )
    md_files = [p for p in all_md if not p.name.endswith(".en.md")]
    en_by_zh = {
        p.with_name(p.name[:-len(".en.md")] + ".md"): p
        for p in all_md if p.name.endswith(".en.md")
    }
    # Title + sibling order per directory for prev/next.
    titles: dict[Path, str] = {}
    for path in all_md:
        head = path.read_text(encoding="utf-8", errors="ignore")[:4000]
        match = re.search(r"^# (.+)$", head, re.M)
        titles[path] = (
            re.sub(r"[*`]", "", match.group(1)).strip()
            if match
            else path.stem
        )
    by_dir: dict[Path, list[Path]] = {}
    for path in md_files:
        by_dir.setdefault(path.parent, []).append(path)
    for siblings in by_dir.values():
        # 学习计划 (README) leads its stage, then numbered docs.
        siblings.sort(key=lambda p: (p.name != "README.md", p.name))

    nav_tree = _build_nav_tree(md_files, titles)
    en_titles = {
        doc_page_relpath(zh.relative_to(_REPO_ROOT).as_posix()): (
            doc_page_relpath(en.relative_to(_REPO_ROOT).as_posix()),
            titles[en],
        )
        for zh, en in en_by_zh.items()
    }
    nav_tree_en = _nav_tree_en(nav_tree, en_titles)
    created_dates = _created_dates()
    if out_root.exists():
        shutil.rmtree(out_root)
    images: set[Path] = set()
    for path in md_files:
        rel = path.relative_to(_REPO_ROOT).as_posix()
        renderer = _Renderer(Path(rel))
        markdown = path.read_text(encoding="utf-8")
        body = renderer.render(markdown)
        if rel == "docs/learning/README.md":
            body += _learning_index_html(nav_tree, md_files, "../../")
        word_count, reading_minutes = _reading_stats(markdown)
        images |= renderer.images
        siblings = by_dir[path.parent]
        idx = siblings.index(path)
        prev_page = (
            (
                doc_page_relpath(
                    siblings[idx - 1].relative_to(_REPO_ROOT).as_posix()
                ),
                titles[siblings[idx - 1]],
            )
            if idx > 0
            else None
        )
        next_page = (
            (
                doc_page_relpath(
                    siblings[idx + 1].relative_to(_REPO_ROOT).as_posix()
                ),
                titles[siblings[idx + 1]],
            )
            if idx + 1 < len(siblings)
            else None
        )
        en_path = en_by_zh.get(path)
        zh_page = doc_page_relpath(rel)
        en_page = (
            doc_page_relpath(
                en_path.relative_to(_REPO_ROOT).as_posix())
            if en_path else ""
        )
        page = _page_html(
            title=titles[path],
            body=body,
            toc=renderer.toc,
            source_rel=rel,
            prev_page=prev_page,
            next_page=next_page,
            nav_tree=nav_tree,
            has_mermaid=renderer.has_mermaid,
            word_count=word_count,
            reading_minutes=reading_minutes,
            created_date=created_dates.get(rel, ""),
            twin_page=PurePosixPath(en_page).name if en_page else "",
        )
        target = out_root / PurePosixPath(zh_page[len("docs/"):])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
        if en_path is not None:
            en_rel = en_path.relative_to(_REPO_ROOT).as_posix()
            en_renderer = _Renderer(Path(en_rel), lang="en")
            en_md = en_path.read_text(encoding="utf-8")
            en_body = en_renderer.render(en_md)
            if rel == "docs/learning/README.md":
                en_body += _learning_index_html(
                    nav_tree_en,
                    [en_by_zh[q] for q in md_files if q in en_by_zh],
                    "../../", lang="en")
            images |= en_renderer.images
            def en_sibling(sib):
                sib_en = en_by_zh.get(sib)
                if sib_en is None:
                    return (doc_page_relpath(
                        sib.relative_to(_REPO_ROOT).as_posix()),
                        titles[sib])
                return (doc_page_relpath(
                    sib_en.relative_to(_REPO_ROOT).as_posix()),
                    titles[sib_en])
            en_wc, en_rm = _reading_stats(en_md)
            en_html = _page_html(
                title=titles[en_path],
                body=en_body,
                toc=en_renderer.toc,
                source_rel=en_rel,
                prev_page=en_sibling(siblings[idx - 1]) if idx > 0 else None,
                next_page=(en_sibling(siblings[idx + 1])
                           if idx + 1 < len(siblings) else None),
                nav_tree=nav_tree_en,
                has_mermaid=en_renderer.has_mermaid,
                word_count=en_wc,
                reading_minutes=en_rm,
                created_date=created_dates.get(rel, ""),
                lang="en",
                twin_page=PurePosixPath(zh_page).name,
            )
            en_target = out_root / PurePosixPath(en_page[len("docs/"):])
            en_target.parent.mkdir(parents=True, exist_ok=True)
            en_target.write_text(en_html, encoding="utf-8")
    # Legacy URLs keep working: redirect pages at the old paths
    # pointing at the current page (anchor preserved via JS).
    def write_redirect(old_page: str, new_page: str) -> None:
        depth = len(PurePosixPath(old_page).parts) - 1
        target = "../" * depth + quote(new_page)
        redirect = (
            "<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
            f'<link rel="canonical" href="{target}">'
            f'<meta http-equiv="refresh" content="0; url={target}">'
            "<title>Redirecting…</title></head><body>"
            f'<a href="{target}">Redirecting…</a>'
            f"<script>location.replace({target!r}+location.hash)</script>"
            "</body></html>\n"
        )
        dest = out_root / PurePosixPath(old_page[len("docs/"):])
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(redirect, encoding="utf-8")

    for path in md_files:
        rel = path.relative_to(_REPO_ROOT).as_posix()
        new_page = doc_page_relpath(rel)
        old_page = legacy_doc_page_relpath(rel)
        if new_page != old_page:
            write_redirect(old_page, new_page)
        # Stage docs used to live one level deeper, in a study dir
        # plus a review dir (since deleted); both old URLs -- English
        # slug and Chinese -- now land on the flattened doc.
        match = re.match(
            r"docs/learning/stages/(stage[0-4])/([^/]+)\.md$", rel
        )
        if match and match.group(2) != "README":
            stage_dir, stem = match.groups()
            if stage_dir in ("stage2", "stage3"):
                old_dirs = ("01-study", "02-review", "01-学习版", "02-复习版")
            else:
                old_dirs = ("detailed", "concise", "详细版", "提炼版")
            for old_dir in old_dirs:
                write_redirect(
                    f"docs/learning/stages/{stage_dir}/{old_dir}/{stem}.html",
                    new_page,
                )
    for image in images:
        if not image.is_file():
            continue
        dest = out_root / _slug_relpath(
            PurePosixPath(image.relative_to(docs_root).as_posix())
        )
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(image, dest)
    return len(md_files)
