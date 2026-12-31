# Stage 0 Python Learning · 08: 8. Errors and Exceptions

> Reference: [Python official tutorial 3.15 · 8. Errors and Exceptions](https://docs.python.org/3.15/tutorial/errors.html), produced by the Python Software Foundation (PSF License); the following is the official body text verbatim. Companion code: `python-lab/08-errors/main.py`.

## Section Goals

- Be able to distinguish syntax errors from exceptions, and read the last line of a traceback;
- Be able to handle exceptions with `try` / `except` / `else` / `finally`, and understand exception matching and `as` binding;
- Be able to raise exceptions with `raise`, and understand exception chaining and `raise ... from ...`;
- Be able to define user-defined exceptions, and use `with` for predefined clean-up actions;
- Know how to use `ExceptionGroup` / `except*` and `add_note()`.

Until now error messages haven't been more than mentioned, but if you have tried out the examples you probably have seen some. There are (at least) two distinguishable kinds of errors: *syntax errors* and *exceptions*.

## 8.1. Syntax Errors

Syntax errors, also known as parsing errors, are perhaps the most common kind of complaint you get while you are still learning Python:

```python
while True print('Hello world')
# Output:   File "<stdin>", line 1
# Output:     while True print('Hello world')
# Output:                ^^^^^
# Output: SyntaxError: invalid syntax
```

The parser repeats the offending line and displays a little 'arrow' pointing at the earliest point in the line where the error was detected. The error is caused by (or at least detected at) the token preceding the arrow: in the example, the error is detected at the function [`print()`](https://docs.python.org/3.15/library/functions.html#print), since a colon (':') is missing before it.

File name and line number are printed so you know where to look in case the input came from a script.

## 8.2. Exceptions

Even if a statement or expression is syntactically correct, it may cause an error when an attempt is made to execute it. Errors detected during execution are called *exceptions* and are not unconditionally fatal: you will soon learn how to handle them in Python programs. Most exceptions are not handled by programs, however, and result in error messages as shown here:

```python
10 * (1/0)
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output:     10 * (1/0)
# Output:           ~^~
# Output: ZeroDivisionError: division by zero
4 + spam*3
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output:     4 + spam*3
# Output:         ^^^^
# Output: NameError: name 'spam' is not defined
'2' + 2
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output:     '2' + 2
# Output:     ~~~~^~~
# Output: TypeError: can only concatenate str (not "int") to str
```

The last line of the error message indicates what happened. Exceptions come in different types, and the type is printed as part of the message: the types in the example are [`ZeroDivisionError`](https://docs.python.org/3.15/library/exceptions.html#ZeroDivisionError), [`NameError`](https://docs.python.org/3.15/library/exceptions.html#NameError) and [`TypeError`](https://docs.python.org/3.15/library/exceptions.html#TypeError). The string printed as the exception type is the name of the built-in exception that occurred. This is true for all built-in exceptions, but need not be true for user-defined exceptions (although it is a useful convention). Standard exception names are built-in identifiers (not reserved keywords).

The rest of the line is a detail based on the type of exception and what caused it.

The preceding part of the error message shows the context where the exception happened, in the form of a stack traceback. In general it contains a stack traceback listing source lines; however, it will not display lines read from standard input.

[Built-in Exceptions](https://docs.python.org/3.15/library/exceptions.html) lists the built-in exceptions and their meanings.

## 8.3. Handling Exceptions

It is possible to write programs that handle selected exceptions. Look at the following example, which asks the user for input until a valid integer has been entered, but allows the user to interrupt the program (using `Control`-`C` or whatever the operating system supports); note that a user-generated interruption is signalled by raising the [`KeyboardInterrupt`](https://docs.python.org/3.15/library/exceptions.html#KeyboardInterrupt) exception.

```python
while True:
    try:
        x = int(input("Please enter a number: "))
        break
    except ValueError:
        print("Oops!  That was no valid number.  Try again...")

```

The [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) statement works as follows.

- First, the *try clause* (the statement(s) between the [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) and [`except`](https://docs.python.org/3.15/reference/compound_stmts.html#except) keywords) is executed.
- If no exception occurs, the *except clause* is skipped and execution of the [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) statement is finished.
- If an exception occurs during execution of the [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) clause, the rest of the clause is skipped. Then if its type matches the exception named after the [`except`](https://docs.python.org/3.15/reference/compound_stmts.html#except) keyword, the *except clause* is executed, and then execution continues after the try/except block.
- If an exception occurs which does not match the exception named in the *except clause*, it is passed on to outer [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) statements; if no handler is found, it is an *unhandled exception* and execution stops with a message as shown above.

A [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) statement may have more than one *except clause*, to specify handlers for different exceptions. At most one handler will be executed. Handlers only handle exceptions that occur in the corresponding *try clause*, not in other handlers of the same `try` statement. An *except clause* may name multiple exceptions as a parenthesized tuple, for example:

```python
except RuntimeError, TypeError, NameError:
    pass
```

An [`except`](https://docs.python.org/3.15/reference/compound_stmts.html#except) clause with a class that matches an exception will also match exception subclasses (but not the other way around — an *except clause* listing a derived class will not match its base class). For example, the following code will print B, C, D in that order:

```python
class B(Exception):
    pass

class C(B):
    pass

class D(C):
    pass

for cls in [B, C, D]:
    try:
        raise cls()
    except D:
        print("D")
    except C:
        print("C")
    except B:
        print("B")
```

Note that if the *except clauses* were reversed (with `except B` first), it would have printed B, B, B — the first matching *except clause* is triggered.

When an exception occurs, it may have an associated value, also known as the exception's *argument*. The presence and type of the argument depend on the exception type.

The *except clause* may specify a variable after the exception name. The variable is bound to an exception instance with the arguments stored in instance.args. For convenience, the built-in exception types define [`__str__()`](https://docs.python.org/3.15/reference/datamodel.html#object.__str__) to print all the arguments without accessing `.args`.

```python
try:
    raise Exception('spam', 'eggs')
except Exception as inst:
    print(type(inst))    # the exception type
    print(inst.args)     # arguments stored in .args
    print(inst)          # __str__ allows args to be printed directly,
                         # but may be overridden in exception subclasses
    x, y = inst.args     # unpack args
    print('x =', x)
    print('y =', y)

# Output: <class 'Exception'>
# Output: ('spam', 'eggs')
# Output: ('spam', 'eggs')
# Output: x = spam
# Output: y = eggs
```

The [`__str__()`](https://docs.python.org/3.15/reference/datamodel.html#object.__str__) output for unhandled exceptions is printed as the last part ('detail') of the message for exceptions.

[`BaseException`](https://docs.python.org/3.15/library/exceptions.html#BaseException) is the common base class of all exceptions. One of its subclasses, [`Exception`](https://docs.python.org/3.15/library/exceptions.html#Exception), is the base class of all the non-fatal exceptions. Exceptions which are not subclasses of `Exception` are typically not handled, because they are used to indicate that the program should terminate. They include [`SystemExit`](https://docs.python.org/3.15/library/exceptions.html#SystemExit) which is raised by [`sys.exit()`](https://docs.python.org/3.15/library/sys.html#sys.exit) and [`KeyboardInterrupt`](https://docs.python.org/3.15/library/exceptions.html#KeyboardInterrupt) which is raised when a user wishes to interrupt the program.

[`Exception`](https://docs.python.org/3.15/library/exceptions.html#Exception) can be used as a wildcard, catching (almost) everything. However, good practice is to be as specific as possible with the types of exceptions that we intend to handle, and to allow any unexpected exceptions to propagate on.

A common pattern for handling [`Exception`](https://docs.python.org/3.15/library/exceptions.html#Exception) is to print or log the exception, then re-raise it (allowing a caller to handle the exception as well):

```python
import sys

try:
    f = open('myfile.txt')
    s = f.readline()
    i = int(s.strip())
except OSError as err:
    print("OS error:", err)
except ValueError:
    print("Could not convert data to an integer.")
except Exception as err:
    print(f"Unexpected {err=}, {type(err)=}")
    raise
```

The [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) ... [`except`](https://docs.python.org/3.15/reference/compound_stmts.html#except) statement has an optional *else clause*, which, when present, must follow all *except clauses*. It is useful for code that must be executed if the *try clause* does not raise an exception. For example:

```python
for arg in sys.argv[1:]:
    try:
        f = open(arg, 'r')
    except OSError:
        print('cannot open', arg)
    else:
        print(arg, 'has', len(f.readlines()), 'lines')
        f.close()
```

The use of the `else` clause is better than adding additional code to the [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) clause because it avoids accidentally catching an exception that wasn't raised by the code being protected by the `try` ... `except` statement.

Exception handlers don't just handle exceptions that occur immediately in the *try clause*, but also those that occur inside functions that are called (even indirectly) in the *try clause*. For example:

```python
def this_fails():
    x = 1/0

try:
    this_fails()
except ZeroDivisionError as err:
    print('Handling run-time error:', err)

# Output: Handling run-time error: division by zero
```

## 8.4. Raising Exceptions

The [`raise`](https://docs.python.org/3.15/reference/simple_stmts.html#raise) statement allows the programmer to force a specified exception to occur. For example:

```python
raise NameError('HiThere')
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output:     raise NameError('HiThere')
# Output: NameError: HiThere
```

The sole argument to [`raise`](https://docs.python.org/3.15/reference/simple_stmts.html#raise) indicates the exception to be raised. This must be either an exception instance or an exception class (a class that derives from [`BaseException`](https://docs.python.org/3.15/library/exceptions.html#BaseException), such as [`Exception`](https://docs.python.org/3.15/library/exceptions.html#Exception) or one of its subclasses). If an exception class is passed, it will be implicitly instantiated by calling its constructor without arguments:

```python
raise ValueError  # shorthand for 'raise ValueError()'
```

If you need to determine whether an exception was raised but don't intend to handle it, a simpler form of the [`raise`](https://docs.python.org/3.15/reference/simple_stmts.html#raise) statement allows you to re-raise the exception:

```python
try:
    raise NameError('HiThere')
except NameError:
    print('An exception flew by!')
    raise

# Output: An exception flew by!
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 2, in <module>
# Output:     raise NameError('HiThere')
# Output: NameError: HiThere
```

## 8.5. Exception Chaining

If an unhandled exception occurs inside an [`except`](https://docs.python.org/3.15/reference/compound_stmts.html#except) section, it will have the exception being handled attached to it and included in the error message:

```python
try:
    open("database.sqlite")
except OSError:
    raise RuntimeError("unable to handle error")

# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 2, in <module>
# Output:     open("database.sqlite")
# Output:     ~~~~^^^^^^^^^^^^^^^^^^^
# Output: FileNotFoundError: [Errno 2] No such file or directory: 'database.sqlite'

# Output: During handling of the above exception, another exception occurred:

# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 4, in <module>
# Output:     raise RuntimeError("unable to handle error")
# Output: RuntimeError: unable to handle error
```

To indicate that an exception is a direct consequence of another, the [`raise`](https://docs.python.org/3.15/reference/simple_stmts.html#raise) statement allows an optional `from` clause:

```python
# exc must be exception instance or None.
raise RuntimeError from exc
```

This can be useful when you are transforming exceptions. For example:

```python
def func():
    raise ConnectionError

try:
    func()
except ConnectionError as exc:
    raise RuntimeError('Failed to open database') from exc

# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 2, in <module>
# Output:     func()
# Output:     ~~~~^^
# Output:   File "<stdin>", line 2, in func
# Output: ConnectionError

# Output: The above exception was the direct cause of the following exception:

# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 4, in <module>
# Output:     raise RuntimeError('Failed to open database') from exc
# Output: RuntimeError: Failed to open database
```

It also allows disabling automatic exception chaining using the `from None` idiom:

```python
try:
    open('database.sqlite')
except OSError:
    raise RuntimeError from None

# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 4, in <module>
# Output:     raise RuntimeError from None
# Output: RuntimeError
```

See [Built-in Exceptions](https://docs.python.org/3.15/library/exceptions.html) for more information on exception chaining.

## 8.6. User-defined Exceptions

Programs may name their own exceptions by creating a new exception class (see [Classes](https://docs.python.org/3.15/tutorial/classes.html) for more about Python classes). Exceptions should typically be derived from the [`Exception`](https://docs.python.org/3.15/library/exceptions.html#Exception) class, either directly or indirectly.

Exception classes can be defined which do anything any other class can do, but are usually kept simple, often only offering a number of attributes that allow information about the error to be extracted by handlers for the exception.

Most exceptions are defined with names that end in "Error", similar to the naming of the standard exceptions.

Many standard modules define their own exceptions to report errors that may occur in functions they define.

## 8.7. Defining Clean-up Actions

The [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) statement has another optional clause which is intended to define clean-up actions that must be executed under all circumstances. For example:

```python
try:
    raise KeyboardInterrupt
finally:
    print('Goodbye, world!')

# Output: Goodbye, world!
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 2, in <module>
# Output:     raise KeyboardInterrupt
# Output: KeyboardInterrupt
```

If a [`finally`](https://docs.python.org/3.15/reference/compound_stmts.html#finally) clause is present, the `finally` clause will execute as the last task before the [`try`](https://docs.python.org/3.15/reference/compound_stmts.html#try) statement completes. The `finally` clause runs whether or not the `try` statement produces an exception. The following points discuss more complex cases when an exception occurs:

- If an exception occurs during execution of the `try` clause, the exception may be handled by an [`except`](https://docs.python.org/3.15/reference/compound_stmts.html#except) clause. If the exception is not handled by an `except` clause, the exception is re-raised after the `finally` clause has been executed.
- An exception could occur during execution of an `except` or `else` clause. Again, the exception is re-raised after the `finally` clause has been executed.
- If the `finally` clause executes a [`break`](https://docs.python.org/3.15/reference/simple_stmts.html#break), [`continue`](https://docs.python.org/3.15/reference/simple_stmts.html#continue) or [`return`](https://docs.python.org/3.15/reference/simple_stmts.html#return) statement, exceptions are not re-raised. This can be confusing, so its use is discouraged. Starting with version 3.14, the compiler will emit a [`SyntaxWarning`](https://docs.python.org/3.15/library/exceptions.html#SyntaxWarning) for it (see [**PEP 765**](https://peps.python.org/pep-765/)).
- If the `try` statement reaches a [`break`](https://docs.python.org/3.15/reference/simple_stmts.html#break), [`continue`](https://docs.python.org/3.15/reference/simple_stmts.html#continue) or [`return`](https://docs.python.org/3.15/reference/simple_stmts.html#return) statement, the `finally` clause will execute just prior to the execution of the `break`, `continue` or `return` statement.
- If a `finally` clause includes a `return` statement, the returned value will be the one from the `finally` clause's `return` statement, not the value from the `try` clause's `return` statement. This can be confusing, so its use is discouraged. Starting with version 3.14, the compiler will emit a [`SyntaxWarning`](https://docs.python.org/3.15/library/exceptions.html#SyntaxWarning) for it (see [**PEP 765**](https://peps.python.org/pep-765/)).

For example:

```python
def bool_return():
    try:
        return True
    finally:
        return False

bool_return()
# Output: False
```

Here is a more complicated example:

```python
def divide(x, y):
    try:
        result = x / y
    except ZeroDivisionError:
        print("division by zero!")
    else:
        print("result is", result)
    finally:
        print("executing finally clause")

divide(2, 1)
# Output: result is 2.0
# Output: executing finally clause
divide(2, 0)
# Output: division by zero!
# Output: executing finally clause
divide("2", "1")
# Output: executing finally clause
# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 1, in <module>
# Output:     divide("2", "1")
# Output:     ~~~~~~^^^^^^^^^^
# Output:   File "<stdin>", line 3, in divide
# Output:     result = x / y
# Output:               ~~^~~
# Output: TypeError: unsupported operand type(s) for /: 'str' and 'str'
```

As can be seen, the [`finally`](https://docs.python.org/3.15/reference/compound_stmts.html#finally) clause is executed in any event. The [`TypeError`](https://docs.python.org/3.15/library/exceptions.html#TypeError) raised by dividing two strings is not handled by the [`except`](https://docs.python.org/3.15/reference/compound_stmts.html#except) clause and therefore re-raised after the `finally` clause has been executed.

In real world applications, the [`finally`](https://docs.python.org/3.15/reference/compound_stmts.html#finally) clause is useful for releasing external resources (such as files or network connections), regardless of whether the use of the resource was successful.

## 8.8. Predefined Clean-up Actions

Some objects define standard clean-up actions to be undertaken when the object is no longer needed, regardless of whether or not the operation using the object succeeded. Look at the following example, which tries to open a file and print its contents to the screen.

```python
for line in open("myfile.txt"):
    print(line, end="")
```

The problem with this code is that it leaves the file open for an indeterminate amount of time after this part of the code has finished executing. This is not an issue in simple scripts, but can be a problem for larger applications. The [`with`](https://docs.python.org/3.15/reference/compound_stmts.html#with) statement allows objects like files to be used in a way that ensures they are always cleaned up promptly and correctly.

```python
with open("myfile.txt") as f:
    for line in f:
        print(line, end="")
```

After the statement is executed, the file *f* is always closed, even if a problem was encountered while processing the lines. Objects which, like files, provide predefined clean-up actions will indicate this in their documentation.

## 8.9. Raising and Handling Multiple Unrelated Exceptions

There are situations when it is necessary to report several exceptions that have occurred. This is often the case in concurrency frameworks when several tasks may have failed in parallel, but there are other use cases where it is desirable to continue execution and collect multiple errors rather than raise the first exception.

The built-in [`ExceptionGroup`](https://docs.python.org/3.15/library/exceptions.html#ExceptionGroup) wraps a list of exception instances so they can be raised together. It is itself an exception, so it can be caught like any other exception.

```python
def f():
    excs = [OSError('error 1'), SystemError('error 2')]
    raise ExceptionGroup('there were problems', excs)

f()
# Output:   + Exception Group Traceback (most recent call last):
# Output:   |   File "<stdin>", line 1, in <module>
# Output:   |     f()
# Output:   |     ~^^
# Output:   |   File "<stdin>", line 3, in f
# Output:   |     raise ExceptionGroup('there were problems', excs)
# Output:   | ExceptionGroup: there were problems (2 sub-exceptions)
# Output:   +-+---------------- 1 ----------------
# Output:     | OSError: error 1
# Output:     +---------------- 2 ----------------
# Output:     | SystemError: error 2
# Output:     +------------------------------------
try:
    f()
except Exception as e:
    print(f'caught {type(e)}: {e}')

# Output: caught <class 'ExceptionGroup'>: there were problems (2 sub-exceptions)

```

By using `except*` instead of `except`, we can selectively handle only the exceptions in the group that match a certain type. In the following example, a nested exception group is shown, where each `except*` clause extracts exceptions of a certain type from the group, leaving all other exceptions to propagate to other clauses, and eventually be re-raised.

```python
def f():
    raise ExceptionGroup(
        "group1",
        [
            OSError(1),
            SystemError(2),
            ExceptionGroup(
                "group2",
                [
                    OSError(3),
                    RecursionError(4)
                ]
            )
        ]
    )

try:
    f()
except* OSError as e:
    print("There were OSErrors")
except* SystemError as e:
    print("There were SystemErrors")

# Output: There were OSErrors
# Output: There were SystemErrors
# Output:   + Exception Group Traceback (most recent call last):
# Output:   |   File "<stdin>", line 2, in <module>
# Output:   |     f()
# Output:   |     ~^^
# Output:   |   File "<stdin>", line 2, in f
# Output:   |     raise ExceptionGroup(
# Output:   |     ...<12 lines>...
# Output:   |     )
# Output:   | ExceptionGroup: group1 (1 sub-exception)
# Output:   +-+---------------- 1 ----------------
# Output:     | ExceptionGroup: group2 (1 sub-exception)
# Output:     +-+---------------- 1 ----------------
# Output:       | RecursionError: 4
# Output:       +------------------------------------

```

Note that the exceptions nested in an exception group must be instances, not types. This is because in practice, these exceptions are usually ones that have already been raised and caught by the program, following a pattern like this:

```python
excs = []
for test in tests:
    try:
        test.run()
    except Exception as e:
        excs.append(e)

if excs:
   raise ExceptionGroup("Test Failures", excs)

```

## 8.10. Enriching Exceptions with Notes

When an exception is created to be raised, it is usually initialized with information that describes the error that occurred. In some cases, it is useful to add information after the exception was caught. For this purpose, exceptions have a `add_note(note)` method that accepts a string and adds it to the exception's notes list. The standard traceback renders all notes, in the order they were added, after the exception.

```python
try:
    raise TypeError('bad type')
except Exception as e:
    e.add_note('Add some information')
    e.add_note('Add some more information')
    raise

# Output: Traceback (most recent call last):
# Output:   File "<stdin>", line 2, in <module>
# Output:     raise TypeError('bad type')
# Output: TypeError: bad type
# Output: Add some information
# Output: Add some more information

```

For example, when collecting exceptions into an exception group, we may want to add context information to the individual errors. In the following, each exception in the group has a note indicating when this error happened.

```python
def f():
    raise OSError('operation failed')

excs = []
for i in range(3):
    try:
        f()
    except Exception as e:
        e.add_note(f'Happened in Iteration {i+1}')
        excs.append(e)

raise ExceptionGroup('We have some problems', excs)
# Output:   + Exception Group Traceback (most recent call last):
# Output:   |   File "<stdin>", line 1, in <module>
# Output:   |     raise ExceptionGroup('We have some problems', excs)
# Output:   | ExceptionGroup: We have some problems (3 sub-exceptions)
# Output:   +-+---------------- 1 ----------------
# Output:     | Traceback (most recent call last):
# Output:     |   File "<stdin>", line 3, in <module>
# Output:     |     f()
# Output:     |     ~^^
# Output:     |   File "<stdin>", line 2, in f
# Output:     |     raise OSError('operation failed')
# Output:     | OSError: operation failed
# Output:     | Happened in Iteration 1
# Output:     +---------------- 2 ----------------
# Output:     | Traceback (most recent call last):
# Output:     |   File "<stdin>", line 3, in <module>
# Output:     |     f()
# Output:     |     ~^^
# Output:     |   File "<stdin>", line 2, in f
# Output:     |     raise OSError('operation failed')
# Output:     | OSError: operation failed
# Output:     | Happened in Iteration 2
# Output:     +---------------- 3 ----------------
# Output:     | Traceback (most recent call last):
# Output:     |   File "<stdin>", line 3, in <module>
# Output:     |     f()
# Output:     |     ~^^
# Output:     |   File "<stdin>", line 2, in f
# Output:     |     raise OSError('operation failed')
# Output:     | OSError: operation failed
# Output:     | Happened in Iteration 3
# Output:     +------------------------------------

```
