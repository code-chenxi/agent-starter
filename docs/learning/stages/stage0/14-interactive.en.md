# Stage 0 Python Learning · 14: 14. Interactive Input Editing and History Substitution

Reference: [Python official tutorial 3.15 · 14. Interactive Input Editing and History Substitution](https://docs.python.org/3.15/tutorial/interactive.html), original © Python Software Foundation, under the PSF License (Python Software Foundation License). Companion code: `python-lab/14-interactive/main.py`. The body text below is the official tutorial original.

## Section Goals

- Know that the interactive interpreter's line editing and history features are implemented with GNU Readline;
- Know that Tab completion looks up statement names, local variables, module names, and object attributes, and that history is saved in `.python_history`;
- Know enhanced interactive interpreter alternatives such as IPython and bpython.

Some versions of the Python interpreter support editing the current input line and history substitution, similar to the facilities found in the Korn shell and the GNU Bash shell. This is implemented using the [GNU Readline](https://tiswww.case.edu/php/chet/readline/rltop.html) library, which supports various styles of editing. This library has its own documentation which I won't duplicate here.

## 14.1. Tab Completion and History Editing

Variable and module name completion is [automatically enabled](https://docs.python.org/3.15/library/site.html#rlcompleter-config) at interpreter startup so that the Tab key invokes the completion function; it looks up Python statement names, the current local variables, and available module names. For dotted expressions such as `string.a`, it will evaluate the expression up to the final `'.'` and then suggest completions from the attributes of the resulting object. Note that this may execute application-defined code if an object with a [`__getattr__()`](https://docs.python.org/3.15/reference/datamodel.html#object.__getattr__) method is part of the expression. The default configuration also saves your edited history in a file named `.python_history` in your user directory. The history will be available again in the next interactive interpreter session.

## 14.2. Alternatives to the Default Interactive Interpreter

This facility is an enormous step forward compared to earlier versions of the interpreter; however, some wishes are still left: it would be nice if the proper indentation were suggested on continuation lines (the parser knows whether an [`INDENT`](https://docs.python.org/3.15/library/token.html#token.INDENT) token is required next). The completion mechanism might use the interpreter symbol table. A command to check (or even suggest) matching parentheses, quotes, etc. would also be useful.

An optional enhanced interactive interpreter is [IPython](https://ipython.org/), which has been around for a while, and has tab completion, object exploration and advanced history management. It can be thoroughly customized and embedded in other applications. Another similar enhanced interactive environment is [bpython](https://bpython-interpreter.org/).
