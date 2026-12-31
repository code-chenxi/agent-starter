# Stage 0 Python Learning: Study Plan

Work through the 16 chapters of the official Python tutorial 3.15 in order; the body text is the official original (© Python Software Foundation, PSF License), official entry point https://docs.python.org/3.15/tutorial/ . Companion code lives in `python-lab/` at the repository root, one `main.py` per chapter — read and run as you go. Tick items off in the workbench / mind map, based on passing each chapter's acceptance check. Topics not covered by the official tutorial (type annotations, decorators, async, etc.) are in the companion-knowledge miscellany; cover them after this stage, before moving on to Stage 1.

## 1. Getting Started (Chapters 1–3)

First learn what Python can do and how to get into the interpreter, then go through the basic syntax.

<details class="fold-list" open>
<summary>Chapters in this group (3 chapters)</summary>

- [1. Whetting Your Appetite](01-appetizer.en.md): what Python is for and where it fits. Acceptance: can explain why use it for backends and Agents. Code `python-lab/01-appetizer/main.py`
- [2. Using the Python Interpreter](02-interpreter.en.md): starting the interpreter, script arguments, encoding declarations. Acceptance: can enter interactive mode in a terminal and run a `.py` file. Code `python-lab/02-interpreter/main.py`
- [3. An Informal Introduction to Python](03-introduction.en.md) ⭐: numbers, strings, lists, and the first batch of syntax. Acceptance: can write list CRUD and string slicing without looking at the docs. Code `python-lab/03-introduction/main.py`

</details>

## 2. Language Core (Chapters 4–6)

Control flow, data structures, modules — the foundation for all later code; the three ⭐ chapters are for deep study.

<details class="fold-list">
<summary>Chapters in this group (3 chapters)</summary>

- [4. More Control Flow Tools](04-controlflow.en.md) ⭐: `if`/`for`/`while`, function definitions, parameters and unpacking. Acceptance: can write functions with default parameters and `*args`/`**kwargs` and explain scope. Code `python-lab/04-controlflow/main.py`
- [5. Data Structures](05-datastructures.en.md) ⭐: lists, tuples, sets, dicts, and comprehensions. Acceptance: can pick the right container and replace simple loops with comprehensions. Code `python-lab/05-datastructures/main.py`
- [6. Modules](06-modules.en.md) ⭐: `import`, packages, and `__name__`. Acceptance: can split code into two modules that call each other without circular imports. Code `python-lab/06-modules/main.py`

</details>

## 3. Input/Output and Exceptions (Chapters 7–8)

Formatted output, file reading/writing, exception handling — used every day when writing real programs.

<details class="fold-list">
<summary>Chapters in this group (2 chapters)</summary>

- [7. Input and Output](07-inputoutput.en.md): f-string formatting, file reading/writing, and JSON. Acceptance: can write a dict to a JSON file and read it back. Code `python-lab/07-inputoutput/main.py`
- [8. Errors and Exceptions](08-errors.en.md) ⭐: `try`/`except`/`finally`, custom exceptions. Acceptance: can distinguish syntax errors from exceptions, and add fallbacks to file operations. Code `python-lab/08-errors/main.py`

</details>

## 4. Classes and the Standard Library (Chapters 9–11)

An introduction to object orientation, then a sweep of the standard library to know what ready-made wheels exist.

<details class="fold-list">
<summary>Chapters in this group (3 chapters)</summary>

- [9. Classes](09-classes.en.md) ⭐: classes, instances, inheritance, iterators, and generators. Acceptance: can write a class with `__init__` and methods and explain `self`. Code `python-lab/09-classes/main.py`
- [10. Brief Tour of the Standard Library](10-stdlib.en.md): `os`, `sys`, regular expressions, math, dates and times. Acceptance: when a path, time, or regex need comes up, the standard library module name comes to mind first. Code `python-lab/10-stdlib/main.py`
- [11. Brief Tour of the Standard Library --- Part II](11-stdlib2.en.md): output formatting, logging, multithreading, decimal floating point. Acceptance: can use `logging` instead of `print` for debugging. Code `python-lab/11-stdlib2/main.py`

</details>

## 5. Environment and Going Further (Chapters 12–16)

Virtual environments are required; the rest is for reference as needed, no deep study required.

<details class="fold-list">
<summary>Chapters in this group (5 chapters)</summary>

- [12. Virtual Environments and Packages](12-venv.en.md): creating with `venv` and managing packages with `pip`. Acceptance: can independently create a virtual environment, install packages, and export a dependency list. Code `python-lab/12-venv/main.py`
- [13. What Now?](13-whatnow.en.md): further learning resources pointed to by the official docs. Acceptance: knows the entry points for the documentation and the standard library reference. Code `python-lab/13-whatnow/main.py`
- [14. Interactive Input Editing and History Substitution](14-interactive.en.md): Tab completion and history. Acceptance: can complete in interactive mode and recall the previous command. Code `python-lab/14-interactive/main.py`
- [15. Floating Point Arithmetic: Issues and Limitations](15-floatingpoint.en.md): representation error of binary floating point. Acceptance: can explain `0.1 + 0.2 != 0.3` and know what to use for money calculations. Code `python-lab/15-floatingpoint/main.py`
- [16. Appendix](16-appendix.en.md): appendix of interactive-mode details. Acceptance: consult as needed. Code `python-lab/16-appendix/main.py`

</details>

Acceptance (whole stage): pass all ⭐ chapter checks (3, 4, 5, 6, 8, 9), and be able to independently write a small script that reads JSON, handles exceptions, and organizes code with classes, before moving on to Stage 1.
