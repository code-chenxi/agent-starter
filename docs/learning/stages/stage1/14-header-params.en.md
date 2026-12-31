# Header Parameters

Learning index: [Tutorial - User Guide 14-header-params](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/header-params/ (MIT license)

## Goals for this section

- Be able to read a header with Header() and explain the name conversion
- Know how to receive duplicate headers as a list
- Know the use cases and boundaries for headers

You can define `Header` parameters the same way you define `Query`, `Path` and `Cookie` parameters.

## Import `Header` { #import-header }

First import `Header`:

```python
from typing import Annotated

from fastapi import FastAPI, Header

app = FastAPI()

@app.get("/items/")
async def read_items(user_agent: Annotated[str | None, Header()] = None):
    return {"User-Agent": user_agent}
```

## Declare `Header` parameters { #declare-header-parameters }

Then declare the header parameters using the same structure as with `Path`, `Query` and `Cookie`.

The first value is the default value, you can pass all the extra validation or annotation parameters:

```python
from typing import Annotated

from fastapi import FastAPI, Header

app = FastAPI()

@app.get("/items/")
async def read_items(user_agent: Annotated[str | None, Header()] = None):
    return {"User-Agent": user_agent}
```

> **Note: Technical details**
>
>
> `Header` is a **sister class** of `Path`, `Query` and `Cookie`. It also inherits from the same common `Param` class.
>
> But remember that when you import `Query`, `Path`, `Header` and others from `fastapi`, those are actually functions that return special classes.
>

> **Note**
>
>
> To declare headers, you need to use `Header`, otherwise the parameters will be interpreted as query parameters.
>

## Automatic conversion { #automatic-conversion }

`Header` has a bit of extra functionality on top of what `Path`, `Query` and `Cookie` provide.

Most of the standard headers are separated by a **"hyphen"** character, also known as the **"minus symbol"** (`-`).

But a variable like `user-agent` is invalid in Python.

So, by default, `Header` will convert the parameter names characters from underscore (`_`) to hyphen (`-`) to extract and document the headers.

Also, HTTP headers are case-insensitive, so, you can declare them with standard Python style (also known as **"snake_case"**).

So, you can use `user_agent` as you would normally do in Python code, instead of needing to capitalize the first letters as `User_Agent` or something similar.

If for some reason you need to disable automatic conversion of underscores to hyphens, set the parameter `convert_underscores` of `Header` to `False`:

```python
from typing import Annotated

from fastapi import FastAPI, Header

app = FastAPI()

@app.get("/items/")
async def read_items(
    strange_header: Annotated[str | None, Header(convert_underscores=False)] = None,
):
    return {"strange_header": strange_header}
```

> **Warning**
>
>
> Before setting `convert_underscores` to `False`, bear in mind that some HTTP proxies and servers disallow the usage of headers with underscores.
>

## Duplicate headers { #duplicate-headers }

It is possible to receive duplicate headers. That means, the same header with multiple values.

You can define those duplicate headers using a `list` in the type declaration.

You will receive all the values from the duplicate header as a Python `list`.

For example, to declare a header `X-Token` that can appear multiple times, you could write:

```python
from typing import Annotated

from fastapi import FastAPI, Header

app = FastAPI()

@app.get("/items/")
async def read_items(x_token: Annotated[list[str] | None, Header()] = None):
    return {"X-Token values": x_token}
```

Communicating with the *path operation*, sending two HTTP headers like:

```
X-Token: foo
X-Token: bar
```

would produce a response like:

```JSON
{
    "X-Token values": [
        "bar",
        "foo"
    ]
}
```

## Recap { #recap }

You declare headers the same way as `Query`, `Path` and `Cookie`, using `Header`.

And don't worry about the underscores in the variable, **FastAPI** will convert them automatically.

## Summary

In one sentence: **declare headers with Header(), and underscores are automatically converted to hyphens for matching**. Receive duplicate headers with list[str], and put tracing-type information in headers, not parameters.
