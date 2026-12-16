# Python 装饰器详解：从 @app.get("/") 开始

- 整理日期：2026-12-07。
- 适用环境：Python 3.13、uv、FastAPI。
- 学习背景：已经在 `ai-lab/main.py` 中使用 `@app.get("/")`，进一步理解 `@` 语法。
- 本文示例：标明“完整示例”的代码可以单独运行；其余片段用于解释语法。示例不需要覆盖当前 FastAPI 应用。

## 一、装饰器是什么

函数装饰器会接收一个函数，并将处理后的结果绑定回原来的函数名。常见用途包括包装函数以增加日志、计时等行为，也可以把函数注册到框架中。

最常见的写法是：

```python
@decorator
def hello():
    pass
```

在这个例子中，可以理解为：

```python
def hello():
    pass

hello = decorator(hello)
```

其中，`hello` 是函数对象，`hello()` 才是调用函数。

| 写法                 | 含义                 |
| ------------------ | ------------------ |
| `hello`            | 取到函数对象，可以赋值或传给其他函数 |
| `hello()`          | 调用函数，得到本次调用的返回值    |
| `decorator(hello)` | 把函数交给装饰器处理         |
| `@decorator`       | 在函数定义上方使用装饰器语法     |

这里先讨论函数装饰器。Python 还支持类装饰器，原理可以以后再学。

依据：[Python 3.13 官方文档：函数定义](https://docs.python.org/zh-cn/3.13/reference/compound_stmts.html#function-definitions)。

## 二、你现在写的 @app.get("/") 在做什么

你的 FastAPI 应用中有：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

`@app.get("/")` 将下方的 `root` 函数注册为根路径的 GET 请求处理函数。

| 部分     | 含义                        |
| ------ | ------------------------- |
| `app`  | `app = FastAPI()` 创建的应用对象 |
| `.get` | 用于声明 HTTP GET 路径操作的方法     |
| `"/"`  | 当前接口的路径，即根路径              |
| `root` | 收到对应请求时负责处理请求的函数          |

从装饰器语法的角度，下面是另一种等价写法；用于理解即可，不需要再向当前 `main.py` 重复添加：

```python
from fastapi import FastAPI

app = FastAPI()

async def root():
    return {"message": "Hello World"}

root = app.get("/")(root)
```

把最后一行拆开理解：

```python
register_get = app.get("/")
root = register_get(root)
```

1. `app.get("/")` 根据路径创建一个装饰器。
2. 得到的装饰器接收 `root` 函数，登记路由。
3. FastAPI 的这个路由装饰器返回原函数，因此这里的 `root` 仍然指向该函数。
4. 后续收到 `GET /` 请求时，FastAPI 再根据路由调用它。

装饰器的具体作用由实现决定。FastAPI 的这个装饰器主要负责路由注册；下面的自定义示例则通过返回包装函数增加日志。

依据：[FastAPI 官方文档：路径操作装饰器](https://fastapi.tiangolo.com/zh/tutorial/first-steps/#define-a-path-operation-decorator)。

## 三、自己写一个记录日志的装饰器

下面是可单独运行的完整示例：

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

输出：

```text
开始调用
调用结束
你好，小林
```

执行过程是：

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

### 为什么要写 return wrapper

`return wrapper` 把包装函数交回给调用方，之后调用 `greet(...)` 时才执行包装函数。

`return wrapper()` 则会立刻调用包装函数，并返回本次调用的结果，两者含义不同。本例应写 `return wrapper`。

### 为什么需要 return result

装饰器包装后仍要把原函数的结果交回去。如果只调用 `func(...)` 而没有返回结果，本例的包装函数就会返回 `None`。

### \*args 和 \*\*kwargs 是什么

| 形式         | 本例中的用途                           |
| ---------- | -------------------------------- |
| `*args`    | 接收并转发位置参数，例如 `greet("小林")`       |
| `**kwargs` | 接收并转发关键字参数，例如 `greet(name="小林")` |

这里接到的参数最终都传给原始函数 `func`。

### @wraps(func) 是什么

`wraps` 本身也是装饰器辅助工具。它把原函数的名称、文档等信息保留到包装函数上，并设置 `__wrapped__`，便于工具找到被包装的原函数。

因此，本例的 `greet.__name__` 仍是 `greet`。`wraps` 不会自动替你转发参数或返回值，这些仍由 `wrapper` 的代码完成。

依据：[Python 3.13 官方文档：functools.wraps](https://docs.python.org/zh-cn/3.13/library/functools.html#functools.wraps)。

## 四、装饰发生在什么时候

需要区分“应用装饰器”和“调用被装饰的函数”两个阶段。

| 阶段      | 本文日志示例                        | FastAPI 路由示例                      |
| ------- | ----------------------------- | --------------------------------- |
| 执行函数定义时 | `log_call` 接到原函数并返回 `wrapper` | `app.get("/")` 产生的装饰器登记 `root` 路由 |
| 后续调用时   | `wrapper` 输出日志，再调用原函数         | 收到 `GET /` 请求后，框架执行对应路径操作函数       |

在当前项目中，`main.py` 通常由启动工具导入，因此路由注册发生在加载模块、执行这些函数定义时。使用开发模式的自动重载后，新进程加载代码也会重新注册。

编写装饰器并不一定会立刻执行被装饰函数的函数体；具体要看装饰器实现。本文的日志装饰器和 FastAPI 路由装饰器都不会在装饰阶段执行原函数的业务逻辑。

## 五、为什么有的装饰器后面还有括号

比较两种写法：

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

`@log_call` 直接把下方的函数传给 `log_call`。

`@app.get("/")` 会先执行 `app.get("/")`，取得装饰器，再把下方的函数传给取得的装饰器。括号里的 `"/"` 用来配置路径。

也可以自己写一个带配置的装饰器。以下是可单独运行的完整示例：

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

输出：

```text
[学习] 开始调用
Hello World
```

这个例子的装饰过程可以理解为 `hello = log_with_label("学习")(hello)`：先传配置，再传函数，后续才调用装饰后的函数。

## 六、async def 函数怎么包装

你项目里的 `root` 是 `async def` 函数。写包装它的异步装饰器时，需要使用 `async def wrapper(...)`，并通过 `await` 等待原函数的结果。

下面是可单独运行的完整示例：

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

输出：

```text
开始异步调用
异步调用结束
{'message': 'Hello World'}
```

本例的装饰器只用于异步函数。前面的同步日志装饰器调用异步函数时，只会拿到协程对象，无法包围异步函数的实际执行过程。

示例中的 `asyncio.run(...)` 用来独立运行这个练习脚本。FastAPI 路径操作函数由框架调度，无需在 `root` 中加 `asyncio.run(...)`。

## 七、多个装饰器的顺序

如果有两个装饰器：

```python
@outer
@inner
def hello():
    pass
```

可以理解为：

```python
hello = outer(inner(hello))
```

也就是先把函数交给最靠近它的 `inner`，再把处理结果交给 `outer`。两个装饰器表达式本身按从上到下求值，随后按从下到上的顺序应用。

如果这两个装饰器都返回普通包装函数，且调用时各执行一次被包装函数，那么调用时会先进入外层包装，再进入内层，最后执行原函数。

在 FastAPI 路由上叠加自定义装饰器时，还要考虑框架究竟登记了哪个函数。初学阶段先理解 `@app.get` 的路由注册行为，避免直接把练习装饰器叠到现有接口上。

## 八、与 entrypoint 有什么区别

| 写法                        | 解决的问题                  |
| ------------------------- | ---------------------- |
| `entrypoint = "main:app"` | 启动工具从哪里找到 FastAPI 应用对象 |
| `@app.get("/")`           | 应用中的哪个函数处理 `GET /` 请求  |
| `@log_call`               | 在函数调用外包一层本例的日志逻辑       |

入口配置让工具找到 `app`；路径操作装饰器让 `app` 登记路由与处理函数的对应关系。

## 九、参考资料与关联笔记

- [Python 3.13 官方：函数定义与装饰器语法](https://docs.python.org/zh-cn/3.13/reference/compound_stmts.html#function-definitions)
- [Python 3.13 官方：functools.wraps](https://docs.python.org/zh-cn/3.13/library/functools.html#functools.wraps)
- [FastAPI 官方：路径操作装饰器](https://fastapi.tiangolo.com/zh/tutorial/first-steps/#define-a-path-operation-decorator)
- [本地：FastAPI 第一步与 ai-lab 本机实操](../01-guides/02-FastAPI官方教程-第一步-ai-lab实操版.md)
- [本地：04-FastAPI 应用入口配置详解](04-FastAPI入口配置-entrypoint详解-20261207.md)
- [本地：07-Python 异步编程详解](07-Python异步编程详解-20261207.md)
