# 02 How Decorators Work

Reference: the outline of the corresponding decorators-and-closures topic in *Fluent Python*. Companion code: `companion-lab/02-decorators/main.py`. The explanation and examples are originally worded, not copied from the book.

## Lesson goals

- Explain closures and free variables, and write a stateful counter with `nonlocal`.
- Understand that a decorator is a function that "takes a function and returns a new function", and `@` is just syntactic sugar.
- Write decorators with `functools.wraps` by default, and know what is lost without it.
- Distinguish the layers of no-argument vs. with-argument decorators, and read the three-layer structure.
- Recognize class-implemented decorators and ready-made ones like `functools.lru_cache`.

## Prerequisite: functions are first-class citizens

```python
def greet(): print("hi")
f = greet        # functions can be assigned
f()              # hi

def outer():
    def inner(): print("inner")
    return inner # functions can be defined inside functions and returned
outer()()
```

Decorators are built on these two facts: functions are passed around like ordinary values.

## Closures and free variables

When an inner function references a variable from the outer function, that variable does not disappear even after the outer function returns; it is "packed into" the inner function and carried along. That is a **closure**. The referenced outer variable is called a **free variable**: it is neither a parameter of the inner function nor a local variable defined inside it.

```python
def make_counter():
    count = 0
    def counter():
        nonlocal count      # declare: I am modifying that outer count
        count += 1
        return count
    return counter

c = make_counter()
print(c(), c(), c())       # 1 2 3
```

Key points:

- Merely **reading** a free variable needs no declaration; just use it.
- **Modifying** a free variable requires `nonlocal`. Without it, `count += 1` is treated as defining a new local variable, and since it is read before being written, it raises `UnboundLocalError`.
- `nonlocal` looks for the same-named variable in the nearest enclosing scope; `global` looks at module level. Do not mix them up.
- Each call to `make_counter()` creates an independent `count`; they do not interfere — a closure is "a function plus the environment it captured".
- To verify: `c.__closure__` holds the captured cells and `c.__code__.co_freevars` holds the free variable names. Print them to look; no need to memorize.

Decorators are the classic application of closures: the wrapper captures the original function `func` (a free variable), so after the outer decorator returns, the wrapper can still call it.

## What a decorator is

**A decorator is a function that takes a function and returns a new function**, adding behavior without changing the original function's code:

```python
import time, functools

def timer(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        print(f"{func.__name__} 耗时 {time.time()-start:.3f}s")
        return result
    return wrapper

@timer
def slow():
    time.sleep(0.1)
    return "done"

print(slow())
```

`@timer` is syntactic sugar, equivalent to `slow = timer(slow)`; **the wrapping happens at definition time**, and every later call to slow actually runs the wrapper. The wrapper uses `*args, **kwargs` to accept any arguments, calls the original function, processes the result, and **returns it** — forget the return and the caller gets None.

## Why wraps is mandatory

Without `@functools.wraps(func)`, the wrapped function's `__name__` is "wrapper", its docstring `__doc__` is lost, and its signature becomes `(*args, **kwargs)`. Frameworks identify routes and parameters by function name and signature, so losing them causes strange problems; tracebacks full of "wrapper" are also painful to debug. `wraps` copies metadata such as `__name__`, `__doc__`, and `__module__` onto the wrapper and sets `__wrapped__` to point at the original function (`inspect.signature` can follow it to restore the real signature). Write decorators with wraps by default; there is no good reason to omit it.

## Decorators with arguments: the three-layer structure

```python
def repeat(n):                    # layer 1: takes the decorator's own arguments
    def decorator(func):          # layer 2: the actual decorator, takes the function
        @functools.wraps(func)
        def wrapper(*args, **kwargs):   # layer 3: the wrapper that runs on each call
            result = None
            for _ in range(n):
                result = func(*args, **kwargs)
            return result
        return wrapper
    return decorator

@repeat(3)
def ping(): print("ping")
```

Why the extra layer: `@repeat(3)` first executes `repeat(3)` to get the actual decorator, then uses it to wrap ping — that is, `ping = repeat(3)(ping)`. Each of the three layers handles one thing: the outermost takes configuration (retry count, route path, etc.), the middle takes the decorated function, and the innermost is the logic that actually runs on each call; both the configuration and the original function are captured by closure. Count the parentheses to tell them apart: `@timer` with no parentheses passes the function directly, while `@repeat(3)` with parentheses calls first to build the decorator. Getting this backwards (adding parentheses to a no-argument decorator, or omitting them for one with arguments) is the most common source of errors, and the messages are often baffling — count the layers first.

## Multiple decorators

```python
@a
@b
def f(): ...
```

This is equivalent to `f = a(b(f))`: **b, closest to the function, wraps first** (application order is bottom-up); at call time a's wrapper enters first and b's second, and returns unwind in reverse. Order affects behavior — authenticate first or log first, cache first or time first can give completely different results.

## Class decorators preview

A decorator need not be a function; **any callable** works, including an instance of a class implementing `__call__`. The advantage of a class implementation is that state lives in instance attributes, which is more straightforward than closure + nonlocal:

```python
class CountCalls:
    def __init__(self, func):
        functools.update_wrapper(self, func)   # the class version of wraps
        self.func = func
        self.calls = 0
    def __call__(self, *args, **kwargs):
        self.calls += 1
        return self.func(*args, **kwargs)

@CountCalls
def hello(name):
    return f"你好，{name}"

hello("小明"); hello("小红")
print(hello.calls)   # 2 — state hangs on the instance, inspectable anytime
```

Note that `hello` is now no longer a function but a `CountCalls` instance — callable, with an inspectable `.calls`, but `isinstance(hello, types.FunctionType)` is False. Conversely, a decorator can also decorate **a class itself** (taking a class and returning it, possibly modified); the standard library's `@dataclass`, for example, auto-generates `__init__` and friends for a class. Do not confuse the two kinds of "class decorator": one is "implementing a decorator with a class", the other is "a decorator applied to a class".

## Ready-made decorators: functools.lru_cache

`functools.lru_cache` adds result caching to a function: a second call with the same arguments returns the previous result directly instead of recomputing. LRU stands for Least Recently Used: when the cache is full, the least recently used entry is evicted.

```python
@functools.lru_cache(maxsize=None)   # or @functools.cache on Python 3.9+
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)

print(fib(50))            # without caching this takes forever; with caching it is instant
print(fib.cache_info())   # hits / misses / currsize
```

Prerequisites: arguments must be hashable (numbers, strings, tuples work; lists do not), and the function should be pure — same input, always same output — or the cache returns stale results. Expensive calls with stable results, like model calls or database lookups, are a good fit, but mind that the cache uses memory and vanishes on process restart.

## Hands-on exercises

Open `companion-lab/02-decorators/main.py`, run it once to see the output, then modify it piece by piece:

1. Closure counter: change `make_counter` to add a specified step each time (`make_counter(step)`), and verify two counters do not affect each other.
2. Remove `@functools.wraps` from `timer`, print `slow.__name__` and `slow.__doc__`, and compare with and without.
3. Change `@repeat(3)` to `@repeat` (no parentheses), run it, and see what the error looks like to understand the symptoms of a misaligned three-layer structure.
4. Remove `lru_cache` from `fib` and shrink the argument (e.g. fib(25)); compare timing with and without caching, then print `cache_info()` to see the hits.

## Common pitfalls

- **Forgetting return in the wrapper**: the caller gets None and assumes the original function returns nothing.
- **Forgetting nonlocal when modifying a free variable**: `UnboundLocalError`, or silently creating a new local variable.
- **Closures capture variables, not values**: building functions in a loop, `funcs = [lambda: i for i in range(3)]`, all three return 2 when called because they share the same `i`. Fix: bind the value with a default parameter, `lambda i=i: i`.
- **Decoration runs at definition time**: heavy work or side effects in a decorator run when the module is imported; do not make network requests at decoration time.
- **lru_cache caching what it should not**: unhashable arguments error immediately; results that change (e.g. live prices) come back stale; an unbounded cache eats memory, so set `maxsize` when needed.
- **After a class decorator the name is no longer a function**: frameworks depending on function traits may not recognize it; prefer function implementations, and think closure first when you need state.

## Project cross-reference

FastAPI's `@app.post("/chat")` is a decorator with arguments: it registers the function in the route table and returns the original function (or a wrapper). `@property`, `@staticmethod`, and `@classmethod` are all built-in decorators. When you later add retries, timing, or logging to tool calls, decorators are the cleanest way; for caching repeated model calls, `lru_cache` is the ready-made option.

## Summary

Closures let an inner function carry outer variables, with `nonlocal` for modifying them; a decorator uses a closure to "take a function and return a wrapper function", wrapping at definition time and running the wrapper at call time. No arguments means two layers, with arguments means three — count parentheses to tell. Write decorators with `wraps` to preserve metadata; use a class when you need state; use `lru_cache` for expensive, stable pure functions.

## Chapter self-check

1. When does `@timer` perform the wrapping? What runs at call time?
2. What happens if the wrapper forgets to return?
3. Why does `@repeat(3)` have one more layer than `@timer`? What does each layer take?
4. With two stacked decorators, what are the application order and the call order?
5. Why must modifying an outer variable in a closure use `nonlocal`? What happens without it?
6. What kind of function suits `lru_cache`? What is required of its arguments?

<details><summary>Answers</summary>

1. Wrapping at definition time; the wrapper runs at call time.
2. The caller gets None.
3. `repeat(3)` first builds the decorator, then wraps the function; the three layers take configuration arguments, the decorated function, and call arguments, in that order.
4. Application is bottom-up; calls go outside-in (the upper layer first).
5. Without it, the name is treated as a new local variable, and reading before writing raises `UnboundLocalError`; `nonlocal` declares that you mean the outer one.
6. Pure functions (same input, same output) that are expensive to compute; arguments must be hashable.

</details>
