# 02 安装 AI Agent 技能

FastAPI 为 AI coding agent 提供了一个官方 skill。它随包一起提供，因此它的指导会与你项目中安装的 FastAPI 版本保持一致，并在你更新 FastAPI 时随之更新。

在你的项目中安装 FastAPI 后，你可以使用 [Library Skills](https://library-skills.io/) 安装该 skill：

```powershell
uvx library-skills --copy
Test-Path .agents\skills\fastapi
```

## Windows 实际流程

在项目目录（已安装 FastAPI）运行 `uvx library-skills --copy`，交互式选择：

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

详细排障见参考文档：[FastAPI 技能安装与排障（Windows）](https://code-chenxi.github.io/agent-starter/docs/learning/reference/windows-fastapi-setup/02-fastapi-skills-install-troubleshoot-windows.html)。
