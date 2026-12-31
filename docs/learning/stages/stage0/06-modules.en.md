# Stage 0 Python Learning · 06: 6. Modules

> Reference: [Python official tutorial 3.15 · 6. Modules](https://docs.python.org/3.15/tutorial/modules.html), produced by the Python Software Foundation (PSF License); the following is the official body text verbatim. Companion code: `python-lab/06-modules/main.py`.

## Section Goals

- Understand what a module is, and be able to import modules with `import`, `from ... import ...`, `as`, and other forms;
- Understand the role of `__name__ == "__main__"` when a module is executed as a script;
- Know where the module search path `sys.path` comes from, and what "compiled" Python files are for;
- Be able to use `dir()` to see the names a module defines;
- Understand package structure, `__init__.py`, `__all__`, and relative imports.

If you quit from the Python interpreter and enter it again, the definitions you have made (functions and variables) are lost. Therefore, if you want to write a somewhat longer program, you are better off using a text editor to prepare the input for the interpreter instead, and running it with that file as input instead. This is known as writing a *script*. As your program gets longer, you might want to split it into several files for easier maintenance. You might also want to use a handy function that you've written in several programs without copying its definition into each program.

To support this, Python has a way to put definitions in a file and use them in a script or in an interactive instance of the interpreter. Such a file is called a *module*; definitions from a module can be *imported* into other modules or into the *main* module (the collection of variables that you have access to in a script executed at the top level and in calculator mode).

A module is a file containing Python definitions and statements. The file name is the module name with the suffix `.py` appended. Within a module, the module's name (as a string) is available as the value of the global variable `__name__`. For instance, use your favorite text editor to create a file called `fibo.py` in the current directory with the following contents:

```python
# Fibonacci numbers module

def fib(n):
    """Write Fibonacci series up to n."""
    a, b = 0, 1
    while a < n:
        print(a, end=' ')
        a, b = b, a+b
    print()

def fib2(n):
    """Return Fibonacci series up to n."""
    result = []
    a, b = 0, 1
    while a < n:
        result.append(a)
        a, b = b, a+b
    return result
```

Now enter the Python interpreter and import this module with the following command:

```python
import fibo
```

This does not enter the names of the functions defined in `fibo` directly in the current [namespace](https://docs.python.org/3.15/glossary.html#term-namespace) (see [Python Scopes and Namespaces](https://docs.python.org/3.15/tutorial/classes.html#python-scopes-and-namespaces) for more on namespaces); it only enters the module name `fibo` there. Using the module name you can access the functions:

```python
fibo.fib(1000)
# Output: 0 1 1 2 3 5 8 13 21 34 55 89 144 233 377 610 987
fibo.fib2(100)
# Output: [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89]
fibo.__name__
# Output: 'fibo'
```

If you intend to use a function often you can assign it to a local name:

```python
fib = fibo.fib
fib(500)
# Output: 0 1 1 2 3 5 8 13 21 34 55 89 144 233 377
```

## 6.1. More on Modules

A module can contain executable statements as well as function definitions. These statements initialize the module. Python executes them only the *first* time it loads the module. (They are also run if the file is executed as a script.)

A [lazy import](https://docs.python.org/3.15/glossary.html#term-lazy-import) delays this execution until the first use of the imported name. For example, in a new interpreter session:

```python
lazy import fibo
fibo.fib(10)  # Load module, then call fib().
# Output: 0 1 1 2 3 5 8
```

Lazy imports are permitted only at module scope and outside [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try)/[`except`](https://docs.python.org/3.15/reference/compound_stmts.html#except)/[`finally`](https://docs.python.org/3.15/reference/compound_stmts.html#finally) blocks.

Each module has its own private symbol table, which is used as the global symbol table by all functions defined in the module. Thus, the author of a module can use global variables in the module without worrying about accidental clashes with a user's global variables. On the other hand, if you know what you are doing you can touch a module's global variables with the same notation used to refer to its functions, `modname.itemname`.

Modules can import other modules. It is customary but not required to place all [`import`](https://docs.python.org/3.15/reference/simple_stmts.html#import) statements at the beginning of a module (or script, for that matter). The imported module names, if placed at the top level of a module, are added to the module's global namespace.

There is a variant of the [`import`](https://docs.python.org/3.15/reference/simple_stmts.html#import) statement that imports names from a module directly into the importing module's namespace. For example:

```python
from fibo import fib, fib2
fib(500)
# Output: 0 1 1 2 3 5 8 13 21 34 55 89 144 233 377
```

This does not introduce the module name from which the imports are taken in the local namespace (so in the example, `fibo` is not defined).

There is even a variant to import all names that a module defines:

```python
from fibo import *
fib(500)
# Output: 0 1 1 2 3 5 8 13 21 34 55 89 144 233 377
```

This imports all names except those beginning with an underscore (`_`). In most cases Python programmers do not use this facility since it introduces an unknown set of names into the interpreter, possibly hiding some things you have already defined.

Note that in general the practice of importing `*` from a module or package is frowned upon, since it often causes poorly readable code. However, it is okay to use it to save typing in interactive sessions.

If the module name is followed by `as`, then the name following `as` is bound directly to the imported module.

```python
import fibo as fib
fib.fib(500)
# Output: 0 1 1 2 3 5 8 13 21 34 55 89 144 233 377
```

This is effectively importing the module in the same way as `import fibo` would do, with the only difference being that `fib` is available as its name.

It can also be used with [`from`](https://docs.python.org/3.15/reference/simple_stmts.html#from) with similar effects:

```python
from fibo import fib as fibonacci
fibonacci(500)
# Output: 0 1 1 2 3 5 8 13 21 34 55 89 144 233 377
```

> **Note**: For reasons of efficiency, each module is only imported once per interpreter session. Therefore, if you change your modules, you must restart the interpreter; or, if it's just one module you want to test interactively, use [`importlib.reload()`](https://docs.python.org/3.15/library/importlib.html#importlib.reload), e.g. `import importlib; importlib.reload(modulename)`.

### 6.1.1. Executing modules as scripts

When you run a Python module with:

```text
python fibo.py <arguments>
```

the code in the module will be executed, just as if you imported it, but with the `__name__` set to `"__main__"`. That means that by adding this code at the end of your module:

```python
if __name__ == "__main__":
    import sys
    fib(int(sys.argv[1]))
```

you can make the file usable as a script as well as an importable module, because the code that parses the command line only runs if the module is executed as the "main" file:

```text
$ python fibo.py 50
0 1 1 2 3 5 8 13 21 34
```

If the module is imported, the code is not run:

```python
import fibo

```

This is often used either to provide a convenient user interface to a module, or for testing purposes (running the module as a script executes a test suite).

### 6.1.2. The Module Search Path

When a module named `spam` is imported, the interpreter first searches for a built-in module with that name. These module names are listed in [`sys.builtin_module_names`](https://docs.python.org/3.15/library/sys.html#sys.builtin_module_names). If not found, it then searches for a file named `spam.py` in a list of directories given by the variable [`sys.path`](https://docs.python.org/3.15/library/sys.html#sys.path). `sys.path` is initialized from these locations:

- The directory containing the input script (or the current directory when no file is specified).
- [`PYTHONPATH`](https://docs.python.org/3.15/using/cmdline.html#envvar-PYTHONPATH) (a list of directory names, with the same syntax as the shell variable `PATH`).
- The installation-dependent default (by convention including a `site-packages` directory, handled by the [`site`](https://docs.python.org/3.15/library/site.html#module-site) module).

For more details see [sys.path initialization](https://docs.python.org/3.15/library/sys_path_init.html).

> **Note**: On file systems that support symlinks, the directory containing the input script is calculated after following symlinks. In other words the directory containing the symlink is *not* added to the module search path.

After initialization, Python programs can modify [`sys.path`](https://docs.python.org/3.15/library/sys.html#sys.path). The directory containing the script being run is placed at the beginning of the search path, ahead of the standard library path. This means that scripts in that directory will be loaded instead of modules of the same name in the library directory. This is an error unless the replacement is intended. See section Standard Modules for more information.

### 6.1.3. "Compiled" Python files

To speed up loading modules, Python caches the compiled version of each module in the `__pycache__` directory under the name `module.version.pyc`, where the version encodes the format of the compiled file; it generally contains the Python version number. For example, in CPython release 3.3 the compiled version of spam.py would be cached as `__pycache__/spam.cpython-33.pyc`. This naming convention allows compiled modules from different releases and different versions of Python to coexist.

Python checks the modification date of the source against the compiled version to see if it's out of date and needs to be recompiled. This process is completely automatic. Also, the compiled modules are platform-independent, so the same library can be shared among systems with different architectures.

Python doesn't check the cache in two circumstances. First, it always recompiles and does not store the result for the module that's loaded directly from the command line. Second, it does not check the cache if there is no source module. To allow a non-source (compiled only) distribution, the compiled module must be in the source directory, and there must not be a source module with the same name.

A few tips for experts:

- You can use the [`-O`](https://docs.python.org/3.15/using/cmdline.html#cmdoption-O) or [`-OO`](https://docs.python.org/3.15/using/cmdline.html#cmdoption-OO) switches on the Python command to reduce the size of a compiled module. The `-O` removes assert statements, the `-OO` removes both assert statements and __doc__ strings. Since some programs may rely on having these available, you should only use this option if you know what you're doing. "Optimized" modules have an `opt-` tag and are usually smaller. Future releases may change the effects of optimization.
- A program doesn't run any faster when it is read from a `.pyc` file than when it is read from a `.py` file; the only thing that's faster about `.pyc` files is the speed with which they are loaded.
- The module [`compileall`](https://docs.python.org/3.15/library/compileall.html#module-compileall) can create .pyc files for all modules in a directory.
- For more details on this process, including a flow chart of the decisions, see [**PEP 3147**](https://peps.python.org/pep-3147/).

## 6.2. Standard Modules

Python comes with a library of standard modules, described in a separate document, the Python Library Reference (hereinafter "Library Reference"). Some modules are built into the interpreter; these provide access to operations that are not part of the core of the language but are nevertheless built in, either for efficiency or to provide access to operating system primitives such as system calls. The set of such modules is a configuration option which also depends on the underlying platform. For example, the [`winreg`](https://docs.python.org/3.15/library/winreg.html#module-winreg) module is only provided on Windows systems. One particular module deserves some attention: [`sys`](https://docs.python.org/3.15/library/sys.html#module-sys), which is built into every Python interpreter. The variables `sys.ps1` and `sys.ps2` define the strings used as primary and secondary prompts:

```python
import sys
sys.ps1
# Output: '>>> '
sys.ps2
# Output: '... '
sys.ps1 = 'C> '
# Output: C> print('Yuck!')
# Output: Yuck!
# Output: C>
```

These two variables are only defined if the interpreter is in interactive mode.

The variable `sys.path` is a list of strings that determines the interpreter's search path for modules. It is initialized to a default path taken from the environment variable [`PYTHONPATH`](https://docs.python.org/3.15/using/cmdline.html#envvar-PYTHONPATH), or from a built-in default if `PYTHONPATH` is not set. You can modify it using standard list operations:

```python
import sys
sys.path.append('/ufs/guido/lib/python')
```

## 6.3. The [`dir()`](https://docs.python.org/3.15/library/functions.html#dir) Function

The built-in function [`dir()`](https://docs.python.org/3.15/library/functions.html#dir) is used to find out which names a module defines. It returns a sorted list of strings:

```python
import fibo, sys
dir(fibo)
# Output: ['__name__', 'fib', 'fib2']
dir(sys)
# Output: ['__breakpointhook__', '__displayhook__', '__doc__', '__excepthook__',
# Output:  '__interactivehook__', '__loader__', '__name__', '__package__', '__spec__',
# Output:  '__stderr__', '__stdin__', '__stdout__', '__unraisablehook__',
# Output:  '_clear_type_cache', '_current_frames', '_debugmallocstats', '_framework',
# Output:  '_getframe', '_git', '_home', '_xoptions', 'abiflags', 'addaudithook',
# Output:  'api_version', 'argv', 'audit', 'base_exec_prefix', 'base_prefix',
# Output:  'breakpointhook', 'builtin_module_names', 'byteorder', 'call_tracing',
# Output:  'callstats', 'copyright', 'displayhook', 'dont_write_bytecode', 'exc_info',
# Output:  'excepthook', 'exec_prefix', 'executable', 'exit', 'flags', 'float_info',
# Output:  'float_repr_style', 'get_asyncgen_hooks', 'get_coroutine_origin_tracking_depth',
# Output:  'getallocatedblocks', 'getdefaultencoding', 'getdlopenflags',
# Output:  'getfilesystemencodeerrors', 'getfilesystemencoding', 'getprofile',
# Output:  'getrecursionlimit', 'getrefcount', 'getsizeof', 'getswitchinterval',
# Output:  'gettrace', 'hash_info', 'hexversion', 'implementation', 'int_info',
# Output:  'intern', 'is_finalizing', 'last_traceback', 'last_type', 'last_value',
# Output:  'maxsize', 'maxunicode', 'meta_path', 'modules', 'path', 'path_hooks',
# Output:  'path_importer_cache', 'platform', 'prefix', 'ps1', 'ps2', 'pycache_prefix',
# Output:  'set_asyncgen_hooks', 'set_coroutine_origin_tracking_depth', 'setdlopenflags',
# Output:  'setprofile', 'setrecursionlimit', 'setswitchinterval', 'settrace', 'stderr',
# Output:  'stdin', 'stdout', 'thread_info', 'unraisablehook', 'version', 'version_info',
# Output:  'warnoptions']
```

Without arguments, [`dir()`](https://docs.python.org/3.15/library/functions.html#dir) lists the names you have defined currently:

```python
a = [1, 2, 3, 4, 5]
import fibo
fib = fibo.fib
dir()
# Output: ['__builtins__', '__name__', 'a', 'fib', 'fibo', 'sys']
```

Note that it lists all types of names: variables, modules, functions, etc.

[`dir()`](https://docs.python.org/3.15/library/functions.html#dir) does not list the names of built-in functions and variables. If you want a list of those, they are defined in the standard module [`builtins`](https://docs.python.org/3.15/library/builtins.html#module-builtins):

```python
import builtins
dir(builtins)
# Output: ['ArithmeticError', 'AssertionError', 'AttributeError', 'BaseException',
# Output:  'BlockingIOError', 'BrokenPipeError', 'BufferError', 'BytesWarning',
# Output:  'ChildProcessError', 'ConnectionAbortedError', 'ConnectionError',
# Output:  'ConnectionRefusedError', 'ConnectionResetError', 'DeprecationWarning',
# Output:  'EOFError', 'Ellipsis', 'EnvironmentError', 'Exception', 'False',
# Output:  'FileExistsError', 'FileNotFoundError', 'FloatingPointError',
# Output:  'FutureWarning', 'GeneratorExit', 'IOError', 'ImportError',
# Output:  'ImportWarning', 'IndentationError', 'IndexError', 'InterruptedError',
# Output:  'IsADirectoryError', 'KeyError', 'KeyboardInterrupt', 'LookupError',
# Output:  'MemoryError', 'NameError', 'None', 'NotADirectoryError', 'NotImplemented',
# Output:  'NotImplementedError', 'OSError', 'OverflowError',
# Output:  'PendingDeprecationWarning', 'PermissionError', 'ProcessLookupError',
# Output:  'ReferenceError', 'ResourceWarning', 'RuntimeError', 'RuntimeWarning',
# Output:  'StopIteration', 'SyntaxError', 'SyntaxWarning', 'SystemError',
# Output:  'SystemExit', 'TabError', 'TimeoutError', 'True', 'TypeError',
# Output:  'UnboundLocalError', 'UnicodeDecodeError', 'UnicodeEncodeError',
# Output:  'UnicodeError', 'UnicodeTranslateError', 'UnicodeWarning', 'UserWarning',
# Output:  'ValueError', 'Warning', 'ZeroDivisionError', '_', '__build_class__',
# Output:  '__debug__', '__doc__', '__import__', '__name__', '__package__', 'abs',
# Output:  'all', 'any', 'ascii', 'bin', 'bool', 'bytearray', 'bytes', 'callable',
# Output:  'chr', 'classmethod', 'compile', 'complex', 'copyright', 'credits',
# Output:  'delattr', 'dict', 'dir', 'divmod', 'enumerate', 'eval', 'exec', 'exit',
# Output:  'filter', 'float', 'format', 'frozenset', 'getattr', 'globals', 'hasattr',
# Output:  'hash', 'help', 'hex', 'id', 'input', 'int', 'isinstance', 'issubclass',
# Output:  'iter', 'len', 'license', 'list', 'locals', 'map', 'max', 'memoryview',
# Output:  'min', 'next', 'object', 'oct', 'open', 'ord', 'pow', 'print', 'property',
# Output:  'quit', 'range', 'repr', 'reversed', 'round', 'set', 'setattr', 'slice',
# Output:  'sorted', 'staticmethod', 'str', 'sum', 'super', 'tuple', 'type', 'vars',
# Output:  'zip']
```

## 6.4. Packages

Packages are a way of structuring Python's module namespace by using "dotted module names". For example, the module name `A.B` designates a submodule named `B` in a package named `A`. Just like the use of modules saves the authors of different modules from having to worry about each other's global variable names, the use of dotted module names saves the authors of multi-module packages like NumPy or Pillow from having to worry about each other's module names.

Suppose you want to design a collection of modules (a "package") for the uniform handling of sound files and sound data. There are many different sound file formats (usually recognized by their extension, for example: `.wav`, `.aiff`, `.au`), so you may need to create and maintain a growing collection of modules for conversion between the various file formats. There are also many different operations you might want to perform on sound data (such as mixing, adding echo, applying an equalizer function, creating an artificial stereo effect), so in addition you will be writing an endless stream of modules to perform these operations. Here is a possible structure for your package (expressed in terms of a hierarchical filesystem):

```text
sound/                          Top-level package
      __init__.py               Initialize the sound package
      formats/                  Subpackage for file format conversions
              __init__.py
              wavread.py
              wavwrite.py
              aiffread.py
              aiffwrite.py
              auread.py
              auwrite.py
              ...
      effects/                  Subpackage for sound effects
              __init__.py
              echo.py
              surround.py
              reverse.py
              ...
      filters/                  Subpackage for filters
              __init__.py
              equalizer.py
              vocoder.py
              karaoke.py
              ...
```

When importing the package, Python searches through the directories on `sys.path` looking for the package subdirectory.

The `__init__.py` files are required to make Python treat directories containing the file as packages (unless using a [namespace package](https://docs.python.org/3.15/glossary.html#term-namespace-package), a relatively advanced feature). This prevents directories with a common name, such as `string`, from unintentionally hiding valid modules that occur later on the module search path. In the simplest case, `__init__.py` can just be an empty file, but it can also execute initialization code for the package or set the `__all__` variable, described later.

Users of the package can import individual modules from the package, for example:

```python
import sound.effects.echo
```

This loads the submodule `sound.effects.echo`. It must be referenced with its full name.

```python
sound.effects.echo.echofilter(input, output, delay=0.7, atten=4)
```

An alternative way of importing the submodule is:

```python
from sound.effects import echo
```

This also loads the submodule `echo`, and makes it available without its package prefix, so it can be used as follows:

```python
echo.echofilter(input, output, delay=0.7, atten=4)
```

Yet another variation is to import the desired function or variable directly:

```python
from sound.effects.echo import echofilter
```

Again, this loads the submodule `echo`, but this makes its function `echofilter()` directly available:

```python
echofilter(input, output, delay=0.7, atten=4)
```

Note that when using `from package import item`, the item can be either a submodule (or subpackage) of the package, or some other name defined in the package, like a function, class or variable. The `import` statement first tests whether the item is defined in the package; if not, it assumes it is a module and attempts to load it. If it fails to find it, an [`ImportError`](https://docs.python.org/3.15/library/exceptions.html#ImportError) exception is raised.

Conversely, when using syntax like `import item.subitem.subsubitem`, each item except for the last must be a package; the last item can be a module or a package but can't be a class or function or variable defined in the previous item.

### 6.4.1. Importing * From a Package

Now what happens when the user writes `from sound.effects import *`? Ideally, one would hope that this goes out to the filesystem, finds which submodules are present in the package, and imports them all. This could take a long time and importing submodules might have unwanted side effects that should only happen when the submodule is explicitly imported.

The only solution is for the package author to provide an explicit index of the package. The [`import`](https://docs.python.org/3.15/reference/simple_stmts.html#import) statement uses the following convention: if a package's `__init__.py` code defines a list named `__all__`, it is taken to be the list of module names that should be imported when `from package import *` is encountered. It is up to the package author to keep this list up-to-date when a new version of the package is released. Package authors may also decide not to support it, if they don't see a use for importing `*` from their package. For example, the file `sound/effects/__init__.py` might contain the following code:

```python
__all__ = ["echo", "surround", "reverse"]
```

This would mean that `from sound.effects import *` would import the three named submodules of the `sound.effects` package.

Note that a submodule may be affected by names defined locally. For example, if you added a `reverse` function to the `sound/effects/__init__.py` file, `from sound.effects import *` would only import the `echo` and `surround` submodules, but **not** the `reverse` submodule, since it is shadowed by the locally defined `reverse` function:

```python
__all__ = [
    "echo",      # points to 'echo.py' file
    "surround",  # points to 'surround.py' file
    "reverse",   # !!! now points to 'reverse' function !!!
]

def reverse(msg: str):  # <-- this name will shadow the 'reverse.py' submodule
    return msg[::-1]    #     for the 'from sound.effects import *' case
```

If `__all__` is not defined, the statement `from sound.effects import *` does *not* import all submodules from the package `sound.effects` into the current namespace; it only ensures that the package `sound.effects` has been imported (possibly running any initialization code in `__init__.py`) and then imports whatever names are defined in the package. This includes any names defined (and submodules explicitly loaded) by `__init__.py`. It also includes any submodules of the package that were explicitly loaded by previous [`import`](https://docs.python.org/3.15/reference/simple_stmts.html#import) statements. Consider this code:

```python
import sound.effects.echo
import sound.effects.surround
from sound.effects import *
```

In this example, the `echo` and `surround` modules are imported in the current namespace because they are defined in the `sound.effects` package when the `from...import` statement is executed. (This also works when `__all__` is defined.)

Although certain modules are designed to export only names that follow certain patterns when you use `import *`, it is still considered bad practice in production code.

Remember, there is nothing wrong with using `from package import specific_submodule`! In fact, this is the recommended notation unless the importing module needs to use submodules with the same name from different packages.

### 6.4.2. Intra-package References

When packages are structured into subpackages (as with the `sound` package in the example), you can use absolute imports to refer to submodules of sibling packages. For example, if the module `sound.filters.vocoder` needs to use the `echo` module in the `sound.effects` package, it can use `from sound.effects import echo`.

You can also write relative imports, with the `from module import name` form of import statement. These imports use leading dots to indicate the current and parent packages involved in the relative import. From the `surround` module for example, you might use:

```python
from . import echo
from .. import formats
from ..filters import equalizer
```

Note that relative imports are based on the name of the package the current module belongs to. Since the main module (the script run directly) has no package, modules intended for use as the main module of a Python application must always use absolute imports.
