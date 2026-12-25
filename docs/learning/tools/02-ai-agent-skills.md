# 02 安装 AI Agent 技能

FastAPI 为 AI coding agent 提供了一个官方 skill。它随包一起提供，因此它的指导会与你项目中安装的 FastAPI 版本保持一致，并在你更新 FastAPI 时随之更新。

在你的项目中安装 FastAPI 后，你可以使用 [Library Skills](https://library-skills.io/) 安装该 skill：

```powershell
uv sync
uvx library-skills --copy
Test-Path .agents\skills\fastapi
```

## Windows 实际流程

先在项目目录运行 `uv sync`：它会创建 `.venv` 并按 `pyproject.toml` 安装 FastAPI，技能是从 `.venv` 里拷出来的。没先 sync 会报 `Target Python environment not found`、找不到技能。

项目要是独立项目，不要被上级目录的 uv workspace 收编（`ai-lab/pyproject.toml` 里声明空 workspace：`[tool.uv.workspace]` + `members = []`）。否则技能会装到工作区根目录的 `.agents`，而不是项目自己的 `.agents`。

然后运行 `uvx library-skills --copy`，交互式选择：

1. 空格选中 `fastapi`，回车确认。

![空格选中 fastapi，回车确认](assets/02-skills-1-select.png)

图：空格选中 fastapi，回车确认

2. 安装目标选 `Agents (.agents/skills)`，回车确认。

![安装目标选 Agents (.agents/skills)，回车确认](assets/02-skills-2-target.png)

图：安装目标选 Agents (.agents/skills)，回车确认

3. 询问是否复制 Library Skills 工具技能，选 `Copy Library Skills tool skill`，回车确认。

![选 Copy Library Skills tool skill，回车确认](assets/02-skills-3-copy-tool.png)

图：选 Copy Library Skills tool skill，回车确认

4. 完成，输出 `Copied: fastapi (fastapi) -> .agents\skills\fastapi`。

![安装完成，Copied 到 .agents/skills/fastapi](assets/02-skills-4-done.png)

图：安装完成，Copied 到 .agents/skills/fastapi
