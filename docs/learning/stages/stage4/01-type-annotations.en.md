# 01 Type Annotations

Reference: this lesson has no corresponding chapter in *Python Crash Course*; it is supplementary material needed for the project (FastAPI / Pydantic), following the public outline of Python's official typing documentation. Companion code: `companion-lab/01-type-annotations/main.py`. This text is originally worded, with self-written examples.

## Lesson goals

- Annotate variables, parameters, and return values, and read annotated function signatures;
- Write container generics: `list[str]`, `dict[str, int]`, `tuple[...]`, `set[str]`;
- Express nullability with `X | None` (Optional) and check for None correctly;
- Annotate "a function passed in" parameters with Callable;
- Explain what it means that annotations are not enforced, and why frameworks can validate from annotations.

## What annotations look like

```python
def calculator(expr: str) -> float:
    ...

name: str = "ada"
count: int = 0
tools: list[str] = ["calc", "search"]
args: dict[str, object] = {}
maybe: str | None = None
```

A colon plus type after a parameter, the return type after `->`, and variables can be annotated before assignment too. `list[str]` is the generic form: a list holding strings. `str | None` means a string or None (Python 3.10+ syntax).

## Who reads annotations

**The Python runtime does not enforce annotations by default**: `calculator(123)` passing an integer runs as usual, with no error. Annotations have three readers:

1. **Humans**: see from the signature what to pass and what comes back, without reading the implementation;
2. **Editors / type checkers**: flag wrong types, and make autocompletion more accurate;
3. **Frameworks**: FastAPI/Pydantic read annotations to validate, returning 422 for wrong types or missing fields.

The third point is the key one: in a plain Python function an annotation is just a comment, but in FastAPI an annotation is an **executable specification**. Write `text: str` and the framework blocks requests accordingly.

### Annotations are not enforced: what actually happens at runtime

```python
def add(a: int, b: int) -> int:
    return a + b

add(2, 3)        # 5
add("a", "b")    # 'ab' — annotated int, passing str still runs, no error
add(2, "b")      # TypeError, but that is int+str itself being invalid, unrelated to annotations
```

At runtime, annotations are merely stored in the function's `__annotations__` dict for reference; the interpreter does not use them to block arguments. So "the program still runs with wrong annotations" is normal — the value of annotations lies in editor highlighting, checker warnings, and frameworks reading them, not in runtime interception. For real runtime validation, write isinstance checks yourself, or hand it to a framework that reads annotations, like Pydantic.

## Common types at a glance

| Annotation | Meaning |
|---|---|
| `str` / `int` / `float` / `bool` | Basic types |
| `list[str]` | List of strings |
| `dict[str, int]` | Dict with string keys and integer values |
| `tuple[int, str]` | Tuple with fixed positions |
| `set[str]` | Set of strings |
| `str \| None` | String or None |
| `object` | Any type (stricter than Any) |
| `Any` | Any type, unchecked (use sparingly) |

## Container generics: spell out the element type too

```python
names: list[str] = ["ada", "bob"]              # list of strings
scores: dict[str, int] = {"ada": 90}           # string keys, integer values
point: tuple[int, int] = (200, 50)             # two fixed positions, each an int
tags: set[str] = {"python", "agent"}           # set of strings
history: list[dict[str, str]] = [              # nested: list of dicts
    {"role": "user", "content": "你好"},
]
pair: tuple[str, ...] = ("a", "b", "c")        # tuple of any number of strings
```

Writing just `list` without the element type leaves the checker not knowing what is inside, so completion and checking for things like `names[0].upper()` cannot help. Read nested generics outside-in: `list[dict[str, str]]` is "a list whose elements are dicts with string keys and string values" — exactly the shape of conversation history data. `tuple[int, str]` is fixed-length, fixed-type; `tuple[str, ...]` is variable-length, same-type. Do not mix them up.

## Callable and Optional: function parameters and nullability

```python
from collections.abc import Callable

def apply_twice(fn: Callable[[int], int], value: int) -> int:
    return fn(fn(value))          # fn is a function passed in; the annotation spells out its signature

apply_twice(lambda x: x + 1, 10)  # 12

def find_tool(name: str) -> str | None:   # Optional: the name if found, None if not
    ...

from typing import Optional
def find_tool2(name: str) -> Optional[str]:  # old spelling, equivalent to str | None
    ...
```

`Callable[[parameter types...], return type]` annotates function parameters — tool registries, callbacks, and sort keys all take this shape; when the signature does not matter, write `Callable[..., int]`. `Optional[X]` is the old spelling of `X | None` (from the typing module); use the `|` form in new code and just recognize the old one when reading older code. Callers of a function returning Optional must check for None before using the value, or the checker flags it and runtime may raise AttributeError.

## Optional parameters and defaults

```python
def greet(name: str, title: str | None = None) -> str:
    if title is None:
        return f"你好，{name}"
    return f"你好，{title} {name}"
```

The annotation of a parameter with a default must include the None possibility, or the checker complains. Test for None with `is None`, not `== None`.

## Hands-on exercises

Companion code: `companion-lab/01-type-annotations/main.py`. Run it as-is first, then modify it as below. Answers are folded after the questions.

1. **Prediction**: what do the examples `calculator(123)` and `add("a", "b")` output respectively? Why no error?
2. **Modification**: switch the example's `list_tools` and `tool_args` to nested generics: write a `history()` returning `list[dict[str, str]]` whose elements are role/content dicts, and print it.
3. **Modification**: write `def apply(fn: Callable[[str], str], text: str) -> str` and call it with `str.upper` and with a lambda, observing the relationship between the annotation and the actual arguments.
4. **Prediction**: what does `find_tool("unknown")` return? What happens if you call `.upper()` directly on the return value? How do you make it safe?

<details><summary>Reference answers (try first, then look)</summary>

1. `计算: 123` and `ab`. Annotations are not enforced; runtime does not block types.
2. Returns a structure like `[{"role": "user", "content": "你好"}]`; read the annotation outside-in.
3. `str.upper` passes the function itself (no parentheses); same for the lambda. The annotation only declares the signature; runtime does not verify it.
4. Returns None, and `.upper()` raises AttributeError. Check `if result is not None:` before using it.

</details>

## Common pitfalls

- Thinking annotations block runtime errors: plain functions do not; frameworks do;
- Returning `X | None` but using it without a None check, causing a runtime AttributeError;
- Mixing up `tuple[int, str]` (fixed length) and `tuple[str, ...]` (variable length);
- Writing `list` without the element type: it runs, but the checker cannot help — write `list[str]`;
- Annotating a return type but forgetting `return` on some path: it actually returns None, contradicting the annotation;
- Using `Any` to escape everything: equivalent to no annotation; use it only when genuinely unsure.

## Project cross-reference

`AgentRequest.text: str`, `ToolCall.tool: str | None`, `args: dict` — validation of requests and model output is entirely annotation-driven. The unknown-tool and missing-field 422s fixed in week 1 were annotation validation at work. When reading project code, read the signature first; the annotation is the interface contract.

## Summary

Annotations go on parameters, variables, and return values; at runtime they are not enforced, only archived for reference. Their readers are humans, editors/checkers, and frameworks, with FastAPI/Pydantic reading annotations for validation being the key point. Container generics spell out element types and nested ones read outside-in; `X | None` (Optional) expresses nullability and callers check for None first; Callable annotates function parameters. When reading project code, read the signature first; the annotation is the interface contract.

## Chapter self-check

1. Does passing the wrong type to a plain function error? What about in FastAPI?
2. What do `list[str]`, `dict[str, int]`, and `str | None` each mean?
3. Who are the three readers of annotations?
4. Why test None with `is` rather than `==`?
5. How do you read `list[dict[str, str]]`? What is the difference between `tuple[int, str]` and `tuple[str, ...]`?
6. What does `Callable[[int], int]` mean? How do Optional and `X | None` relate?
7. Where do annotations live at runtime? Why does a wrong type not error, yet a framework can block it?

<details><summary>Answers</summary>

1. Plain functions do not error — annotations are not enforced; FastAPI/Pydantic validate from annotations and return 422 on mismatch.
2. A list of strings; a dict with string keys and integer values; a string or None.
3. Humans, editors/checkers, and frameworks.
4. `is` compares identity and there is only one None globally; `==` can be misled by object overloading.
5. A list whose elements are dicts with string keys and values. The former is fixed-length, fixed-type with two positions; the latter is variable-length, same-type.
6. A function taking one int and returning an int. `Optional[X]` is the old spelling of `X | None`; they are equivalent.
7. Stored in `__annotations__` for reference; the interpreter does not intercept. Frameworks actively read annotations and validate against them.

</details>
