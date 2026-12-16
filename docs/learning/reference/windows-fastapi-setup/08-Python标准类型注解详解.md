# Python 标准类型注解详解

- 整理日期：2026-12-07
- 适用环境：ai-lab / Python 3.13 / FastAPI
- 学习起点：路径参数教程中的 `async def read_item(item_id: int):`。

## 一、从 item_id: int 开始

```python
async def read_item(item_id: int) -> dict[str, int]:
    return {"item_id": item_id}
```

这段函数定义可以分开读：

| 写法 | 含义 |
| --- | --- |
| `async def` | 定义协程函数 |
| `item_id` | 参数名 |
| `: int` | 参数的类型注解，表示期望收到整数 |
| `-> dict[str, int]` | 返回值类型注解，表示结果是键为字符串、值为整数的字典 |
| 最后的 `:` | 开始函数体，与参数后面的类型注解冒号用途不同 |

“标准”表示这些是 Python 自身支持的语法和类型表达方式，普通 Python 函数也能使用。写内置类型 `int`、`str`、`list` 等时不需要从 FastAPI 或 `typing` 导入。

在 `async def` 函数上，返回类型注解描述的是等待协程之后得到的结果。因此，上例的 `await read_item(3)` 得到字典，而直接调用 `read_item(3)` 得到协程对象。

## 二、变量、参数、返回值怎么写

下面是可以单独运行的完整示例：

```python
user_name: str = "小明"
user_age: int = 18


def describe_user(name: str, age: int) -> str:
    return f"{name}，{age} 岁"


print(describe_user(user_name, user_age))
```

输出：

```text
小明，18 岁
```

- `user_age: int = 18`：类型提示是 `int`，实际赋的值是 `18`。
- `age: int`：说明参数类型，没有提供默认值，调用时仍要传入。
- `age: int = 18`：说明参数类型，同时提供默认值 `18`。
- `-> str`：说明函数预期返回字符串。
- `-> None`：说明函数不返回有意义的结果；例如只打印消息的函数。

单写 `user_age: int` 不会给变量赋值。在模块或函数中，仍需要赋值后才能读取它。

类型注解有助于编辑器提供补全和静态类型检查，检查效果取决于工具及其配置。注解本身不安装或启动检查工具。

## 三、注解不是强制转换，也不是 Python 自动校验

普通 Python 函数不会仅仅因为写了 `: int` 就拒绝字符串，也不会仅仅因为写了 `-> int` 就检查返回值。

下面故意传入与注解不符的值，用来观察运行时行为；静态类型检查工具可以对此报告问题：

```python
def echo_id(item_id: int) -> int:
    return item_id


result = echo_id("3")
print(repr(result))
print(type(result).__name__)
```

输出：

```text
'3'
str
```

这里函数直接返回传入的字符串，注解没有自动执行 `int("3")`。如果后续代码做了字符串不支持的运算，仍可能发生运行时错误。

区分以下三个操作：

| 操作 | 例子 | 作用 |
| --- | --- | --- |
| 类型注解 | `item_id: int` | 声明期望的类型，供工具或框架读取 |
| 显式转换 | `int("3")` | 尝试创建整数，转换失败会抛异常 |
| 类型判断 | `isinstance(3, int)` | 判断对象是否属于给定类型，返回布尔值 |

`typing.cast()` 主要用于告诉静态类型检查器如何看待一个值，也不会执行实际的数据转换或校验。初学时不要用它替代 `int()` 等转换函数。

## 四、常见类型写法速查

本项目使用 Python 3.13，可以直接使用下表中的现代语法：

| 写法 | 表示什么 |
| --- | --- |
| `int` | 整数，例如 `3` |
| `float` | 浮点数，例如 `3.14` |
| `str` | 字符串，例如 `"3"` |
| `bool` | 布尔值，例如 `True` |
| `list[str]` | 元素预期都是字符串的列表 |
| `dict[str, int]` | 键预期是字符串、值预期是整数的字典 |
| `tuple[str, int]` | 两个位置分别为字符串和整数的元组 |
| `tuple[int, ...]` | 长度不固定、元素预期都是整数的元组 |
| `set[int]` | 元素预期都是整数的集合 |
| `int \| str` | 接受整数或字符串，属于联合类型 |
| `str \| None` | 接受字符串或空值 `None` |

`list[str]` 等容器注解描述容器和元素类型，普通 Python 赋值不会据此逐个检查元素。

阅读旧代码时可能看到 `typing.List[str]`、`typing.Dict[str, int]` 和 `typing.Union[int, str]`。在本项目中可优先写成 `list[str]`、`dict[str, int]` 和 `int | str`，但兼容旧版 Python 时要另行确认版本支持。

## 五、允许 None 与默认可以不传是两件事

```python
def required_name(name: str | None) -> str:
    return name if name is not None else "匿名"


def optional_name(name: str | None = None) -> str:
    return name if name is not None else "匿名"


print(required_name(None))
print(optional_name())
print(optional_name("小明"))
```

输出：

```text
匿名
匿名
小明
```

`required_name` 接受 `None`，但调用时必须提供参数；直接调用 `required_name()` 会因缺少参数报错。

`optional_name` 还提供了 `= None` 默认值，调用时才可以省略参数。`typing.Optional[str]` 与 `str | None` 表达同一类型含义，`Optional` 这个名字本身并不提供默认值。

在 FastAPI 中，路径参数用于匹配 URL 中实际存在的路径段，不能靠 `int | None` 把必填路径段变成可省略的部分。要设计可选查询条件，应使用查询参数等合适的接口设计。

## 六、为什么 FastAPI 写了 : int 后就能转换和校验

FastAPI 会读取路径操作函数的类型注解，结合路径声明，通过数据校验机制解析请求参数、检查输入，并生成接口文档。这是框架对标准注解的使用。

下面是可单独启动的完整示例，展示下一步将 `item_id` 声明为整数后的写法：

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/items/{item_id}")
async def read_item(item_id: int) -> dict[str, int]:
    return {"item_id": item_id}
```

| 请求 | 此示例的响应 |
| --- | --- |
| `GET /items/3` | HTTP 200，`{"item_id": 3}`，数值不带双引号 |
| `GET /items/foo` | HTTP 422，返回路径参数无法解析为整数的校验错误 |
| `GET /items/4.2` | HTTP 422，路径字符串 `4.2` 不能按此规则解析为整数 |

上一阶段的 `async def read_item(item_id):` 没有类型注解，访问 `/items/3` 返回字符串 `"3"`。两种写法处理同一个地址，结果类型不同。

如果绕过 HTTP 请求，直接在 Python 异步代码里调用 `await read_item("3")`，不会经过 FastAPI 的请求参数解析流程；标准注解本身也不会将它转换为整数。实际 HTTP 请求则由框架处理。

本例的返回类型注解还会被 FastAPI 用于响应模型处理与文档生成；输入参数注解和返回值注解描述的是两个不同方向的数据。

本笔记中的代码用于练习对比，项目 `main.py` 仍保留你当前的练习阶段。

## 七、Annotated：为类型附加规则

`Annotated` 来自 Python 标准库 `typing`，它的第一个参数是实际类型，后面的参数是给工具或框架读取的元数据。

例如，在普通 `int` 之外，要求 FastAPI 路径参数至少为 `1`：

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()


@app.get("/items/{item_id}")
async def read_item(
    item_id: Annotated[int, Path(ge=1)],
) -> dict[str, int]:
    return {"item_id": item_id}
```

- `int`：参数的实际类型。
- `Path(...)`：FastAPI 的路径参数元数据。
- `ge=1`：大于或等于 `1`。

此示例访问 `/items/3` 成功；访问 `/items/0` 或 `/items/foo` 会得到 HTTP 422。规则由 FastAPI 使用这些元数据来执行，Python 不会自行执行 `Annotated` 中的业务校验。

## 八、当前阶段建议掌握什么

先能读懂 `name: str`、`item_id: int`、`-> str`、`list[str]`、`dict[str, int]` 和 `str | None = None`。写函数时说明期望输入与输出；阅读接口时再看框架如何利用这些信息进行解析和校验。

之后看到 `Annotated`、`Literal`、`TypedDict` 或自定义类类型时，再结合具体场景逐步学习。其中 `Any` 表达的是不受静态类型限制的值，初学时也不必为了消除提示而把所有类型改成 `Any`。

## 九、官方资料与关联笔记

本文为结合 ai-lab 示例整理的学习说明，查阅日期为 2026-12-07。

- [Python 3.13 官方：typing](https://docs.python.org/3.13/library/typing.html)
- [Python 3.13 官方：函数定义](https://docs.python.org/3.13/reference/compound_stmts.html#function-definitions)
- [FastAPI 官方：Python 类型提示简介](https://fastapi.tiangolo.com/zh/python-types/)
- [FastAPI 官方：路径参数](https://fastapi.tiangolo.com/zh/tutorial/path-params/)
- [FastAPI 官方：路径参数和数值校验](https://fastapi.tiangolo.com/zh/tutorial/path-params-numeric-validations/)
- [FastAPI 官方：响应模型与返回类型](https://fastapi.tiangolo.com/zh/tutorial/response-model/)
- [本地：03-FastAPI 官方教程——路径参数](../01-guides/03-FastAPI官方教程-路径参数.md)
- [本地：07-Python 异步编程详解](07-Python异步编程详解-20261207.md)
