# 03 Context Managers and with

Reference: the outline of the corresponding context managers and else blocks topic in *Fluent Python*. Companion code: `companion-lab/03-context-managers/main.py`. The explanation and examples are originally worded, not copied from the book.

## Lesson goals

- Explain when `__enter__` / `__exit__` are called and what their return values mean.
- Write your own context managers both as a class and with `@contextmanager`.
- Use `contextlib.suppress` and `ExitStack` for ignoring exceptions and for a dynamic number of resources.
- Open multiple resources in one `with` line and know the exit order.
- Distinguish the meanings of else after try / for / while.

## The problem: resources must be released

Files must be closed, connections returned, locks released. Doing it manually is easy to forget, and even easier when an error occurs midway:

```python
f = open("a.txt")
data = f.read()   # if this errors, the close below never runs
f.close()
```

`with` solves it:

```python
with open("a.txt", encoding="utf-8") as f:
    data = f.read()
# leaving the indented block closes the file automatically, even on error
```

## How it works: return-value semantics of `__enter__` and `__exit__`

Objects that can go in a with statement implement two special methods, together called the context management protocol:

- `__enter__(self)`: called when entering the block; its **return value is assigned to the variable after as**. Note that as does not necessarily receive the object itself — for example, `open`'s `__enter__` returns the file object itself, while some managers' `__enter__` returns something else (a database connection returning a cursor, say). Without as, the return value is discarded and only the enter/exit side effects are used.
- `__exit__(self, exc_type, exc_value, traceback)`: called when leaving the block to clean up, **whether the block ended normally or raised**. The three parameters describe any exception in the block: all `None` on normal completion, or the exception type, exception instance, and traceback object if one was raised, so the manager can decide how to clean up (a transaction, for instance: commit with no exception, rollback with one).
- The **return value of `__exit__` decides the exception's fate**: returning a truthy value (True) means "I handled the exception; swallow it", and the program continues; returning a falsy value (False or None, the default) means not handled, and the exception keeps bubbling up. Generally return False; only managers that explicitly suppress a certain kind of exception return True.

Write a timer yourself:

```python
import time
class Timer:
    def __enter__(self):
        self.start = time.time()
        return self
    def __exit__(self, exc_type, exc_value, traceback):
        print(f"耗时 {time.time()-self.start:.3f}s")
        return False          # do not swallow exceptions

with Timer():
    time.sleep(0.05)
```

## The @contextmanager shorthand

Writing it with a generator is shorter; `contextlib.contextmanager` turns a generator function that yields exactly once into a context manager factory:

```python
from contextlib import contextmanager

@contextmanager
def timer():
    start = time.time()
    try:
        yield                 # the yielded value goes to the as variable
    finally:
        print(f"耗时 {time.time()-start:.3f}s")
```

The yield is the dividing line: before it is the entry logic (equivalent to `__enter__`), after it the exit cleanup (equivalent to `__exit__`); try/finally guarantees cleanup even on error. This is a fusion of generators (checklist 0.7) and decorators (0.4).

Details: when the block raises, the exception is re-raised at the yield point (thrown into the generator), so it can be caught in an except clause — catching it without re-raising swallows the exception (equivalent to `__exit__` returning True), while not catching it or re-raising lets it keep bubbling. If you only want cleanup and do not care about exceptions, use try/finally. One more hard rule: **yield exactly once** — yielding twice or not at all errors on exit.

A manager decorated with `@contextmanager` can also be used as a decorator (`@timer()` wrapping a whole function), because underneath it inherits from `ContextDecorator`; for a class version to do double duty, inherit from `contextlib.ContextDecorator`.

## suppress: explicitly ignore a kind of exception

```python
from contextlib import suppress
import os

with suppress(FileNotFoundError):
    os.remove("可能不存在.txt")    # if it does not exist, fine — no error
```

`suppress` writes "try/except some exception: pass" declaratively: at a glance you see what is ignored and over what scope. Ignore only specific, anticipated exceptions; do not `suppress(Exception)` wholesale — that hides bugs just like a bare except. The exception-context suppression mentioned in the previous chapter (`raise ... from None`) governs traceback display, while `suppress` governs the exception itself; do not confuse them.

## ExitStack: when the number of resources is known only at runtime

Open several resources in one line: `with open(a) as fa, open(b) as fb:`. This is equivalent to nested with statements, exiting in **reverse order** (last opened, first closed, matching dependencies).

But when the number of resources is decided at runtime (opening a batch of files the user passed in, say), use `contextlib.ExitStack` to register them dynamically:

```python
from contextlib import ExitStack

with ExitStack() as stack:
    files = [stack.enter_context(open(p, encoding="utf-8")) for p in paths]
    # do things with files; on leaving the block, stack closes them all in reverse order, even on error
```

`enter_context` enters a manager and registers its exit action; `stack.callback(func, *args)` can also register arbitrary cleanup functions. ExitStack is itself a context manager; on exit it runs the registered actions in reverse order. If opening fails halfway, the ones already registered are still cleaned up — nothing leaks.

## Aside: the three meanings of else blocks

else does not only pair with if; Python has three more "run only on normal completion" else clauses, the same idea as the previous chapter's try/else:

- `try ... else`: runs only if no exception was raised (covered in the previous chapter).
- `for ... else`: runs only if the loop was **not broken out of** and iterated to completion. The classic use is searching: break when found, and let else report not found.
- `while ... else`: runs only when the condition turns false for a normal exit, not when broken out of.

```python
for name in names:
    if name == target:
        print("找到了")
        break
else:
    print("没找到")        # reached only after iterating fully without break
```

## Common scenarios

Files, database connections and transactions, thread locks, temporary files and directories, HTTP client sessions, changing the working directory (`contextlib.chdir`, 3.11+). The test: anything with paired "prepare on entry, must clean up on exit" actions suits a context manager, with `with` wrapping its scope of use.

## Hands-on exercises

Open `companion-lab/03-context-managers/main.py`, run it once, then modify:

1. Deliberately raise an exception inside a `with Timer():` block; confirm the elapsed time still prints and the exception still bubbles (catch it in an outer try to see).
2. Write a manager returning True that swallows a specified exception, then change it to swallow only `ValueError` and let others through; compare with the `suppress` spelling.
3. Use ExitStack to open three temporary files at once, write to them, read them back, and confirm `f.closed` is True for all after the block.
4. Remove the try/finally from the `@contextmanager` timer, leaving only the code before and after yield; raise inside the block and see whether cleanup still runs.

## Common pitfalls

- **Casually returning True from `__exit__`**: exceptions are silently swallowed and bugs hide. Default to False/None.
- **Treating the as variable as the manager itself**: as receives `__enter__`'s return value, which may not be the manager object; check the docs or print to confirm.
- **Yielding twice or not at all in @contextmanager**: raises RuntimeError on exit. Guarantee exactly once.
- **Forgetting try/finally in @contextmanager**: the moment the block raises, cleanup code after yield is skipped — the same pitfall as manually forgetting close.
- **Too large a with block**: keeping a file open through a pile of unrelated computation stretches resource usage; leave the block as soon as you are done.
- **Reusing manager objects**: some managers (file objects, say) are exhausted after one use and cannot enter a second with; `@contextmanager` builds a fresh one per call and has no such issue.

## Project cross-reference

Reading .env config, writing log files, and later database sessions and model HTTP clients all use with. Unreleased connections leak, and at volume the service dies, so with is the default habit; use ExitStack to guarantee cleanup when opening files in bulk or connections dynamically.

## Summary

Behind `with` is the `__enter__`/`__exit__` protocol: enter's return value goes to as, exit always runs, and its return value decides whether exceptions are swallowed. Write simple managers with `@contextmanager` + try/finally; ignore specified exceptions with `suppress`; handle a dynamic number of resources with `ExitStack`; open multiple resources in one with line and exit in reverse order. The else of for/while/try all mean "run only on normal completion".

## Chapter self-check

1. If the with block raises, does `__exit__` still run? Is the exception swallowed? What decides?
2. What does the variable after as receive?
3. Why wrap yield in try/finally in @contextmanager? How many times may it yield?
4. When the number of resources is known only at runtime, what tool do you use? What is the exit order?
5. When does the else of `for ... else` run?

<details><summary>Answers</summary>

1. It runs; by default it does not swallow — only a truthy return from `__exit__` swallows.
2. `__enter__`'s return value (the yielded value in the generator version), which may not be the manager itself.
3. To guarantee cleanup code runs even when the block errors; exactly one yield.
4. `contextlib.ExitStack` for dynamic registration; reverse-order exit, last opened first closed.
5. When the loop was not broken out of and iterated to completion.

</details>
