"""Render repository Markdown docs into in-site static pages.

The workbench is deployed to GitHub Pages from ``docs/workbench``.
This module renders every ``docs/**/*.md`` file into
``docs/workbench/docs/<path>.html`` at build time so readers never
have to jump to GitHub.  Generated pages are build artifacts (see
``.gitignore``); CI regenerates them on every deploy.

A small purpose-built renderer covers the Markdown this repository
actually uses: headings with anchors, paragraphs, nested lists,
task checkboxes, tables, fenced code, blockquotes, horizontal
rules, ``<details>`` self-check blocks, and inline code / bold /
italic / links / images.  Relative links to other docs are
rewritten to the in-site page; relative images are copied next to
the generated pages.
"""

from __future__ import annotations

import html
import re
import shutil
from pathlib import Path, PurePosixPath
from urllib.parse import quote, unquote

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DOCS_ROOT = _REPO_ROOT / "docs"
_OUT_ROOT = _DOCS_ROOT / "workbench" / "docs"
_GITHUB_BLOB = "https://github.com/code-chenxi/agent-starter/blob/main/"

_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"}

_INLINE_RE = re.compile(
    r"(`+)(.+?)\1"  # code span
    r"|!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"  # image
    r"|\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"  # link
    r"|\*\*([^*]+)\*\*"  # bold
    r"|(?<!\w)\*([^\*\n]+)\*(?!\w)"  # italic
    r"|~~([^~]+)~~"  # strike
)


def doc_page_relpath(md_relpath: str) -> str:
    """Map a repo-relative docs path to its in-site page path.

    ``docs/learning/README.md`` -> ``docs/learning/README.html``
    (relative to the Pages root, i.e. ``docs/workbench/``).
    """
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


class _Renderer:
    def __init__(self, source: Path) -> None:
        self.source = source  # repo-relative posix path of the .md
        self.toc: list[tuple[int, str, str]] = []
        self._slugs: dict[str, int] = {}
        self.images: set[Path] = set()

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
            return target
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
            return self._rel_url("docs/" + inner)
        # Anything else (examples/, app/, root files) stays on GitHub.
        return _GITHUB_BLOB + quote(repo_rel) + (
            f"#{anchor}" if anchor else ""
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
            r"(`+)(.+?)\1"  # code span
            r"|!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"  # image
            r"|\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)"  # link
            r"|\*\*([^*]+)\*\*"  # bold
            r"|(?<!\w)\*([^*\n]+)\*(?!\w)"  # italic
            r"|~~([^~]+)~~"  # strike
        )
        for match in pattern.finditer(text):
            out.append(html.escape(text[pos:match.start()]))
            if match.group(2) is not None:
                out.append(f"<code>{html.escape(match.group(2))}</code>")
            elif match.group(4) is not None:
                src = html.escape(self.resolve(match.group(4)), quote=True)
                alt = html.escape(match.group(3), quote=True)
                out.append(f'<img src="{src}" alt="{alt}" loading="lazy">')
            elif match.group(6) is not None:
                href = html.escape(self.resolve(match.group(6)), quote=True)
                label = self.inline(match.group(5))
                ext = ' target="_blank" rel="noreferrer"' if (
                    match.group(6).startswith("http")
                ) else ""
                out.append(f'<a href="{href}"{ext}>{label}</a>')
            elif match.group(7) is not None:
                out.append(f"<strong>{self.inline(match.group(7))}</strong>")
            elif match.group(8) is not None:
                out.append(f"<em>{self.inline(match.group(8))}</em>")
            elif match.group(9) is not None:
                out.append(f"<del>{self.inline(match.group(9))}</del>")
            pos = match.end()
        out.append(html.escape(text[pos:]))
        return "".join(out)

    # -- blocks ---------------------------------------------------------
    def render(self, text: str) -> str:
        lines = text.replace("\r\n", "\n").split("\n")
        blocks: list[str] = []
        i = 0
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            if not stripped:
                i += 1
                continue
            fence = re.match(r"^```\s*(\w*)\s*$", stripped)
            if fence:
                lang = fence.group(1)
                body: list[str] = []
                i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    body.append(lines[i])
                    i += 1
                i += 1
                cls = f' class="language-{lang}"' if lang else ""
                blocks.append(
                    f"<pre><code{cls}>"
                    + html.escape("\n".join(body))
                    + "</code></pre>"
                )
                continue
            heading = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
            if heading:
                level = len(heading.group(1))
                title = re.sub(r"[*`]", "", heading.group(2))
                slug = _slug(title, self._slugs)
                if level <= 3:
                    self.toc.append((level, title, slug))
                blocks.append(
                    f'<h{level} id="{slug}">'
                    f"{self.inline(heading.group(2))}</h{level}>"
                )
                i += 1
                continue
            if re.match(r"^(-{3,}|\*{3,}|_{3,})$", stripped):
                blocks.append("<hr>")
                i += 1
                continue
            if stripped.startswith("<details") or stripped.startswith(
                "</details"
            ) or stripped.startswith("<summary"):
                blocks.append(stripped)
                i += 1
                continue
            if stripped.startswith(">"):
                quote_lines: list[str] = []
                while i < len(lines) and lines[i].strip().startswith(">"):
                    quote_lines.append(
                        re.sub(r"^\s*>\s?", "", lines[i])
                    )
                    i += 1
                inner = self.render("\n".join(quote_lines))
                blocks.append(f"<blockquote>{inner}</blockquote>")
                continue
            if self._is_table_start(lines, i):
                table, i = self._render_table(lines, i)
                blocks.append(table)
                continue
            if re.match(r"^\s*([-*+]|\d+[.)])\s+", line):
                lst, i = self._render_list(lines, i)
                blocks.append(lst)
                continue
            para: list[str] = []
            while i < len(lines):
                cur = lines[i]
                if (
                    not cur.strip()
                    or re.match(r"^(#{1,6})\s+", cur)
                    or cur.strip().startswith("```")
                    or re.match(r"^\s*([-*+]|\d+[.)])\s+", cur)
                    or cur.strip().startswith((">", "<details", "</details"))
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
        return "\n".join(blocks)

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
            if row.endswith("|"):
                row = row[:-1]
            return [c.strip() for c in row.split("|")]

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
        return (
            f'<div class="table-wrap"><table><thead><tr>{thead}</tr>'
            f"</thead><tbody>{body}</tbody></table></div>",
            i,
        )

    def _render_list(
        self, lines: list[str], i: int
    ) -> tuple[str, int]:
        items: list[tuple[int, bool, str]] = []  # indent, ordered, text
        while i < len(lines):
            match = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$", lines[i])
            if match:
                items.append(
                    (
                        len(match.group(1)),
                        bool(re.match(r"\d", match.group(2))),
                        match.group(3),
                    )
                )
                i += 1
                continue
            # Continuation line indented under the previous item.
            if (
                items
                and lines[i].strip()
                and len(lines[i]) - len(lines[i].lstrip()) > items[-1][0]
                and not re.match(r"^(#{1,6})\s+", lines[i])
            ):
                indent, ordered, text = items[-1]
                items[-1] = (indent, ordered, text + " " + lines[i].strip())
                i += 1
                continue
            break

        def build(start: int, base_indent: int) -> tuple[str, int]:
            ordered = items[start][1]
            tag = "ol" if ordered else "ul"
            parts = [f"<{tag}>"]
            idx = start
            while idx < len(items):
                indent, is_ordered, text = items[idx]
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
                    mark = "☑" if check.group(1).lower() == "x" else "☐"
                    cls = "task-done" if mark == "☑" else "task-open"
                    parts.append(
                        f'<li class="{cls}"><span class="check">{mark}</span> '
                        f"{self.inline(check.group(2))}</li>"
                    )
                else:
                    parts.append(f"<li>{self.inline(text)}</li>")
                idx += 1
            parts.append(f"</{tag}>")
            return "".join(parts), idx

        rendered, _ = build(0, items[0][0])
        return rendered, i


_CHROME_STRINGS = {
    "zh": {
        "home": "学习台", "mindmap": "学习思维导图", "docs": "文档",
        "repo": "仓库", "toc": "本页目录", "prev": "上一篇",
        "next": "下一篇", "back": "返回学习台", "dark": "深色",
        "light": "浅色", "lang": "EN", "source": "源文件",
    },
    "en": {
        "home": "Learning hub", "mindmap": "Mindmap", "docs": "Docs",
        "repo": "Repository", "toc": "On this page", "prev": "Previous",
        "next": "Next", "back": "Back to hub", "dark": "Dark",
        "light": "Light", "lang": "中文", "source": "Source",
    },
}

_DOC_CSS = """
:root{--bg:#fff;--surface:#fafafa;--surface-2:#f4f4f5;--text:#18181b;
--muted:#52525b;--border:#e4e4e7;--accent:#2563eb;--code-bg:#f6f6f7;
--quote-bg:#fafafa;--shadow:0 1px 2px rgba(0,0,0,.05)}
:root[data-theme="dark"]{--bg:#09090b;--surface:#101012;--surface-2:#18181b;
--text:#fafafa;--muted:#a1a1aa;--border:#27272a;--accent:#60a5fa;
--code-bg:#141416;--quote-bg:#101012;--shadow:0 1px 2px rgba(0,0,0,.4)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){
--bg:#09090b;--surface:#101012;--surface-2:#18181b;--text:#fafafa;
--muted:#a1a1aa;--border:#27272a;--accent:#60a5fa;--code-bg:#141416;
--quote-bg:#101012;--shadow:0 1px 2px rgba(0,0,0,.4)}}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:76px}
body{margin:0;background:var(--bg);color:var(--text);
font:400 15.5px/1.75 "JetBrains Mono","Noto Sans SC","PingFang SC",
"Microsoft YaHei",ui-monospace,monospace;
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
.top-nav a:hover{color:var(--text);text-decoration:none}
.theme-toggle{font:inherit;font-size:12.5px;border:1px solid var(--border);
background:var(--surface);color:var(--text);border-radius:8px;
padding:5px 11px;cursor:pointer;box-shadow:var(--shadow)}
.theme-toggle:hover{background:var(--surface-2)}
.layout{display:grid;grid-template-columns:232px minmax(0,800px);gap:44px;
justify-content:center;max-width:1180px;margin:0 auto;padding:36px 24px 72px}
.toc{position:sticky;top:80px;align-self:start;
max-height:calc(100vh - 104px);overflow:auto;font-size:13px;line-height:1.6;
padding-right:6px;scrollbar-width:thin}
.toc h2{font-size:11.5px;font-weight:700;color:var(--muted);
text-transform:uppercase;letter-spacing:.08em;margin:2px 0 12px}
.toc ul{list-style:none;margin:0;padding:0;border-left:1px solid var(--border)}
.toc li{margin:0}
.toc a{display:block;padding:3px 0 3px 14px;margin-left:-1px;color:var(--muted);
border-left:2px solid transparent}
.toc a:hover{color:var(--text);text-decoration:none;border-left-color:var(--accent)}
.toc .lvl3 a{padding-left:28px;font-size:12.5px}
article{min-width:0;max-width:800px}
article>*:first-child{margin-top:0}
article h1{font-size:29px;font-weight:700;line-height:1.35;
letter-spacing:-.01em;margin:6px 0 22px}
article h2{font-size:21px;font-weight:700;line-height:1.4;
margin:40px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--border)}
article h3{font-size:17px;font-weight:600;line-height:1.45;margin:30px 0 10px}
article h4{font-size:15.5px;font-weight:600;margin:24px 0 8px}
article h5,article h6{font-size:14.5px;font-weight:600;margin:20px 0 8px}
article p{margin:0 0 16px}
article ul,article ol{margin:0 0 16px;padding-left:26px}
article li{margin:5px 0}
article li>ul,article li>ol{margin:5px 0 8px}
article strong{font-weight:700}
article code{background:var(--code-bg);border:1px solid var(--border);
border-radius:6px;padding:1px 6px;font:inherit;font-size:13.5px}
article pre{background:var(--code-bg);border:1px solid var(--border);
border-radius:12px;padding:16px 18px;overflow-x:auto;margin:0 0 18px;
line-height:1.65;box-shadow:var(--shadow)}
article pre code{background:none;border:none;padding:0;font-size:13.5px}
.table-wrap{overflow-x:auto;margin:0 0 18px;border:1px solid var(--border);
border-radius:12px;box-shadow:var(--shadow)}
article table{border-collapse:collapse;font-size:13.5px;line-height:1.6;
width:100%;min-width:56%}
article th,article td{padding:9px 14px;text-align:left;vertical-align:top;
border-bottom:1px solid var(--border)}
article th{background:var(--surface-2);font-weight:700;white-space:nowrap}
article tbody tr:nth-child(even){background:var(--surface)}
article tbody tr:last-child td{border-bottom:none}
article blockquote{margin:0 0 18px;padding:12px 18px;color:var(--muted);
background:var(--quote-bg);border-left:3px solid var(--accent);
border-radius:0 10px 10px 0}
article blockquote p:last-child{margin-bottom:0}
article img{max-width:100%;border-radius:10px;border:1px solid var(--border)}
article hr{border:none;border-top:1px solid var(--border);margin:32px 0}
article details{border:1px solid var(--border);border-radius:12px;
padding:12px 18px;margin:0 0 16px;background:var(--surface);
box-shadow:var(--shadow)}
article summary{cursor:pointer;font-weight:600}
article details[open] summary{margin-bottom:10px}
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
@media (max-width:900px){.layout{grid-template-columns:minmax(0,800px);
padding:28px 18px 56px}.toc{display:none}
.top-nav{gap:11px;font-size:12.5px}.top-nav a:nth-child(3){display:none}}
"""

_DOC_JS = """
(function(){
var STR=__STRINGS__;
var lang=localStorage.getItem('workbench-lang')==='en'?'en':'zh';
function apply(){
  document.documentElement.lang=lang==='en'?'en':'zh-CN';
  document.querySelectorAll('[data-i18n]').forEach(function(el){
    var v=STR[lang][el.getAttribute('data-i18n')];if(v)el.textContent=v;});
  var lb=document.getElementById('lang-toggle');
  if(lb)lb.textContent=STR[lang].lang;
  var tb=document.getElementById('theme-toggle');
  var dark=document.documentElement.dataset.theme==='dark'||
    (!document.documentElement.dataset.theme&&
     matchMedia('(prefers-color-scheme: dark)').matches);
  if(tb)tb.textContent=dark?STR[lang].light:STR[lang].dark;
}
var stored=localStorage.getItem('workbench-theme');
if(stored)document.documentElement.dataset.theme=stored;
document.getElementById('lang-toggle').onclick=function(){
  lang=lang==='en'?'zh':'en';
  localStorage.setItem('workbench-lang',lang);apply();};
document.getElementById('theme-toggle').onclick=function(){
  var dark=document.documentElement.dataset.theme==='dark'||
    (!document.documentElement.dataset.theme&&
     matchMedia('(prefers-color-scheme: dark)').matches);
  var next=dark?'light':'dark';
  document.documentElement.dataset.theme=next;
  localStorage.setItem('workbench-theme',next);apply();};
apply();
})();
"""


def _page_html(
    *,
    title: str,
    body: str,
    toc: list[tuple[int, str, str]],
    source_rel: str,
    prev_page: tuple[str, str] | None,
    next_page: tuple[str, str] | None,
) -> str:
    depth = len(PurePosixPath(doc_page_relpath(source_rel)).parts) - 1
    up = "../" * depth
    toc_items = "".join(
        f'<li class="lvl{level}"><a href="#{slug}">'
        f"{html.escape(text)}</a></li>"
        for level, text, slug in toc
        if level >= 2
    )
    toc_html = (
        f'<aside class="toc"><h2 data-i18n="toc">本页目录</h2>'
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
            f"{html.escape(page[1])}</a>"
        )

    import json

    js = _DOC_JS.replace(
        "__STRINGS__", json.dumps(_CHROME_STRINGS, ensure_ascii=False)
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · agent-starter</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Noto+Sans+SC:wght@400;600;700&display=swap" rel="stylesheet">
<style>{_DOC_CSS}</style>
</head>
<body>
<header class="site-header">
  <a class="brand" href="{up}index.html"><span class="brand-mark">AS</span>
  <span>agent-starter</span></a>
  <nav class="top-nav">
    <a href="{up}index.html" data-i18n="home">学习台</a>
    <a href="{up}mindmap/" data-i18n="mindmap">学习思维导图</a>
    <a href="{up}docs/README.html" data-i18n="docs">文档</a>
    <a href="https://github.com/code-chenxi/agent-starter" data-i18n="repo">仓库</a>
    <button id="lang-toggle" class="theme-toggle" type="button">EN</button>
    <button id="theme-toggle" class="theme-toggle" type="button">深色</button>
  </nav>
</header>
<div class="layout">
{toc_html}
<article>
<p class="crumb"><a href="{up}index.html" data-i18n="back">返回学习台</a>
 · {html.escape(source_rel)}
 · <a href="{_GITHUB_BLOB}{quote(source_rel)}" data-i18n="source">源文件</a></p>
{body}
<nav class="pager">{pager_link(prev_page, "prev")}{pager_link(next_page, "next")}</nav>
</article>
</div>
<script>{js}</script>
</body>
</html>
"""


def build_docs_site(
    docs_root: Path = _DOCS_ROOT, out_root: Path = _OUT_ROOT
) -> int:
    """Render all docs Markdown into ``out_root``; return page count."""
    md_files = sorted(
        p
        for p in docs_root.rglob("*.md")
        if "workbench" not in p.relative_to(docs_root).parts
    )
    # Title + sibling order per directory for prev/next.
    titles: dict[Path, str] = {}
    for path in md_files:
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

    if out_root.exists():
        shutil.rmtree(out_root)
    images: set[Path] = set()
    for path in md_files:
        rel = path.relative_to(_REPO_ROOT).as_posix()
        renderer = _Renderer(Path(rel))
        body = renderer.render(path.read_text(encoding="utf-8"))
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
        page = _page_html(
            title=titles[path],
            body=body,
            toc=renderer.toc,
            source_rel=rel,
            prev_page=prev_page,
            next_page=next_page,
        )
        target = out_root / PurePosixPath(
            doc_page_relpath(rel)[len("docs/"):]
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page, encoding="utf-8")
    for image in images:
        if not image.is_file():
            continue
        dest = out_root / image.relative_to(docs_root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(image, dest)
    return len(md_files)
