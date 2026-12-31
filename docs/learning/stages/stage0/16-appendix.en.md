# Stage 0 Python Learning · 16: 16. Appendix

Reference: [Python official tutorial 3.15 · 16. Appendix](https://docs.python.org/3.15/tutorial/appendix.html), original © Python Software Foundation, under the PSF License (Python Software Foundation License). Companion code: `python-lab/16-appendix/main.py`. The body text below is the official tutorial original.

## Section Goals

- Know the difference between the new and classic interactive shells, the function keys and how to exit, and how to disable the new shell;
- Know the difference in error handling between interactive mode and file execution;
- Know the shebang line for executable scripts and the `.py` / `.pyw` associations on Windows;
- Know the `PYTHONSTARTUP` startup file and the `sitecustomize` / `usercustomize` customization modules.

## 16.1. Interactive Mode

There are two variants of the interactive [REPL](https://docs.python.org/3.15/glossary.html#term-REPL). The classic basic interpreter is supported on all platforms, with minimal line control features.

Starting with Python 3.13, a new interactive shell is used by default. It supports colors, multiline editing, history browsing and paste mode. To disable colors, see [Controlling color](https://docs.python.org/3.15/using/cmdline.html#using-on-controlling-color) for details. Function keys provide some additional features. `F1` enters the interactive help browser [`pydoc`](https://docs.python.org/3.15/library/pydoc.html). `F2` allows browsing the command line history without output and without the [`>>>`](https://docs.python.org/3.15/glossary.html#term-0) and [`...`](https://docs.python.org/3.15/glossary.html#term-1) prompts. `F3` enters “paste mode”, which makes pasting large blocks of code more convenient. Pressing `F3` returns to the regular prompt.

When using the new interactive shell, you can exit the shell by typing `exit` or `quit`. The parentheses for calling them are no longer needed after these commands.

If you don't want the new interactive shell, you can disable it via the [`PYTHON_BASIC_REPL`](https://docs.python.org/3.15/using/cmdline.html#envvar-PYTHON_BASIC_REPL) environment variable.

### 16.1.1. Error Handling

When an error occurs, the interpreter prints an error message and a stack traceback. In interactive mode, it then returns to the primary prompt; when the input came from a file, it exits with a nonzero exit status after printing the stack traceback. (Exceptions handled by an [`except`](https://docs.python.org/3.15/reference/compound_stmts.html#except) clause in a [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) statement are not errors in this context.)
Some errors are unconditionally fatal and cause an exit with a nonzero status; this applies to internal inconsistencies and some cases of running out of memory. All error messages are written to the standard error stream; normal output from executed commands is written to standard output.

Typing the interrupt character (usually `Control`-`C` or `Delete`) to the primary or secondary prompt cancels the input and returns to the primary prompt. [1] Typing an interrupt while a command is executing raises the [`KeyboardInterrupt`](https://docs.python.org/3.15/library/exceptions.html#KeyboardInterrupt) exception, which may be handled by a [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) statement.

### 16.1.2. Executable Python Scripts

On BSD-ish Unix systems, Python scripts can be made directly executable, like shell scripts, by putting the line

```
#!/usr/bin/env python3
```

(assuming that the interpreter is on the user's `PATH`) at the beginning of the script and giving the file an executable mode. The `#!` must be the first two characters of the file. On some platforms, this first line must end with a Unix-style line ending (`'\n'`), not a Windows (`'\r\n'`) line ending. Note that the hash, or pound, character, `'#'`, is used to start a comment in Python.

The script can be given an executable mode, or permission, using the **chmod** command:

```
$ chmod +x myscript.py
```

On Windows systems, there is no notion of an “executable mode”. The Python installer automatically associates `.py` files with `python.exe` so that a double-click on a Python file will run it as a script. The extension can also be `.pyw`, in which case the console window that normally appears is suppressed.

### 16.1.3. The Interactive Startup File

When you use Python interactively, it is frequently handy to have some standard commands executed every time the interpreter is started. You can do this by setting an environment variable named [`PYTHONSTARTUP`](https://docs.python.org/3.15/using/cmdline.html#envvar-PYTHONSTARTUP) to the name of a file containing your start-up commands. This is similar to the `.profile` feature of the Unix shells.

This file is only read in interactive sessions, not when Python reads commands from a script or when `/dev/tty` is given as the explicit source of commands (which otherwise behaves like an interactive session). It is executed in the same namespace where interactive commands are executed, so that objects defined or imported in it can be used without qualification in the interactive session. You can also change the prompts `sys.ps1` and `sys.ps2` in this file.

If you want to read an additional start-up file from the current directory, you can program this in the global start-up file using code like `if os.path.isfile('.pythonrc.py'): exec(open('.pythonrc.py').read())`. If you want to use the start-up file in a script, you must do this explicitly in the script:

```
import os

filename = os.environ.get('PYTHONSTARTUP')

if filename and os.path.isfile(filename):
    with open(filename) as fobj:
        startup_file = fobj.read()
    exec(startup_file)
```

### 16.1.4. The Customization Modules

Python provides two hooks to let you customize it: sitecustomize and usercustomize. To see how it works, you need to find the location of the user site-packages directory. Starting Python and running this code will print its location:

```
import site
site.getusersitepackages()
# Output: '/home/user/.local/lib/python3.x/site-packages'
```

Now you can create a file named `usercustomize.py` in that directory and put whatever you want in it. It will affect every invocation of Python, unless it is started with the [`-s`](https://docs.python.org/3.15/using/cmdline.html#cmdoption-s) option to disable the automatic import.

sitecustomize works the same way, but is usually created by an administrator of the computer in the global site-packages directory, and is imported before usercustomize. See the documentation of the [`site`](https://docs.python.org/3.15/library/site.html) module for more details.

Footnotes

[1] A problem with the GNU Readline package may prevent this.
