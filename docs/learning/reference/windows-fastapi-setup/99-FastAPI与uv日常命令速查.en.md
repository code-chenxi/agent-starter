# FastAPI and uv Daily Commands Cheat Sheet

- Date compiled and locally verified: 2026-12-08 (Asia/Shanghai).
- Applicable environment: Windows / PowerShell / uv / ai-lab.
- Numbering convention: The daily commands cheat sheet uses number `99`, placed after the knowledge notes; knowledge notes continue numbering from `09` afterwards.
- Command scope: FastAPI commands are responsible for starting the web service; uv commands are responsible for the project environment, dependencies, and command execution.

## 1. Starting Each Day: Enter the Directory and Start

In PowerShell, run:

```powershell
cd 'D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab'
uv run fastapi dev
```

After the service is running, visit in the browser:

| Address | Purpose |
| --- | --- |
| [http://127.0.0.1:8000/](http://127.0.0.1:8000/) | Root endpoint; the response depends on the current code |
| [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Swagger UI; view and send API requests |
| [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc) | ReDoc API documentation |
| [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json) | OpenAPI API description |

`uv run` runs the following command using the project environment; in daily use there is usually no need to manually activate `.venv` first.

To stop the service: press `Ctrl+C` in the terminal running the service. Development mode watches for code changes and automatically reloads; after modifying ordinary endpoint code there is generally no need to restart manually.

## 2. FastAPI Startup Commands

Choose from the following commands as needed; do not start multiple services on the same port at the same time.

| Command | Purpose |
| --- | --- |
| `uv run fastapi dev` | Start the development service; default address `127.0.0.1:8000`, with auto-reload enabled |
| `uv run fastapi dev main.py` | Explicitly specify the code file |
| `uv run fastapi dev --entrypoint main:app` | Explicitly specify the module and application object |
| `uv run fastapi dev --port 8001` | Use port 8001 instead |
| `uv run fastapi dev --host 0.0.0.0 --port 8000` | Listen on all network interfaces of this machine |
| `uv run fastapi run` | Run in production mode; listens on `0.0.0.0:8000` by default, without auto-reload |
| `uv run fastapi run --workers 4` | Production mode with 4 worker processes; choose the number according to resources and deployment approach |

`0.0.0.0` means listening on all network interfaces. You yourself can access `127.0.0.1` on this machine; other devices need to use this computer's actual LAN IP, and the network and firewall must allow access.

`fastapi run` provides a production-mode way to start the service; continuous running, process restarts, HTTPS, etc. remain the responsibility of the actual deployment solution.

### Why the Current Project Does Not Need main.py Written Every Time

`ai-lab/pyproject.toml` is already configured with:

```toml
[tool.fastapi]
entrypoint = "main:app"
```

`main` corresponds to the `main.py` module, and `app` corresponds to the FastAPI application object in that file. Therefore, just run `uv run fastapi dev` directly.

When practicing with other modules, you can explicitly specify the entrypoint; for example, first save the practice code as `path_params_demo.py`, then run:

```powershell
uv run fastapi dev --entrypoint path_params_demo:app --port 8001
```

This command requires `app` to be defined in the practice file. At that point the browser must also visit `http://127.0.0.1:8001`, and the documentation address likewise uses port 8001.

## 3. Installing and Managing Dependencies

The following commands modify the project configuration, lock file, or virtual environment according to their purpose; they do not all need to be run every day.

| Command | Purpose |
| --- | --- |
| `uv add "fastapi[standard]"` | Add FastAPI and its standard extras to a new project, including the common CLI and service runtime dependencies |
| `uv sync` | Synchronize the environment according to the project configuration and lock results; updates the lock file when necessary |
| `uv sync --locked` | Requires the lock file to be consistent with the project; errors when the lock file would need updating, suitable for scenarios where implicit lock-file changes should be avoided |
| `uv add httpx` | Add the HTTP client dependency |
| `uv remove httpx` | Remove that dependency declaration from the project and synchronize the environment; it may remain installed if other dependencies still need it |
| `uv add --dev pytest` | Add a development dependency, e.g. the testing tool pytest |
| `uv tree` | View the project dependency tree |

`ai-lab` already has FastAPI installed; daily startup does not require running `uv add "fastapi[standard]"` again.

After pulling an existing project from Git, usually first enter the project directory and run `uv sync`, then run `uv run fastapi dev`. By default `uv sync` removes environment packages not retained by project dependencies, so packages the project needs should be managed through `uv add`.

## 4. Running Scripts, Checking Versions and Help

```powershell
# 查看 uv 版本
uv --version

# 查看项目 Python 版本
uv run python --version

# 查看项目解释器位置
uv run python -c "import sys; print(sys.executable)"

# 查看已安装的 FastAPI 版本
uv run python -c "import fastapi; print(fastapi.__version__)"

# 运行普通 Python 脚本，需要先存在该文件
uv run python async_demo.py

# 查看 FastAPI 命令帮助
uv run fastapi --help
uv run fastapi dev --help
uv run fastapi run --help

# 查看 uv 命令帮助
uv --help
uv sync --help
uv add --help
```

If `main.py` only defines `app` and routes, running `uv run python main.py` only executes those Python definitions and does not automatically start a web service. To start the existing project, use `uv run fastapi dev`.

## 5. Handling Common Situations

| Situation | Handling approach |
| --- | --- |
| Port 8000 is already used by another service | Stop the corresponding service, or run `uv run fastapi dev --port 8001` |
| Code changes did not take effect | Check whether it is development mode, whether the terminal shows exceptions, and whether the browser visited the correct port |
| The system cannot find the `fastapi` command | Use `uv run fastapi --help` in the project directory; check whether the project includes the `fastapi[standard]` dependency |
| Application import failure | Check the current directory, module name, `app` object name, and the actual exception in the terminal |
| Unsure which Python environment is in use | Run `uv run python -c "import sys; print(sys.executable)"` |
| Missing dependencies after pulling code from the repository | Run `uv sync` in the project directory |

To view the listening status of a port in PowerShell:

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen
```

The `OwningProcess` in the returned record is the process ID. When there is no listening record, the command may report that no matching object was found. First confirm the process's purpose, then decide whether to stop it; do not directly terminate an unknown process.

## 6. Official Materials and Related Notes

- [FastAPI official: FastAPI CLI](https://fastapi.tiangolo.com/fastapi-cli/)
- [FastAPI CLI official source code and options](https://github.com/fastapi/fastapi-cli/blob/master/src/fastapi_cli/cli.py)
- [uv official: Working on projects](https://docs.astral.sh/uv/guides/projects/)
- [uv official: Command reference](https://docs.astral.sh/uv/reference/cli/)
- [01-uv Installation and Updates](01-uv安装与更新-Windows.en.md)
- [04-FastAPI Application Entrypoint Configuration in Detail](04-FastAPI应用入口配置-entrypoint详解.en.md)
- [03-FastAPI Official Tutorial: Path Parameters](10-FastAPI官方教程练习截图.en.md)

The FastAPI startup parameters in this document have been checked against the project's local CLI help, and the uv sync options have been checked against local help. Dependency add/remove and production service startup commands serve as operational references and are not automatically executed when compiling these notes.
