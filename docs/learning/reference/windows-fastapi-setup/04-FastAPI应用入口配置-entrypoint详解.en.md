# FastAPI Application Entrypoint Configuration: Entrypoint in Detail

- Date compiled: 2026-12-07.
- Applicable environment: Windows, PowerShell, uv, FastAPI.
- Current project: `D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab`.
- Content of this document: Explains `main:app`, where the configuration goes, and the relationship between auto-discovery and explicit configuration.
- Official basis: [Configure the app entrypoint in pyproject.toml](https://fastapi.tiangolo.com/zh/tutorial/first-steps/#configure-the-app-entrypoint-in-pyproject-toml).

## 1. What Entrypoint Means

`entrypoint` is the "application entry point"; its role is to tell the FastAPI startup tool: **at startup, which Python module to look in for the application object.**

For the current project:

```text
ai-lab/
├── main.py
├── pyproject.toml
└── uv.lock
```

`main.py` contains:

```python
from fastapi import FastAPI

app = FastAPI()
```

That is, a FastAPI object named `app` is created in the `main.py` file. So the entrypoint configuration is written as:

```toml
[tool.fastapi]
entrypoint = "main:app"
```

## 2. Breaking Down main:app

| Part | Meaning in the current project |
| --- | --- |
| `main` | The Python module name, corresponding to `main.py` in the root directory; the `.py` suffix is not written here |
| `:` | Separates the module name and the object name |
| `app` | The variable name in `main.py`, corresponding to `app = FastAPI()` |

`main:app` is equivalent to telling the startup tool:

```python
from main import app
```

So the startup tool knows to take `app` out of `main.py` and then use this application object to serve the API.

The `main` and `app` here must correspond to the code. If you later change the file name or the application variable name, the entrypoint configuration must be adjusted accordingly.

## 3. Where This Configuration Goes

Edit `pyproject.toml` in the project root directory:

```text
D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab\pyproject.toml
```

Keep the existing project configuration and append `[tool.fastapi]` and `entrypoint` after it. The complete example matches the project configuration read when this document was compiled:

```toml
[project]
name = "ai-lab"
version = "0.1.0"
requires-python = ">=3.13"
dependencies = [
    "fastapi[standard]>=0.165.2",
]
[tool.fastapi]
entrypoint = "main:app"
```

The roles of the two parts are:

| Configuration section | Purpose |
| --- | --- |
| `[project]` | Project name, version, Python version requirement, and dependencies |
| `[tool.fastapi]` | Configuration used by the FastAPI tool; here it specifies the application entrypoint |

`[tool.fastapi]` and `[project]` are two separate configuration sections. Just write the entrypoint under `[tool.fastapi]`.

## 4. How to Start After Configuring

In PowerShell, enter the project root directory; the startup command remains:

```powershell
cd 'D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab'
uv run fastapi dev
```

What the configuration changes is that the FastAPI tool explicitly knows the entrypoint is `main:app`; there is no need to change the everyday startup command.

## 5. Why It Ran Before Without Configuration

The screenshot of the first startup earlier already showed:

```text
Using import string: main:app (auto-discovered)
```

`auto-discovered` means the tool automatically found `app` in `main.py`.

| Method | Situation in the current project |
| --- | --- |
| Auto-discovery | Initially there was no explicitly configured entrypoint, and the CLI had already automatically found `main:app` |
| Explicit configuration | Writing `entrypoint = "main:app"` in `pyproject.toml` |

When this document was compiled, the actual `pyproject.toml` already had `[tool.fastapi]` and `entrypoint = "main:app"`, so there is no need to append the same configuration section again.

## 6. Screenshot of the Earlier Explanation

The image below is the explanatory screenshot provided this time, illustrating the application object, the entrypoint configuration, and the correspondence of `main:app`. The complete copyable configuration and explanation are organized in the preceding text.

![Explanatory screenshot of the entrypoint application entry and the main:app correspondence](../images/04-entrypoint-01-应用入口说明.png)

## 7. Related Documents and Official Links

- [Official: Configure the app entrypoint in pyproject.toml](https://fastapi.tiangolo.com/zh/tutorial/first-steps/#configure-the-app-entrypoint-in-pyproject-toml)
- [Local: FastAPI First Steps and ai-lab Local Hands-On](10-FastAPI官方教程练习截图.en.md)
- [Local: VS Code Python Extension and Environment Configuration](03-VSCode安装Python扩展与环境配置.en.md)
- [Next: FastAPI Cloud Deployment Hands-On](05-FastAPICloud云部署实操-ai-lab.en.md)
