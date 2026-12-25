# 教程-用户指南

清单：[阶段1 00-tutorial](../../fastapi-prerequisites.md#阶段-1教程-用户指南)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/（MIT 许可）

## 本节目标

- 会用 uv 创建项目并安装 FastAPI
- 会用 `uv run fastapi dev` 运行示例并打开 `/docs`
- 会安装 FastAPI 官方 AI Agent 技能
- 知道教程之后可继续读进阶用户指南


本教程将一步步向你展示如何使用 **FastAPI** 的绝大部分特性。

各个章节的内容循序渐进，但是又围绕着单独的主题，所以你可以直接跳转到某个章节以解决你的特定 API 需求。

本教程同样可以作为将来的参考手册，所以你可以随时回到本教程并查阅你需要的内容。

## 运行代码 { #run-the-code }

所有代码片段都可以复制后直接使用（它们实际上是经过测试的 Python 文件）。

要运行任何示例，请将代码复制到 `main.py` 文件中，然后使用 `uv run` 启动 `fastapi dev`：

```console
$ uv run fastapi dev

   FastAPI   Starting development server 🚀

             Searching for package file structure from directories
             with __init__.py files
             Importing from /home/user/code/awesomeapp

    module   🐍 main.py

      code   Importing the FastAPI app object from the module with
             the following code:

             from main import app

       app   Using import string: main:app

    server   Server started at http://127.0.0.1:8000
    server   Documentation at http://127.0.0.1:8000/docs

       tip   Running in development mode, for production use:
             fastapi run

             Logs:

      INFO   Will watch for changes in these directories:
             ['/home/user/code/awesomeapp']
      INFO   Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C
             to quit)
      INFO   Started reloader process [383138] using WatchFiles
      INFO   Started server process [383153]
      INFO   Waiting for application startup.
      INFO   Application startup complete.
```

**强烈建议**你在本地编写或复制代码，对其进行编辑并运行。

在编辑器中使用 FastAPI 会真正地展现出它的优势：只需要编写很少的代码，所有的类型检查，代码补全等等。

---

## 安装 FastAPI { #install-fastapi }

第一步是设置你的项目并添加 FastAPI。

安装 [`uv`](../../tools/01-uv-install.md)，然后创建一个项目并添加 FastAPI：

```console
$ uv init awesome-project --bare
$ cd awesome-project
$ uv add "fastapi[standard]"

---> 100%
```

`uv add` 会在 `.venv` 中创建项目的虚拟环境，将 FastAPI 添加到 `pyproject.toml`，并创建 `uv.lock`，以便稍后可以安装相同的包版本。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">uv init</span> <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">awesome-project</span> <span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">--bare</span><br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">cd</span> <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">awesome-project</span><br>
<span style="border:2.5px dashed #ec4899;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(236,72,153,.16);color:#ec4899">uv add</span> "fastapi[standard]"
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">uv init</b>：创建一个新的 Python 项目。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">awesome-project</b>：在一个使用此名称的新目录中创建项目。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">--bare</b>：只创建最小的 <code>pyproject.toml</code> 文件，不生成示例 <code>main.py</code>、<code>README.md</code> 或其他文件。你将在本教程的后续步骤中自己创建应用程序文件。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">cd</b> <b style="color:#22c55e">awesome-project</b>：会在添加 FastAPI 之前进入新的项目目录。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">uv</b>：会使用系统中已安装的兼容 Python 版本，或者在需要时下载一个。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #ec4899;border-radius:5px;margin-top:4px;background:rgba(236,72,153,.25)"></span><span><b style="color:#ec4899">uv add</b>：会选择 FastAPI 以及 FastAPI 依赖的所有包的兼容版本。它会把确切版本记录到 <code>uv.lock</code> 中，从而可以稍后在另一台计算机上或部署应用程序时安装相同的包版本。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #ec4899;border-radius:5px;margin-top:4px;background:rgba(236,72,153,.25)"></span><span><b style="color:#ec4899">锁定项目依赖项</b>：创建或更新此文件称为<a href="https://docs.astral.sh/uv/concepts/projects/sync/" target="_blank" rel="noreferrer"><b>锁定</b>项目依赖项</a>。当你添加包时，<code>uv</code> 会自动执行此操作。</span></div>
</div>
</div>

<details class="fold-quote"><summary>FastAPI 安装选项</summary>

当你使用 `uv add "fastapi[standard]"` 安装时，它会附带一些默认的可选标准依赖项，其中包括 `fastapi-cloud-cli`，它可以让你部署到 [FastAPI Cloud](https://fastapicloud.com)。

如果你不想安装这些可选依赖，可以选择安装 `uv add fastapi`。

如果你想安装标准依赖但不包含 `fastapi-cloud-cli`，可以使用 `uv add "fastapi[standard-no-fastapi-cloud-cli]"` 安装。

</details>

<details class="fold-quote"><summary>改用 pip</summary>

如果你更喜欢手动管理虚拟环境和包，请创建并激活一个虚拟环境，然后使用 `pip install "fastapi[standard]"` 安装 FastAPI。

阅读[虚拟环境指南](https://fastapi.tiangolo.com/zh/virtual-environments/)了解详细步骤。

</details>

## AI Agent 技能 { #ai-agent-skills }

FastAPI 为 AI coding agent 提供了一个官方 skill。它随包一起提供，因此它的指导会与你项目中安装的 FastAPI 版本保持一致，并在你更新 FastAPI 时随之更新。

在你的项目中安装 FastAPI 后，你可以使用 [Library Skills](https://library-skills.io/) 安装该 skill：

```bash
uvx library-skills
```

> **注意**
>
> `uvx` 是 `uv tool run` 的别名。它会在一个临时、隔离的环境中运行 Library Skills，同时 Library Skills 会扫描你项目中安装的包。

该 skill 与 Codex、Claude Code、Cursor、GitHub Copilot、Gemini CLI、Pi、OpenCode 以及大多数其他 coding agent 兼容。对于 Claude Code，当被询问要将该 skill 安装到哪里时，选择 `.claude/skills`。

更多详情请参阅[使用 AI 开发](../stage2/38-ai-development.md)。

站内文档：[安装 AI Agent 技能](../../tools/02-ai-agent-skills.md)

## 进阶用户指南 { #advanced-user-guide }

在本**教程-用户指南**之后，你可以阅读**进阶用户指南**。

**进阶用户指南**以本教程为基础，使用相同的概念，并教授一些额外的特性。

但是你应该先阅读**教程-用户指南**（即你现在正在阅读的内容）。

教程经过精心设计，使你可以仅通过**教程-用户指南**来开发一个完整的应用程序，然后根据你的需要，使用**进阶用户指南**中的一些其他概念，以不同的方式来扩展它。

## 总结

一句话：**教程按「参数从哪来」组织，文档三件套（/docs、/redoc、/openapi.json）是随身查证工具**。学每节先看官方页、再跑配套示例、最后对照 agent-starter。
