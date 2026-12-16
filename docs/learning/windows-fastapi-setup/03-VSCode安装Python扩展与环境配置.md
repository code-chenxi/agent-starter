# VS Code 安装 Python 扩展与环境配置

- 整理日期：2026-12-07
- 适用环境：Windows、VS Code、uv、FastAPI。
- 当前项目：`D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab`。
- 目标：安装必要扩展，选择项目的 `.venv` 解释器，开始编辑 Python 代码。

## 一、推荐安装哪些扩展

建议先手动安装 **Python** 和 **Ruff**。

Microsoft 的 Python 扩展默认会附带安装 Pylance、Python Debugger 和 Python Environments。安装后检查这些扩展是否已安装、启用；缺失时可以按扩展 ID 单独搜索安装。具体功能是否启用可能随扩展版本和配置不同而变化。

| 扩展名称 | 扩展 ID | 主要用途 | 安装方式 |
| --- | --- | --- | --- |
| [Python](https://marketplace.visualstudio.com/items?itemName=ms-python.python) | `ms-python.python` | Python 开发入口，支持运行代码、选择环境等 | 手动安装 |
| [Pylance](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-pylance) | `ms-python.vscode-pylance` | 代码补全、参数提示、跳转定义、类型检查 | 通常随 Python 自动安装 |
| [Python Debugger](https://marketplace.visualstudio.com/items?itemName=ms-python.debugpy) | `ms-python.debugpy` | 断点调试、单步执行、查看变量 | 通常随 Python 自动安装 |
| [Python Environments](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-python-envs) | `ms-python.vscode-python-envs` | 查看、选择和管理虚拟环境 | 通常随 Python 自动安装 |
| [Ruff](https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff) | `charliermarsh.ruff` | 检查代码问题、格式化代码、整理 import | 手动安装 |

官方依据：[Python 扩展说明](https://marketplace.visualstudio.com/items?itemName=ms-python.python)、[Ruff 扩展说明](https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff)。

## 二、在 VS Code 中安装扩展

1. 打开 VS Code。
2. 按 `Ctrl+Shift+X`，打开扩展面板。
3. 搜索 `ms-python.python`，找到 Microsoft 发布的 Python 扩展，点击安装。
4. 等待自动附带的扩展安装完成，检查 Pylance、Python Debugger、Python Environments 是否已安装。
5. 搜索 `charliermarsh.ruff`，安装 Ruff 扩展。
6. 如果 VS Code 提示需要重新加载窗口，按提示完成。

直接搜索扩展 ID，方便定位到对应扩展。

参考：[VS Code 官方扩展管理说明](https://code.visualstudio.com/docs/configure/extensions/extension-marketplace)。

### 实际扩展列表截图

下图为 2026-12-07 提供的 VS Code 扩展列表，包含 Python、Pylance、Python Debugger、Python Environments 和 Ruff。截图中也显示了 Python Extended、python-snippets 两个额外扩展。

![VS Code 中的 Python 相关扩展列表](../images/03-vscode-01-Python扩展列表.png)

## 三、打开 ai-lab 项目

在 VS Code 中选择“文件 → 打开文件夹”，打开：

```text
D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab
```

学习阶段直接以 `ai-lab` 作为 VS Code 打开的项目文件夹，方便选择和使用它自己的 Python 环境。

## 四、选择 uv 项目的 Python 解释器

安装编辑器扩展后，还需要为项目选择 Python 环境。

1. 按 `Ctrl+Shift+P`，打开命令面板。
2. 输入并选择 `Python: Select Interpreter`。
3. 在列表中选择当前 `ai-lab` 项目的 `.venv` 环境。
4. 确认其解释器对应以下路径：

```text
D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab\.venv\Scripts\python.exe
```

VS Code 会使用所选环境运行、调试代码，并提供代码补全等语言功能。

如果列表暂未显示环境，可以在命令面板运行 `Python Environments: Refresh All Environment Managers` 刷新后重新选择。先确认上述 `python.exe` 文件实际存在；本次项目已有 `.venv` 目录。

打开 Python 文件后，可以从 VS Code 底部状态栏查看或切换当前环境。

参考：[VS Code 官方 Python 环境说明](https://code.visualstudio.com/docs/python/environments)。

## 五、Python 代码写在哪里

入门阶段，先在 `ai-lab` 根目录的 `main.py` 中编写代码，后续再按功能拆分为多个 `.py` 文件。

```text
AI大模型应用开发/
├── 01-docs/                 # 学习文档、官方指南和操作记录
└── 02-code/
    └── ai-lab/              # uv 管理的 Python 项目
        ├── main.py          # 当前 Python 代码入口
        ├── pyproject.toml   # 项目配置和依赖声明
        ├── uv.lock          # 依赖版本锁定文件
        ├── .venv/           # 项目 Python 环境
        └── .agents/         # AI 编程技能说明
```

### ai-lab 项目与 main.py 截图

下图左侧是 `ai-lab` 项目目录，右侧是在项目根目录的 `main.py` 中编写的 FastAPI 示例代码。

![ai-lab 项目结构与 main.py 中的 FastAPI 示例代码](../images/03-vscode-02-ai-lab项目与main代码.png)

## 六、配置结果检查

- 扩展面板中已安装 Python、Pylance、Python Debugger、Python Environments、Ruff。
- VS Code 当前打开的是 `ai-lab` 文件夹。
- 打开 `main.py` 后，所选解释器指向该项目的 `.venv\Scripts\python.exe`。
- 在 `main.py` 中编辑 Python 代码，能够使用补全与参数提示。

本次截图已记录核心扩展列表和 `ai-lab/main.py` 的编辑界面；解释器选择与代码补全效果可按上述步骤继续检查。

## 七、相关文档与官方链接

- [本地：uv 安装与更新](01-uv安装与更新-Windows-20261207.md)
- [本地：FastAPI 技能安装与排障（含截图）](02-FastAPI技能安装与排障-Windows-20261207.md)
- [Python 扩展](https://marketplace.visualstudio.com/items?itemName=ms-python.python)
- [Pylance 扩展](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-pylance)
- [Python Debugger 扩展](https://marketplace.visualstudio.com/items?itemName=ms-python.debugpy)
- [Python Environments 扩展](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-python-envs)
- [Ruff 扩展](https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff)
- [VS Code 扩展管理](https://code.visualstudio.com/docs/configure/extensions/extension-marketplace)
- [VS Code Python 环境管理](https://code.visualstudio.com/docs/python/environments)
