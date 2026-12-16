# FastAPI 应用入口配置：entrypoint 详解

- 整理日期：2026-12-07。
- 适用环境：Windows、PowerShell、uv、FastAPI。
- 当前项目：`D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab`。
- 本文内容：解释 `main:app`、配置放在哪里，以及自动发现和显式配置的关系。
- 官方依据：[在 pyproject.toml 中配置应用 entrypoint](https://fastapi.tiangolo.com/zh/tutorial/first-steps/#configure-the-app-entrypoint-in-pyproject-toml)。

## 一、entrypoint 是什么意思

`entrypoint` 就是“应用入口”，作用是告诉 FastAPI 启动工具：**启动时，到哪个 Python 模块里找到应用对象。**

对于当前项目：

```text
ai-lab/
├── main.py
├── pyproject.toml
└── uv.lock
```

`main.py` 中有：

```python
from fastapi import FastAPI

app = FastAPI()
```

也就是在 `main.py` 文件中创建了一个名为 `app` 的 FastAPI 对象。因此入口配置写成：

```toml
[tool.fastapi]
entrypoint = "main:app"
```

## 二、main:app 拆开看

| 部分 | 在当前项目中的含义 |
| --- | --- |
| `main` | Python 模块名，对应根目录的 `main.py`；这里不写 `.py` 后缀 |
| `:` | 分隔模块名和对象名 |
| `app` | `main.py` 里的变量名，对应 `app = FastAPI()` |

`main:app` 相当于告诉启动工具：

```python
from main import app
```

因此，启动工具知道从 `main.py` 中取出 `app`，再用这个应用对象提供接口服务。

这里的 `main` 和 `app` 要与代码对应。如果以后改了文件名或应用变量名，入口配置也要相应调整。

## 三、这段配置应该放在哪里

编辑项目根目录的 `pyproject.toml`：

```text
D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab\pyproject.toml
```

保留现有项目配置，在后面追加 `[tool.fastapi]` 和 `entrypoint`。完整示例与本文整理时读取到的项目配置一致：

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

两部分的作用分别是：

| 配置节 | 用途 |
| --- | --- |
| `[project]` | 项目名称、版本、Python 版本要求和依赖 |
| `[tool.fastapi]` | FastAPI 工具使用的配置，这里明确应用入口 |

`[tool.fastapi]` 与 `[project]` 是两个配置节。把入口写在 `[tool.fastapi]` 下即可。

## 四、配置后怎么启动

在 PowerShell 中进入项目根目录，启动命令仍然是：

```powershell
cd 'D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab'
uv run fastapi dev
```

配置的变化是让 FastAPI 工具明确知道入口在 `main:app`，无需更换日常启动命令。

## 五、为什么之前没配置也能运行

前面第一次启动的截图中已经显示：

```text
Using import string: main:app (auto-discovered)
```

`auto-discovered` 表示工具自动找到了 `main.py` 中的 `app`。

| 方式 | 当前项目中的情况 |
| --- | --- |
| 自动发现 | 最初没有显式配置入口，CLI 已自动找到 `main:app` |
| 显式配置 | 在 `pyproject.toml` 中写明 `entrypoint = "main:app"` |

本文整理时，实际 `pyproject.toml` 已有 `[tool.fastapi]` 和 `entrypoint = "main:app"`，因此无需重复追加同一配置节。

## 六、前面讲解的截图

下图是本次提供的讲解截图，说明应用对象、入口配置及 `main:app` 的对应关系。可复制的完整配置与解释已整理在前文。

![entrypoint 应用入口与 main:app 对应关系的讲解截图](../images/04-entrypoint-01-应用入口说明.png)

## 七、相关文档与官方链接

- [官方：在 pyproject.toml 中配置应用 entrypoint](https://fastapi.tiangolo.com/zh/tutorial/first-steps/#configure-the-app-entrypoint-in-pyproject-toml)
- [本地：FastAPI 第一步与 ai-lab 本机实操](../01-guides/02-FastAPI官方教程-第一步-ai-lab实操版.md)
- [本地：VS Code Python 扩展与环境配置](03-VSCode安装Python扩展与环境配置-20261207.md)
- [下一篇：FastAPI Cloud 云部署实操](05-FastAPICloud云部署实操-ai-lab-20261207.md)
