# 02 Installing AI Agent Skills

FastAPI provides an official skill for AI coding agents. It ships with the package, so its guidance stays in sync with the FastAPI version installed in your project and updates along with FastAPI when you upgrade it.

First create a standalone project and install FastAPI, then use [Library Skills](https://library-skills.io/) to install the skill:

```powershell
uv init ai-lab --bare
cd ai-lab
uv add "fastapi[standard]"
uvx library-skills --copy
```

## The Actual Windows Flow

The standalone-project flow is as follows (when creating it inside another uv project, add an empty workspace declaration to `pyproject.toml` so the skill is installed into the project's own `.agents`):

![Standalone project installation flow](assets/02-skills-0-independent.png)

`uv add` creates `.venv` and installs FastAPI; the skill is copied out of `.venv`. If FastAPI is not installed, you get the error `Target Python environment not found`.

After running `uvx library-skills --copy`, make your selections interactively:

![Select skills: press Space to select fastapi, Enter to confirm](assets/02-skills-1-select.png)

![Select the install target: Agents (.agents/skills)](assets/02-skills-2-target.png)

![Copy the Library Skills tool skill](assets/02-skills-3-copy-tool.png)

![Installation complete: Copied: fastapi](assets/02-skills-4-done.png)

## Why Add `--copy`

Without `--copy`, symlinks are created by default, which easily triggers permission errors on Windows:

![--copy avoids symlink permission errors](assets/02-skills-6-copy.png)

## Verifying the Installation

In the project directory (here, `ai-lab`), run:

```powershell
Test-Path .agents\skills\fastapi\SKILL.md
```

![Verifying the installation: Test-Path returns True](assets/02-skills-5-verify.png)

Returning `True` means the skill file is in the project and the installation succeeded; returning `False` means it did not install — go back and check `uv add` and `--copy`. Note the distinction between the two `Copied` messages:

- `Copied: library-skills`: only the tool's own skill description has been copied; it does not mean the FastAPI skill is installed.
- `Copied: fastapi (fastapi) -> .agents\skills\fastapi` plus `Installed 1 skill target(s).`: the FastAPI skill is installed.

## File Layout After Installation

```text
ai-lab/                      # uv 管理的 Python 项目
├── .agents/                 # AI 编程技能说明
│   └── skills/              # 技能目录
│       ├── fastapi/         # FastAPI 技能
│       │   └── SKILL.md     # 技能说明文件
│       └── library-skills/  # Library Skills 工具技能
├── .venv/                   # 项目 Python 环境
├── pyproject.toml           # 项目配置和依赖声明
└── uv.lock                  # 依赖版本锁定文件
```

## Quick Reference for Interpreting Results

| Terminal message | Meaning | Next step |
| --- | --- | --- |
| `new` | A skill awaiting installation was found | Select the skill and install target |
| `Target Python environment not found` | FastAPI is not installed; there is no `.venv` | Run `uv add "fastapi[standard]"` first, then rerun |
| `Skipped: fastapi` | The FastAPI skill was not installed | Check the reason; if it is symlink permissions, add `--copy` |
| `Copied: library-skills` | The tool skill has been copied | Continue and confirm the FastAPI result |
| `Copied: fastapi` | The FastAPI skill has been copied | Use `Test-Path` to check `SKILL.md` |
| `Test-Path` returns `True` | The skill file exists | Installation complete |

The `Filter:` in the skill list is a filter box; leave it empty when there is only one skill. Besides `Agents (.agents/skills)`, the install targets also include `Claude Code (.claude/skills)`; move with the arrow keys and select with Space when needed.
