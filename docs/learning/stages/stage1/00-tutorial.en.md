# Tutorial - User Guide

Learning index: [Tutorial - User Guide 00-tutorial](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/ (MIT license)

## Goals for this section

- Be able to create a project with uv and install FastAPI
- Be able to run an example with `uv run fastapi dev` and open `/docs`
- Be able to install the official FastAPI AI Agent skill
- Know that after the tutorial you can go on to read the Advanced User Guide


This tutorial shows you how to use **FastAPI** with most of its features, step by step.

Each section gradually builds on the previous ones, but it's structured to separate topics, so that you can go directly to any specific one to solve your specific API needs.

It is also built to work as a future reference, so you can come back and see exactly what you need.

## Run the code { #run-the-code }

All the code blocks can be copied and used directly (they are actually tested Python files).

To run any of the examples, copy the code to a file `main.py`, and start `fastapi dev` with `uv run`:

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

**It is highly encouraged** that you write or copy the code, edit it and run it locally.

Using it in your editor is what really shows the benefits of FastAPI, with very little code you get all the type checks, auto-completion, etc.

---

## Install FastAPI { #install-fastapi }

The first step is to set up your project and add FastAPI.

Install [`uv`](../../tools/01-uv-install.en.md), then create a project and add FastAPI:

```console
$ uv init awesome-project --bare
$ cd awesome-project
$ uv add "fastapi[standard]"

---> 100%
```

`uv add` will create the project's virtual environment in `.venv`, add FastAPI to `pyproject.toml`, and create `uv.lock` so that the same package versions can be installed later.

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">uv init</span> <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">awesome-project</span> <span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">--bare</span><br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">cd</span> <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">awesome-project</span><br>
<span style="border:2.5px dashed #ec4899;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(236,72,153,.16);color:#ec4899">uv add</span> "fastapi[standard]"
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">uv init</b>: creates a new Python project.</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">awesome-project</b>: creates the project in a new directory with this name.</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">--bare</b>: creates only a minimal <code>pyproject.toml</code> file, without generating a sample <code>main.py</code>, <code>README.md</code> or other files. You will create the application files yourself in the following steps of this tutorial.</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">cd</b> <b style="color:#22c55e">awesome-project</b>: enters the new project directory before adding FastAPI.</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">uv</b>: uses a compatible Python version already installed on the system, or downloads one if needed.</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #ec4899;border-radius:5px;margin-top:4px;background:rgba(236,72,153,.25)"></span><span><b style="color:#ec4899">uv add</b>: selects compatible versions of FastAPI and all the packages FastAPI depends on. It records the exact versions in <code>uv.lock</code>, so that the same package versions can be installed later on another computer or when deploying the application.</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #ec4899;border-radius:5px;margin-top:4px;background:rgba(236,72,153,.25)"></span><span><b style="color:#ec4899">Locking project dependencies</b>: creating or updating this file is called<a href="https://docs.astral.sh/uv/concepts/projects/sync/" target="_blank" rel="noreferrer"><b>locking</b> the project dependencies</a>. <code>uv</code> does this automatically when you add packages.</span></div>
</div>
</div>

<details class="fold-quote"><summary>FastAPI installation options</summary>

When you install with `uv add "fastapi[standard]"`, it comes with some default optional standard dependencies, including `fastapi-cloud-cli`, which lets you deploy to [FastAPI Cloud](https://fastapicloud.com).

If you don't want to install these optional dependencies, you can instead install `uv add fastapi`.

If you want to install the standard dependencies but without `fastapi-cloud-cli`, you can install with `uv add "fastapi[standard-no-fastapi-cloud-cli]"`.

</details>

<details class="fold-quote"><summary>Using pip instead</summary>

If you prefer to manage your virtual environment and packages manually, create and activate a virtual environment, then install FastAPI with `pip install "fastapi[standard]"`.

Read the [virtual environments guide](https://fastapi.tiangolo.com/virtual-environments/) for detailed steps.

</details>

## AI Agent skills { #ai-agent-skills }

FastAPI provides an official skill for AI coding agents. It ships with the package, so its guidance stays in sync with the version of FastAPI installed in your project, and updates when you update FastAPI.

After installing FastAPI in your project, you can install the skill using [Library Skills](https://library-skills.io/):

```bash
uvx library-skills
```

> **Note**
>
> `uvx` is an alias for `uv tool run`. It runs Library Skills in a temporary, isolated environment, while Library Skills scans the packages installed in your project.

The skill is compatible with Codex, Claude Code, Cursor, GitHub Copilot, Gemini CLI, Pi, OpenCode, and most other coding agents. For Claude Code, when asked where to install the skill, choose `.claude/skills`.

For more details, see [Developing with AI](../stage2/38-ai-development.en.md).

On-site docs: [Installing AI Agent skills](../../tools/02-ai-agent-skills.en.md)

## Advanced User Guide { #advanced-user-guide }

After this **Tutorial - User Guide** you can read the **Advanced User Guide**.

The **Advanced User Guide** builds on this tutorial, uses the same concepts, and teaches you some extra features.

But you should read the **Tutorial - User Guide** first (what you are reading right now).

The tutorial is designed so that you can build a complete application with just the **Tutorial - User Guide**, and then extend it in different ways, depending on your needs, using some of the additional concepts from the **Advanced User Guide**.

## Summary

In one sentence: **the tutorial is organized by "where parameters come from", and the documentation trio (`/docs`, `/redoc`, `/openapi.json`) is your go-to verification tool**. For each section, first read the official page, then run the accompanying example, and finally compare with agent-starter.
