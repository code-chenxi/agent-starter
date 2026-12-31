# Developing with AI

Learning index: [Advanced User Guide 38-ai-development](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/ai-development/ (MIT License)

## Objectives for This Section

- Be able to install the official FastAPI skill with uvx library-skills
- Be able to install the skill for an agent or Claude Code with a non-interactive command
- Be able to configure the app entrypoint in pyproject.toml for tools to discover
- Know to use fastapi dev for local development and fastapi run for production
- Know that generating an SDK and deploying are covered in the corresponding sections and fastapi deploy respectively

The FastAPI Python package ships with an official **agent skill** that provides guidance for the version installed in your project.

## Install the Skill { #install-the-skill }

After [installing FastAPI](https://fastapi.tiangolo.com/tutorial/index/#install-fastapi), run [Library Skills](https://library-skills.io/use/) in your project directory:

```bash
uvx library-skills
```

Select the FastAPI skill, and choose `.agents/skills` for Codex and most agents, or `.claude/skills` for Claude Code. You can also select both.

After that, your agent will automatically be able to use the skill when working with FastAPI code.

### Install Without Prompts { #install-without-prompts }

For agents and scripts, you can use the following command to select the FastAPI skill without interactive prompts:

```bash
uvx library-skills install --skill fastapi --yes
```

For Claude Code, add `--claude` to also install the skill into `.claude/skills`:

```bash
uvx library-skills install --skill fastapi --yes --claude
```

## Configure Your App { #configure-your-app }

Configure the [app entrypoint](https://fastapi.tiangolo.com/fastapi-cli/#configure-the-app-entrypoint-in-pyproject-toml) in `pyproject.toml` so FastAPI tools can find your app:

```toml
[tool.fastapi]
entrypoint = "main:app"
```

Use your app's module name and variable name. Here, `main:app` refers to the `app` object in `main.py`.

## Run Your App { #run-your-app }

Use the [FastAPI CLI](https://fastapi.tiangolo.com/fastapi-cli/) for local development:

```bash
uv run fastapi dev
```

In production, use `uv run fastapi run`.

## Generate an SDK { #generate-an-sdk }

For frontend and API client development, see [Generate SDKs](https://fastapi.tiangolo.com/advanced/generate-clients/).

## Deploy Your App { #deploy-your-app }

To deploy to [FastAPI Cloud](https://fastapi.tiangolo.com/deployment/fastapicloud/), the official managed deployment platform from the FastAPI team, run:

```bash
uv run fastapi deploy
```

You can also [deploy manually](https://fastapi.tiangolo.com/deployment/manually/) to other cloud providers or your own server.

## Agent Plugins { #agent-plugins }

The [FastAPI Cloud plugins for Codex and Claude Code](https://fastapicloud.com/docs/other-resources/coding-agent-plugins/) include guidance for creating projects and using the library skills shipped with dependencies. These plugins are useful even if you don't use FastAPI Cloud.

They also cover FastAPI Cloud deployment, logs, and environment variables.
