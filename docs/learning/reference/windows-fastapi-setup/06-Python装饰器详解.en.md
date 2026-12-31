# Python Decorators in Detail: Starting from @app.get("/")

- Date compiled: 2026-12-07.
- Applicable environment: Python 3.13, uv, FastAPI.
- Learning background: Already using `@app.get("/")` in `ai-lab/main.py`; further understanding the `@` syntax.
- Examples in this document: Code marked as a "complete example" can be run on its own; the remaining snippets are for explaining syntax. The examples do not need to overwrite the current FastAPI application.

## 1. What a Decorator Is

A function decorator receives a function and binds the processed result back to the original function name. Common uses include wrapping a function to add behavior such as logging and timing, or registering a function with a framework.

The most common form is:

```python
@decorator
def hello():
    pass
```

In this example, it can be understood as:

```python
def hello():
    pass

hello = decorator(hello)
```

Here, `hello` is the function object, while `hello()` is what actually calls the function.

| Form | Meaning |
| ------------------ | ------------------ |
| `hello` | Gets the function object, which can be assigned or passed to other functions |
| `hello()` | Calls the function and gets the return value of this call |
| `decorator(hello)` | Hands the function to the decorator for processing |
| `@decorator` | Uses decorator syntax above the function definition |

For now, this discusses function decorators. Python also supports class decorators; their principles can be learned later.

Basis: [Python 3.13 official documentation: Function definitions](https://docs.python.org/zh-cn/3.13/reference/compound_stmts.html#function-definitions).

## 2. What the @app.get("/") You Wrote Is Doing

Your FastAPI application contains:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

`@app.get("/")` registers the `root` function below it as the handler for GET requests to the root path.

| Part | Meaning |
| ------ | ------------------------- |
| `app` | The application object created by `app = FastAPI()` |
| `.get` | The method used to declare an HTTP GET path operation |
| `"/"` | The path of this endpoint, i.e. the root path |
| `root` | The function responsible for handling the request when the corresponding request arrives |

From the perspective of decorator syntax, the following is another equivalent form; it is for understanding only and does not need to be added again to the current `main.py`:

```python
from fastapi import FastAPI

app = FastAPI()

async def root():
    return {"message": "Hello World"}

root = app.get("/")(root)
```

Breaking down the last line:

```python
register_get = app.get("/")
root = register_get(root)
```

1. `app.get("/")` creates a decorator based on the path.
2. The resulting decorator receives the `root` function and registers the route.
3. This FastAPI route decorator returns the original function, so `root` here still points to that function.
4. Later, when a `GET /` request arrives, FastAPI calls it according to the route.

What a decorator specifically does is determined by its implementation. This FastAPI decorator is mainly responsible for route registration; the custom example below adds logging by returning a wrapper function.

Basis: [FastAPI official documentation: Path operation decorator](https://fastapi.tiangolo.com/zh/tutorial/first-steps/#define-a-path-operation-decorator).

## 3. Writing Your Own Logging Decorator

The following is a complete example that can be run on its own:

```python
from functools import wraps


def log_call(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        print("开始调用")
        result = func(*args, **kwargs)
        print("调用结束")
        return result

    return wrapper


@log_call
def greet(name):
    return f"你好，{name}"


print(greet(name="小林"))
```

Output:

```text
开始调用
调用结束
你好，小林
```

The execution process is:

```text
定义 greet
    ↓
执行 log_call(greet)，返回 wrapper
    ↓
函数名 greet 绑定到 wrapper
    ↓
调用 greet(name="小林")
    ↓
wrapper 先输出“开始调用”
    ↓
wrapper 调用原始 greet，得到“你好，小林”
    ↓
wrapper 输出“调用结束”，再返回结果
```

### Why Write return wrapper

`return wrapper` hands the wrapper function back to the caller, so that later, when `greet(...)` is called, the wrapper function executes.

`return wrapper()` would call the wrapper function immediately and return the result of that call; the two mean different things. This example should use `return wrapper`.

### Why return result Is Needed

After wrapping, the decorator still has to hand back the original function's result. If it only calls `func(...)` without returning the result, the wrapper function in this example would return `None`.

### What `*args` and `**kwargs` Are

| Form | Use in this example |
| ---------- | -------------------------------- |
| `*args` | Receives and forwards positional arguments, e.g. `greet("小林")` |
| `**kwargs` | Receives and forwards keyword arguments, e.g. `greet(name="小林")` |

The arguments received here are ultimately all passed to the original function `func`.

### What @wraps(func) Is

`wraps` is itself a decorator helper tool. It preserves information such as the original function's name and documentation on the wrapper function, and sets `__wrapped__`, making it easier for tools to find the wrapped original function.

Therefore, `greet.__name__` in this example is still `greet`. `wraps` does not automatically forward arguments or return values for you; those are still done by the `wrapper` code.

Basis: [Python 3.13 official documentation: functools.wraps](https://docs.python.org/zh-cn/3.13/library/functools.html#functools.wraps).

## 4. When Decoration Happens

Two stages need to be distinguished: "applying the decorator" and "calling the decorated function".

| Stage | Logging example in this document | FastAPI route example |
| ------- | ----------------------------- | --------------------------------- |
| When the function definition executes | `log_call` receives the original function and returns `wrapper` | The decorator produced by `app.get("/")` registers the `root` route |
| On later calls | `wrapper` outputs logs, then calls the original function | After a `GET /` request arrives, the framework executes the corresponding path operation function |

In the current project, `main.py` is usually imported by the startup tool, so route registration happens when the module is loaded and these function definitions execute. With auto-reload in development mode, the new process loading the code will also re-register.

Writing a decorator does not necessarily execute the decorated function's body immediately; it depends on the decorator's implementation. Neither the logging decorator in this document nor the FastAPI route decorator executes the original function's business logic during the decoration stage.

## 5. Why Some Decorators Have Parentheses After Them

Compare the two forms:

```python
@log_call
def greet(name):
    return f"你好，{name}"
```

```python
@app.get("/")
async def root():
    return {"message": "Hello World"}
```

`@log_call` passes the function below directly to `log_call`.

`@app.get("/")` first executes `app.get("/")` to obtain a decorator, then passes the function below to the obtained decorator. The `"/"` inside the parentheses is used to configure the path.

You can also write your own decorator with configuration. The following is a complete example that can be run on its own:

```python
from functools import wraps


def log_with_label(label):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            print(f"[{label}] 开始调用")
            return func(*args, **kwargs)

        return wrapper

    return decorator


@log_with_label("学习")
def hello():
    return "Hello World"


print(hello())
```

Output:

```text
[学习] 开始调用
Hello World
```

The decoration process in this example can be understood as `hello = log_with_label("学习")(hello)`: first pass the configuration, then pass the function, and only later call the decorated function.

## 6. How to Wrap an async def Function

The `root` in your project is an `async def` function. When writing an async decorator to wrap it, you need to use `async def wrapper(...)` and wait for the original function's result via `await`.

The following is a complete example that can be run on its own:

```python
import asyncio
from functools import wraps


def async_log_call(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        print("开始异步调用")
        result = await func(*args, **kwargs)
        print("异步调用结束")
        return result

    return wrapper


@async_log_call
async def load_message():
    return {"message": "Hello World"}


print(asyncio.run(load_message()))
```

Output:

```text
开始异步调用
异步调用结束
{'message': 'Hello World'}
```

The decorator in this example is only for async functions. When the earlier synchronous logging decorator calls an async function, it only gets a coroutine object and cannot wrap the async function's actual execution process.

The `asyncio.run(...)` in the example is used to run this practice script independently. FastAPI path operation functions are scheduled by the framework; there is no need to add `asyncio.run(...)` in `root`.

## 7. The Order of Multiple Decorators

If there are two decorators:

```python
@outer
@inner
def hello():
    pass
```

It can be understood as:

```python
hello = outer(inner(hello))
```

That is, first hand the function to the `inner` closest to it, then hand the processed result to `outer`. The two decorator expressions themselves are evaluated from top to bottom, then applied in bottom-to-top order.

If both decorators return ordinary wrapper functions and each executes the wrapped function once when called, then a call first enters the outer wrapper, then the inner one, and finally executes the original function.

When stacking a custom decorator on a FastAPI route, you also need to consider which function the framework actually registers. At the beginner stage, first understand the route registration behavior of `@app.get` and avoid directly stacking practice decorators onto existing endpoints.

## 8. How This Differs from entrypoint

| Form | Problem it solves |
| ------------------------- | ---------------------- |
| `entrypoint = "main:app"` | Where the startup tool finds the FastAPI application object |
| `@app.get("/")` | Which function in the application handles `GET /` requests |
| `@log_call` | Wrapping this example's logging logic around a function call |

The entrypoint configuration lets the tool find `app`; the path operation decorator lets `app` register the correspondence between routes and handler functions.

## 9. References and Related Notes

- [Python 3.13 official: Function definitions and decorator syntax](https://docs.python.org/zh-cn/3.13/reference/compound_stmts.html#function-definitions)
- [Python 3.13 official: functools.wraps](https://docs.python.org/zh-cn/3.13/library/functools.html#functools.wraps)
- [FastAPI official: Path operation decorator](https://fastapi.tiangolo.com/zh/tutorial/first-steps/#define-a-path-operation-decorator)
- [Local: FastAPI First Steps and ai-lab Local Hands-On](10-FastAPI官方教程练习截图.en.md)
- [Local: 04-FastAPI Application Entrypoint Configuration in Detail](04-FastAPI应用入口配置-entrypoint详解.en.md)
- [Local: 07-Python Async Programming in Detail](07-Python异步编程详解.en.md)
