# Python Standard Type Annotations in Detail

- Date compiled: 2026-12-07
- Applicable environment: ai-lab / Python 3.13 / FastAPI
- Learning starting point: `async def read_item(item_id: int):` in the path parameters tutorial.

## 1. Starting from item_id: int

```python
async def read_item(item_id: int) -> dict[str, int]:
    return {"item_id": item_id}
```

This function definition can be read in parts:

| Form | Meaning |
| --- | --- |
| `async def` | Defines a coroutine function |
| `item_id` | The parameter name |
| `: int` | The parameter's type annotation, indicating an integer is expected |
| `-> dict[str, int]` | The return value type annotation, indicating the result is a dictionary with string keys and integer values |
| The final `:` | Starts the function body; its purpose differs from the type annotation colon after the parameter |

"Standard" means these are syntax and type expressions supported by Python itself, usable in ordinary Python functions too. When writing built-in types such as `int`, `str`, and `list`, there is no need to import from FastAPI or `typing`.

On an `async def` function, the return type annotation describes the result obtained after awaiting the coroutine. Therefore, `await read_item(3)` in the example above yields a dictionary, while calling `read_item(3)` directly yields a coroutine object.

## 2. How to Write Variables, Parameters, and Return Values

The following is a complete example that can be run on its own:

```python
user_name: str = "小明"
user_age: int = 18


def describe_user(name: str, age: int) -> str:
    return f"{name}，{age} 岁"


print(describe_user(user_name, user_age))
```

Output:

```text
小明，18 岁
```

- `user_age: int = 18`: The type hint is `int`, and the value actually assigned is `18`.
- `age: int`: States the parameter type without providing a default value; it still must be passed when calling.
- `age: int = 18`: States the parameter type and also provides the default value `18`.
- `-> str`: States that the function is expected to return a string.
- `-> None`: States that the function returns no meaningful result; for example, a function that only prints a message.

Writing `user_age: int` alone does not assign a value to the variable. In a module or function, it still needs to be assigned before it can be read.

Type annotations help editors provide completion and static type checking; the checking effect depends on the tool and its configuration. Annotations themselves do not install or start checking tools.

## 3. Annotations Are Not Forced Conversion, Nor Python's Automatic Validation

An ordinary Python function will not reject a string merely because `: int` is written, nor check the return value merely because `-> int` is written.

The following deliberately passes a value that does not match the annotation, to observe runtime behavior; static type checking tools can report a problem with this:

```python
def echo_id(item_id: int) -> int:
    return item_id


result = echo_id("3")
print(repr(result))
print(type(result).__name__)
```

Output:

```text
'3'
str
```

Here the function directly returns the passed-in string; the annotation does not automatically execute `int("3")`. If subsequent code performs an operation strings do not support, a runtime error may still occur.

Distinguish the following three operations:

| Operation | Example | Role |
| --- | --- | --- |
| Type annotation | `item_id: int` | Declares the expected type, for tools or frameworks to read |
| Explicit conversion | `int("3")` | Attempts to create an integer; conversion failure raises an exception |
| Type check | `isinstance(3, int)` | Determines whether an object belongs to the given type, returning a boolean |

`typing.cast()` is mainly used to tell the static type checker how to view a value; it also does not perform actual data conversion or validation. At the beginner stage, do not use it in place of conversion functions such as `int()`.

## 4. Quick Reference for Common Type Forms

This project uses Python 3.13, so the modern syntax in the table below can be used directly:

| Form | What it means |
| --- | --- |
| `int` | An integer, e.g. `3` |
| `float` | A floating-point number, e.g. `3.14` |
| `str` | A string, e.g. `"3"` |
| `bool` | A boolean value, e.g. `True` |
| `list[str]` | A list whose elements are all expected to be strings |
| `dict[str, int]` | A dictionary whose keys are expected to be strings and values integers |
| `tuple[str, int]` | A tuple whose two positions are a string and an integer respectively |
| `tuple[int, ...]` | A tuple of unfixed length whose elements are all expected to be integers |
| `set[int]` | A set whose elements are all expected to be integers |
| `int \| str` | Accepts an integer or a string; a union type |
| `str \| None` | Accepts a string or the empty value `None` |

Container annotations such as `list[str]` describe the container and element types; ordinary Python assignment does not check elements one by one based on them.

When reading old code you may see `typing.List[str]`, `typing.Dict[str, int]`, and `typing.Union[int, str]`. In this project, prefer writing `list[str]`, `dict[str, int]`, and `int | str`, but when compatibility with older Python versions is needed, version support must be confirmed separately.

## 5. Allowing None and Being Omittable by Default Are Two Different Things

```python
def required_name(name: str | None) -> str:
    return name if name is not None else "匿名"


def optional_name(name: str | None = None) -> str:
    return name if name is not None else "匿名"


print(required_name(None))
print(optional_name())
print(optional_name("小明"))
```

Output:

```text
匿名
匿名
小明
```

`required_name` accepts `None`, but the parameter must be provided when calling; calling `required_name()` directly errors due to the missing parameter.

`optional_name` additionally provides the `= None` default value, so the parameter can be omitted when calling. `typing.Optional[str]` and `str | None` express the same type meaning; the name `Optional` itself does not provide a default value.

In FastAPI, path parameters are used to match path segments that actually exist in the URL; you cannot use `int | None` to turn a required path segment into an omittable part. To design optional query conditions, use an appropriate API design such as query parameters.

## 6. Why FastAPI Can Convert and Validate After Writing : int

FastAPI reads the type annotations of path operation functions, combines them with the path declaration, and through its data validation mechanism parses request parameters, checks input, and generates API documentation. This is the framework's use of standard annotations.

The following is a complete example that can be started on its own, showing the form after declaring `item_id` as an integer in the next step:

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/items/{item_id}")
async def read_item(item_id: int) -> dict[str, int]:
    return {"item_id": item_id}
```

| Request | Response in this example |
| --- | --- |
| `GET /items/3` | HTTP 200, `{"item_id": 3}`, the number without double quotes |
| `GET /items/foo` | HTTP 422, returning a validation error that the path parameter cannot be parsed as an integer |
| `GET /items/4.2` | HTTP 422, the path string `4.2` cannot be parsed as an integer under this rule |

The previous stage's `async def read_item(item_id):` had no type annotation, and visiting `/items/3` returned the string `"3"`. The two forms handle the same address with different result types.

If you bypass the HTTP request and directly call `await read_item("3")` in Python async code, it does not go through FastAPI's request parameter parsing flow; the standard annotation itself also will not convert it to an integer. Actual HTTP requests, however, are handled by the framework.

The return type annotation in this example is also used by FastAPI for response model processing and documentation generation; input parameter annotations and return value annotations describe data in two different directions.

The code in these notes is for practice comparison; the project's `main.py` still retains your current practice stage.

## 7. Annotated: Attaching Rules to a Type

`Annotated` comes from the Python standard library `typing`; its first argument is the actual type, and the following arguments are metadata for tools or frameworks to read.

For example, beyond an ordinary `int`, requiring a FastAPI path parameter to be at least `1`:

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

- `int`: The parameter's actual type.
- `Path(...)`: FastAPI's path parameter metadata.
- `ge=1`: Greater than or equal to `1`.

In this example, visiting `/items/3` succeeds; visiting `/items/0` or `/items/foo` yields HTTP 422. The rules are executed by FastAPI using this metadata; Python does not execute the business validation in `Annotated` on its own.

## 8. What to Master at the Current Stage

First be able to read `name: str`, `item_id: int`, `-> str`, `list[str]`, `dict[str, int]`, and `str | None = None`. When writing functions, state the expected input and output; when reading endpoints, then look at how the framework uses this information for parsing and validation.

Later, when you see `Annotated`, `Literal`, `TypedDict`, or custom class types, learn them gradually in combination with specific scenarios. Among them, `Any` expresses a value unrestricted by static types; at the beginner stage there is also no need to change all types to `Any` just to eliminate hints.

## 9. Official Materials and Related Notes

This document is a study explanation compiled in combination with ai-lab examples, consulted on 2026-12-07.

- [Python 3.13 official: typing](https://docs.python.org/3.13/library/typing.html)
- [Python 3.13 official: Function definitions](https://docs.python.org/3.13/reference/compound_stmts.html#function-definitions)
- [FastAPI official: Python Types Intro](https://fastapi.tiangolo.com/zh/python-types/)
- [FastAPI official: Path Parameters](https://fastapi.tiangolo.com/zh/tutorial/path-params/)
- [FastAPI official: Path Parameters and Numeric Validations](https://fastapi.tiangolo.com/zh/tutorial/path-params-numeric-validations/)
- [FastAPI official: Response Model - Return Type](https://fastapi.tiangolo.com/zh/tutorial/response-model/)
- [Local: 03-FastAPI Official Tutorial — Path Parameters](10-FastAPI官方教程练习截图.en.md)
- [Local: 07-Python Async Programming in Detail](07-Python异步编程详解.en.md)
