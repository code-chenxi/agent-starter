# FastAPI 与 uv 日常命令速查

- 整理与本机核验日期：2026-12-08（Asia/Shanghai）。
- 适用环境：Windows / PowerShell / uv / ai-lab。
- 编号约定：日常命令速查使用 `99` 号，排在知识笔记后面；知识笔记后续从 `09` 继续编号。
- 命令范围：FastAPI 命令负责启动 Web 服务，uv 命令负责项目环境、依赖和命令执行。

## 一、每天开始：进入目录并启动

在 PowerShell 中执行：

```powershell
cd 'D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab'
uv run fastapi dev
```

服务运行后，在浏览器访问：

| 地址 | 用途 |
| --- | --- |
| [http://127.0.0.1:8000/](http://127.0.0.1:8000/) | 根接口，响应取决于当前代码 |
| [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Swagger UI，可查看和发送接口请求 |
| [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc) | ReDoc 接口文档 |
| [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json) | OpenAPI 接口描述 |

`uv run` 会使用项目环境运行后面的命令，日常使用时通常无需先手动激活 `.venv`。

停止服务：在运行服务的终端按 `Ctrl+C`。开发模式会监听代码变更并自动重新加载，修改普通接口代码后一般无需手动重启。

## 二、FastAPI 启动命令

下列命令按需任选，不要同时在相同端口启动多个服务。

| 命令 | 用途 |
| --- | --- |
| `uv run fastapi dev` | 启动开发服务，默认地址为 `127.0.0.1:8000`，启用自动重新加载 |
| `uv run fastapi dev main.py` | 明确指定代码文件 |
| `uv run fastapi dev --entrypoint main:app` | 明确指定模块与应用对象 |
| `uv run fastapi dev --port 8001` | 改用 8001 端口 |
| `uv run fastapi dev --host 0.0.0.0 --port 8000` | 监听本机所有网络接口 |
| `uv run fastapi run` | 使用生产模式运行，默认监听 `0.0.0.0:8000`，不自动重新加载 |
| `uv run fastapi run --workers 4` | 生产模式使用 4 个工作进程；按资源和部署方式选择数量 |

`0.0.0.0` 表示监听所有网络接口。自己在本机可访问 `127.0.0.1`，其他设备要使用这台电脑的实际局域网 IP，并确保网络和防火墙允许访问。

`fastapi run` 提供生产模式的服务启动方式；持续运行、进程重启和 HTTPS 等仍由实际部署方案负责。

### 当前项目为什么不用每次写 main.py

`ai-lab/pyproject.toml` 已配置：

```toml
[tool.fastapi]
entrypoint = "main:app"
```

`main` 对应 `main.py` 模块，`app` 对应该文件中的 FastAPI 应用对象。因此直接执行 `uv run fastapi dev` 即可。

练习其他模块时，可明确指定入口，例如先将练习代码保存为 `path_params_demo.py`，再执行：

```powershell
uv run fastapi dev --entrypoint path_params_demo:app --port 8001
```

这个命令要求练习文件中定义了 `app`。此时浏览器也要访问 `http://127.0.0.1:8001`，文档地址同样使用 8001 端口。

## 三、安装和管理依赖

以下命令会按用途修改项目配置、锁文件或虚拟环境，不是每天都要全部执行。

| 命令 | 用途 |
| --- | --- |
| `uv add "fastapi[standard]"` | 新项目添加 FastAPI 及标准附加依赖，包含常用 CLI 和服务运行依赖 |
| `uv sync` | 按项目配置和锁定结果同步环境；必要时会更新锁文件 |
| `uv sync --locked` | 要求锁文件与项目一致；需要更新锁文件时会报错，适合希望避免隐式改锁文件的场景 |
| `uv add httpx` | 添加 HTTP 客户端依赖 |
| `uv remove httpx` | 移除项目中的该依赖声明并同步环境；其他依赖仍需要它时可能保留安装 |
| `uv add --dev pytest` | 添加开发依赖，例如测试工具 pytest |
| `uv tree` | 查看项目依赖树 |

`ai-lab` 已安装 FastAPI，日常启动无需再次执行 `uv add "fastapi[standard]"`。

从 Git 拉取已有项目后，通常先进入项目目录运行 `uv sync`，再执行 `uv run fastapi dev`。`uv sync` 默认会移除未被项目依赖保留的环境包，因此项目需要的包应通过 `uv add` 管理。

## 四、运行脚本、查看版本和帮助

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

如果 `main.py` 仅定义了 `app` 和路由，执行 `uv run python main.py` 只会运行这些 Python 定义，不会自动启动 Web 服务。启动现有项目使用 `uv run fastapi dev`。

## 五、常见情况怎么处理

| 情况 | 处理方式 |
| --- | --- |
| 8000 端口已被其他服务使用 | 停止对应服务，或执行 `uv run fastapi dev --port 8001` |
| 修改代码后没有生效 | 检查是否为开发模式、终端是否有异常，以及浏览器是否访问了正确端口 |
| 系统找不到 `fastapi` 命令 | 在项目目录使用 `uv run fastapi --help`；检查项目是否包含 `fastapi[standard]` 依赖 |
| 应用导入失败 | 检查当前目录、模块名、`app` 对象名，以及终端中的实际异常 |
| 不确定使用哪个 Python 环境 | 执行 `uv run python -c "import sys; print(sys.executable)"` |
| 从仓库拉取代码后缺少依赖 | 在项目目录执行 `uv sync` |

在 PowerShell 查看某个端口的监听情况：

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen
```

返回记录中的 `OwningProcess` 是进程 ID。没有监听记录时，命令可能报告找不到匹配对象。先确认进程用途，再决定是否停止，不要直接结束不明进程。

## 六、官方资料和关联笔记

- [FastAPI 官方：FastAPI CLI](https://fastapi.tiangolo.com/fastapi-cli/)
- [FastAPI CLI 官方源码与选项](https://github.com/fastapi/fastapi-cli/blob/master/src/fastapi_cli/cli.py)
- [uv 官方：使用项目](https://docs.astral.sh/uv/guides/projects/)
- [uv 官方：命令参考](https://docs.astral.sh/uv/reference/cli/)
- [01-uv 安装与更新](01-uv安装与更新-Windows-20261207.md)
- [04-FastAPI 应用入口配置详解](04-FastAPI入口配置-entrypoint详解-20261207.md)
- [03-FastAPI 官方教程：路径参数](../01-guides/03-FastAPI官方教程-路径参数.md)

本文中的 FastAPI 启动参数已核对项目本机 CLI 帮助，uv 同步选项已核对本机帮助。依赖增删和生产服务启动命令作为操作参考，不在整理笔记时自动执行。
