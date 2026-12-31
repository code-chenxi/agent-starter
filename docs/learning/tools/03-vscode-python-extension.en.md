# 03 Installing the Python Extension in VS Code

Official link: https://code.visualstudio.com/docs/python/python-quick-start

The Python extension makes Visual Studio Code an excellent Python editor that runs on any operating system and works with a variety of Python interpreters.

Before you start, install:

- [VS Code](https://code.visualstudio.com/)
- A Python interpreter (any Python version still within its support cycle; this site manages it with [uv](01-uv-install.en.md), so there is no need to install it separately)
- The [Python extension](https://marketplace.visualstudio.com/items?itemName=ms-python.python) (install it from the Visual Studio Marketplace; publisher: Microsoft, identifier: `ms-python.python`)

> **Tip**
>
> These are three separate parts that work together: VS Code is the editor, the Python extension adds Python support to VS Code, and the Python interpreter runs your code.

To install the extension in VS Code: open the Extensions view (`Ctrl+Shift+X`), search for `Python`, select the one published by Microsoft, and click "Install". You can also run this in a terminal:

```powershell
code --install-extension ms-python.python
```

To further customize VS Code for Python, you can use the Python profile template, which automatically installs the recommended extensions and settings. For data science projects, consider the Data Science profile template.

## Creating and Opening a Python Project or File

If you already have a Python project you want to work on in VS Code, you can open the folder or file from the VS Code Welcome page or the File Explorer view, or select "File > Open Folder" (`Ctrl+K Ctrl+O`) or "File > Open File" (`Ctrl+O` on Windows and Linux).

You can create a new Python file by selecting "New File" on the VS Code Welcome page and then choosing "Python File", or through "File > New File".

To quickly generate a new Python project, run **Python Envs: Create New Project from Template** in the Command Palette (`Ctrl+Shift+P` on Windows and Linux) and choose the **Package** or **Script** template.

> **Tip**
>
> If you already have a workspace folder open in VS Code, you can add new files or folders directly to the existing project. You can create them using the "New Folder" or "New File" icons on the top-level folder in the File Explorer view.

## Interface Tour

When you launch VS Code for the first time, you need to install the Python extension to get Python-specific features and UI. Here is a look at the interface after installing the Python extension:

![Key points of the Python interface in VS Code](assets/03-vscode-ui-tour.png)

When you open a Python workspace, a **Python** icon also appears in the Activity Bar. Selecting it opens the **Python** sidebar, where you can manage Python projects, create and switch environments, and install packages in the **Environment Managers** view.

![The Python icon in the Activity Bar and the Python sidebar](assets/03-vscode-python-sidebar.png)

## Code Actions

Code actions (also known as quick fixes) provide fix assistance when warnings appear in your code. These hints appear as a light bulb (💡) in the editor's left margin. Select the light bulb to view the code action options. These code actions can come from extensions such as Python and Pylance, or from VS Code itself.

![Code actions in a Python project](assets/03-vscode-quick-fix.png)

## Python Commands

Python commands can be accessed through the Command Palette (`Ctrl+Shift+P` on Windows and Linux). In the Command Palette, you can access various features of VS Code and installed extensions. Type **"Python: "** in the Command Palette to find the commands provided by the Python extension.

Selecting an interpreter is also done in the Command Palette: run **Python: Select Interpreter** and choose the interpreter in the project's `.venv`.

## Running, Debugging, and Testing

Now that you are more familiar with Python in VS Code, next learn how to run, debug, and test code.

### Running

There are several ways to run Python code in VS Code.

To run a Python script open in the editor, select the **Run Python File in Terminal** play button in the top-right corner of the editor.

![The Run Python File in Terminal play button](assets/03-vscode-run-button.png)

There are other ways to iteratively run snippets of Python code in VS Code:

- Select one or more lines, then press `Shift+Enter`, or right-click and select **Run Selection/Line in Python Terminal**. This command is handy for testing only part of a file.
- From the Command Palette (`Ctrl+Shift+P` on Windows and Linux), select the **Python: Start Terminal REPL** command to open a REPL terminal for the currently selected Python interpreter. In the REPL, you can enter and run code line by line.

### Debugging

The debugger is a useful tool that lets you inspect the execution flow of your code, find errors more easily, and explore how variables and data change while the program runs. You can start debugging a Python project by setting breakpoints by clicking in the margin next to a line number.

![Debugger breakpoint](assets/03-vscode-breakpoint.png)

To start debugging, press `F5` to initialize the debugger. Since this is your first time debugging this file, a configuration menu opens, letting you choose the type of application to debug. For a Python script, you can select **Python File**.

When the program reaches a breakpoint it stops, letting you track data in the Python Debug Console and step through the program using the debug toolbar.

### Testing

The Python extension provides powerful testing support for [Unittest](https://docs.python.org/3/library/unittest.html) and [pytest](https://pytest.org/).

You can configure Python tests by selecting **Configure Python Tests** in the Testing view in the Activity Bar and choosing a test framework.

You can also create tests in your Python project, and the Python extension will try to discover them once the test framework is configured. The Python extension also lets you run and debug tests in the Testing view and view test run output in the test results panel.
