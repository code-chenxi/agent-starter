# Installing the Python Extension in VS Code and Configuring the Environment

- Date compiled: 2026-12-07
- Applicable environment: Windows, VS Code, uv, FastAPI.
- Current project: `D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab`.
- Goal: Install the necessary extensions, select the project's `.venv` interpreter, and start editing Python code.

## 1. Which Extensions to Install

It is recommended to first manually install **Python** and **Ruff**.

Microsoft's Python extension installs Pylance, Python Debugger, and Python Environments alongside it by default. After installation, check whether these extensions are installed and enabled; if any are missing, you can search for and install them individually by extension ID. Whether specific features are enabled may vary with extension versions and configuration.

| Extension name | Extension ID | Main purpose | Installation method |
| --- | --- | --- | --- |
| [Python](https://marketplace.visualstudio.com/items?itemName=ms-python.python) | `ms-python.python` | Entry point for Python development; supports running code, selecting environments, etc. | Install manually |
| [Pylance](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-pylance) | `ms-python.vscode-pylance` | Code completion, parameter hints, go-to-definition, type checking | Usually installed automatically with Python |
| [Python Debugger](https://marketplace.visualstudio.com/items?itemName=ms-python.debugpy) | `ms-python.debugpy` | Breakpoint debugging, step execution, variable inspection | Usually installed automatically with Python |
| [Python Environments](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-python-envs) | `ms-python.vscode-python-envs` | Viewing, selecting, and managing virtual environments | Usually installed automatically with Python |
| [Ruff](https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff) | `charliermarsh.ruff` | Checking code issues, formatting code, organizing imports | Install manually |

Official basis: [Python extension description](https://marketplace.visualstudio.com/items?itemName=ms-python.python), [Ruff extension description](https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff).

## 2. Installing Extensions in VS Code

1. Open VS Code.
2. Press `Ctrl+Shift+X` to open the Extensions panel.
3. Search for `ms-python.python`, find the Python extension published by Microsoft, and click Install.
4. Wait for the automatically bundled extensions to finish installing, and check whether Pylance, Python Debugger, and Python Environments are installed.
5. Search for `charliermarsh.ruff` and install the Ruff extension.
6. If VS Code prompts that the window needs to be reloaded, follow the prompt.

Searching directly by extension ID makes it easy to locate the corresponding extension.

Reference: [VS Code official extension management instructions](https://code.visualstudio.com/docs/configure/extensions/extension-marketplace).

### Screenshot of the Actual Extension List

The image below is the VS Code extension list provided on 2026-12-07, including Python, Pylance, Python Debugger, Python Environments, and Ruff. The screenshot also shows two additional extensions, Python Extended and python-snippets.

![List of Python-related extensions in VS Code](../images/03-vscode-01-Python扩展列表.png)

## 3. Opening the ai-lab Project

In VS Code, select "File → Open Folder" and open:

```text
D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab
```

During the learning stage, use `ai-lab` directly as the project folder opened in VS Code, making it easy to select and use its own Python environment.

## 4. Selecting the uv Project's Python Interpreter

After installing the editor extensions, you still need to select a Python environment for the project.

1. Press `Ctrl+Shift+P` to open the Command Palette.
2. Type and select `Python: Select Interpreter`.
3. In the list, select the current `ai-lab` project's `.venv` environment.
4. Confirm that its interpreter corresponds to the following path:

```text
D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab\.venv\Scripts\python.exe
```

VS Code will use the selected environment to run and debug code, and to provide language features such as code completion.

If the list does not yet show the environment, run `Python Environments: Refresh All Environment Managers` in the Command Palette to refresh, then select again. First confirm that the `python.exe` file above actually exists; this project already has a `.venv` directory.

After opening a Python file, you can view or switch the current environment from the VS Code status bar at the bottom.

Reference: [VS Code official Python environments instructions](https://code.visualstudio.com/docs/python/environments).

## 5. Where to Write Python Code

At the introductory stage, write code in `main.py` in the `ai-lab` root directory first, and split it into multiple `.py` files by function later.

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

### Screenshot of the ai-lab Project and main.py

On the left of the image below is the `ai-lab` project directory; on the right is the FastAPI example code written in `main.py` in the project root directory.

![The ai-lab project structure and the FastAPI example code in main.py](../images/03-vscode-02-ai-lab项目与main代码.png)

## 6. Checking the Configuration Result

- Python, Pylance, Python Debugger, Python Environments, and Ruff are installed in the Extensions panel.
- VS Code currently has the `ai-lab` folder open.
- After opening `main.py`, the selected interpreter points to that project's `.venv\Scripts\python.exe`.
- When editing Python code in `main.py`, completion and parameter hints work.

The screenshots in this case have recorded the core extension list and the `ai-lab/main.py` editing interface; interpreter selection and code completion effects can continue to be checked following the steps above.

## 7. Related Documents and Official Links

- [Local: uv Installation and Updates](01-uv安装与更新-Windows.en.md)
- [Local: FastAPI Skill Installation and Troubleshooting (with screenshots)](02-FastAPI技能安装与排障-Windows.en.md)
- [Python extension](https://marketplace.visualstudio.com/items?itemName=ms-python.python)
- [Pylance extension](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-pylance)
- [Python Debugger extension](https://marketplace.visualstudio.com/items?itemName=ms-python.debugpy)
- [Python Environments extension](https://marketplace.visualstudio.com/items?itemName=ms-python.vscode-python-envs)
- [Ruff extension](https://marketplace.visualstudio.com/items?itemName=charliermarsh.ruff)
- [VS Code extension management](https://code.visualstudio.com/docs/configure/extensions/extension-marketplace)
- [VS Code Python environment management](https://code.visualstudio.com/docs/python/environments)
