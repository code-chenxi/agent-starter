# 03 VS Code 安装 Python 扩展

官方链接：https://code.visualstudio.com/docs/python/python-quick-start

Python 扩展让 Visual Studio Code 成为优秀的 Python 编辑器，可在任何操作系统上运行，并可与各种 Python 解释器配合使用。

开始之前先安装：

- [VS Code](https://code.visualstudio.com/)
- Python 解释器（任何仍在支持周期内的 Python 版本；本站用 [uv](01-uv-install.md) 管理，不用单独装）
- [Python 扩展](https://marketplace.visualstudio.com/items?itemName=ms-python.python)（从 Visual Studio Marketplace 安装，发布者 Microsoft，标识 `ms-python.python`）

> **提示**
>
> 这是三个相互配合的独立部分：VS Code 是编辑器，Python 扩展为 VS Code 添加 Python 支持，Python 解释器负责运行你的代码。

在 VS Code 里安装扩展的方法：打开扩展视图（`Ctrl+Shift+X`），搜索 `Python`，选择 Microsoft 发布的那个，点「安装」。也可以在终端运行：

```powershell
code --install-extension ms-python.python
```

要进一步为 Python 定制 VS Code，可以使用 Python 配置文件模板，它会自动安装推荐的扩展和设置。数据科学项目可以考虑 Data Science 配置文件模板。

## 创建和打开 Python 项目或文件

如果你已有想在 VS Code 中处理的 Python 项目，可以从 VS Code 欢迎页或文件资源管理器视图打开文件夹或文件，也可以选择「文件 > 打开文件夹」（`Ctrl+K Ctrl+O`）或「文件 > 打开文件」（Windows、Linux 为 `Ctrl+O`）。

你可以在 VS Code 欢迎页选择「新建文件」再选择「Python 文件」来创建新的 Python 文件，也可以通过「文件 > 新建文件」创建。

要快速生成一个新的 Python 项目，在命令面板（Windows、Linux 为 `Ctrl+Shift+P`）运行 **Python Envs: Create New Project from Template**，并选择 **Package** 或 **Script** 模板。

> **提示**
>
> 如果你已经在 VS Code 中打开了工作区文件夹，可以直接在现有项目中添加新文件或文件夹。你可以使用文件资源管理器视图中顶层文件夹上的「新建文件夹」或「新建文件」图标来创建。

## 界面导览

第一次启动 VS Code 时，你需要安装 Python 扩展才能获得 Python 专属功能和界面。下面看看安装 Python 扩展后的界面：

![VS Code 中 Python 界面要点](assets/03-vscode-ui-tour.png)

当你打开一个 Python 工作区时，活动栏中还会出现 **Python** 图标。选择它可以打开 **Python** 侧边栏，在那里你可以管理 Python 项目、创建和切换环境，并在 **Environment Managers** 视图中安装包。

![活动栏中的 Python 图标与 Python 侧边栏](assets/03-vscode-python-sidebar.png)

## 代码操作

代码操作（也称为快速修复）用于在代码出现警告时提供修复帮助。这些提示以灯泡（💡）形式显示在编辑器左边缘。选择灯泡即可查看代码操作选项。这些代码操作可以来自 Python、Pylance 等扩展，也可以来自 VS Code 本身。

![Python 项目中的代码操作](assets/03-vscode-quick-fix.png)

## Python 命令

Python 命令可以通过命令面板访问（Windows、Linux 为 `Ctrl+Shift+P`）。在命令面板中，你可以访问 VS Code 和已安装扩展的各种功能。在命令面板中输入 **“Python: ”** 即可找到 Python 扩展提供的命令。

选解释器也在命令面板里：运行 **Python: Select Interpreter**，选择项目 `.venv` 里的解释器。

## 运行、调试和测试

现在你对 VS Code 中的 Python 更熟悉了，接下来学习如何运行、调试和测试代码。

### 运行

在 VS Code 中运行 Python 代码有几种方法。

要运行编辑器中打开的 Python 脚本，选择编辑器右上角的 **Run Python File in Terminal** 播放按钮。

![Run Python File in Terminal 播放按钮](assets/03-vscode-run-button.png)

还有其他迭代运行 VS Code 中 Python 代码片段的方法：

- 选中一行或多行，然后按 `Shift+Enter`，或右键选择 **Run Selection/Line in Python Terminal**。这个命令便于只测试文件的一部分。
- 从命令面板（Windows、Linux 为 `Ctrl+Shift+P`）选择 **Python: Start Terminal REPL** 命令，为当前选定的 Python 解释器打开 REPL 终端。在 REPL 中，你可以逐行输入并运行代码。

### 调试

调试器是一个有用的工具，可以让你检查代码的执行流程，更容易地发现错误，并探索变量和数据在程序运行时的变化。你可以通过点击代码行号旁边的边距来设置断点，从而开始调试 Python 项目。

![调试器断点](assets/03-vscode-breakpoint.png)

要开始调试，按 `F5` 初始化调试器。由于这是你第一次调试这个文件，会打开一个配置菜单，让你选择要调试的应用程序类型。如果是 Python 脚本，可以选择 **Python File**。

程序到达断点后会停下来，让你在 Python 调试控制台中跟踪数据，并使用调试工具栏逐步执行程序。

### 测试

Python 扩展为 [Unittest](https://docs.python.org/3/library/unittest.html) 和 [pytest](https://pytest.org/) 提供了强大的测试支持。

你可以在活动栏的测试视图中选择 **Configure Python Tests** 并选择测试框架，从而配置 Python 测试。

你还可以在 Python 项目中创建测试，Python 扩展会在配置好测试框架后尝试发现这些测试。Python 扩展还允许你在测试视图中运行和调试测试，并在测试结果面板中查看测试运行输出。

## 下一步

站内文档：[01 uv 安装](01-uv-install.md)、[02 安装 AI Agent 技能](02-ai-agent-skills.md)、[第一步：创建应用与第一个接口](../stages/stage1/01-first-steps.md)
