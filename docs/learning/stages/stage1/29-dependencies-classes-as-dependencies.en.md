# Classes as Dependencies

Learning index: [Tutorial - User Guide 29-dependencies-classes-as-dependencies](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/dependencies/classes-as-dependencies/ (MIT license)

## Goals for This Section

- Be able to explain that the key to a dependency is being a callable, and that both functions and classes can be dependencies.
- Be able to use a class itself as a dependency, declaring a group of parameters in `__init__`.
- Be able to package a group of parameters into an object with attributes and type hints injected into an endpoint, instead of a `dict`.
- Be able to use the `Annotated[Class, Depends()]` shorthand for class dependencies.

Before diving deep into the **Dependency Injection** system, let's upgrade the previous example.

## A `dict` from the Previous Example { #a-dict-from-the-previous-example }

In the previous example, we returned a `dict` from the dependency ("dependable"):

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return commons

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return commons
```
But then we receive a `dict` in the parameter `commons` of the *path operation function*.

And we know that editors can't provide a lot of support (like completion) for a `dict`, as they don't know what keys and types of values it contains.

We could do better...

## What Makes a Dependency { #what-makes-a-dependency }

So far, you have seen dependencies declared as functions.

But that is not the only way to declare a dependency (although it might be the more common one).

The key factor is that a dependency should be a "callable".

A "**callable**" in Python is anything that Python can "call" like a function.

So, if you have an object `something` (that might *not* be a function), and you can "call" it (execute it) like:

```Python
something()
```
or

```Python
something(some_argument, some_keyword_argument="foo")
```
that's a "callable".

## Classes as Dependencies { #classes-as-dependencies_1 }

You might have noticed that to create an instance of a Python class, you use the same syntax.

For example:

```Python
class Cat:
    def __init__(self, name: str):
        self.name = name

fluffy = Cat(name="Mr Fluffy")
```
In that example, `fluffy` is an instance of the class `Cat`.

And to create `fluffy`, you called `Cat`.

So, Python classes are also **callables**.

Therefore, in **FastAPI**, you could use a Python class as a dependency.

What FastAPI actually checks is that it's a "callable" (function, class or anything else) and the parameters defined.

If you pass a "callable" as a dependency to **FastAPI**, it will analyze the parameters of that "callable" and process them in the same way it processes the parameters of a *path operation function*. Including sub-dependencies.

This also applies to callables without any parameters at all. That works the same as a *path operation function* without parameters.

So, we can change the above dependency "dependable" `common_parameters` for a class `CommonQueryParams`:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]

class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items/")
async def read_items(commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
```
Note the `__init__` method used to create an instance of the class:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]

class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items/")
async def read_items(commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
```
...it has the same parameters as our previous `common_parameters`:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return commons

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return commons
```
Those are the parameters that **FastAPI** will use to "solve" the dependency.

In both cases, we have:

* An optional query parameter `q` that is a `str`.
* A query parameter `skip` that is an `int`, and by default is `0`.
* A query parameter `limit` that is an `int`, and by default is `100`.

And in both cases, the data will be converted, validated, documented in the OpenAPI schema, etc.

## Use It { #use-it }

Now you can use this class to declare your dependency.

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]

class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items/")
async def read_items(commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
```
**FastAPI** will call the `CommonQueryParams` class. This will create an "instance" of that class, and that instance will be passed as the parameter `commons` to your function.

## Type Annotation vs `Depends` { #type-annotation-vs-depends }

Notice that we wrote `CommonQueryParams` twice in the code above:

**Python**

```Python
commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]
```
**Python without Annotated**

/// tip | Tip

Use the `Annotated` version if possible.

///

```Python
commons: CommonQueryParams = Depends(CommonQueryParams)
```
The last `CommonQueryParams`:

```Python
... Depends(CommonQueryParams)
```
...is actually what **FastAPI** uses to know what the dependency is.

FastAPI will extract the declared parameters from the dependency, and that's what FastAPI actually calls.

---

In this case, the first `CommonQueryParams`:

**Python**

```Python
commons: Annotated[CommonQueryParams, ...
```
**Python without Annotated**

/// tip | Tip

Use the `Annotated` version if possible.

///

```Python
commons: CommonQueryParams ...
```
...doesn't have any special meaning for **FastAPI**. FastAPI won't use it for data conversion, validation, etc. (for that it uses `Depends(CommonQueryParams)`).

You could actually just write:

**Python**

```Python
commons: Annotated[Any, Depends(CommonQueryParams)]
```
**Python without Annotated**

/// tip | Tip

Use the `Annotated` version if possible.

///

```Python
commons = Depends(CommonQueryParams)
```
...like:

```python
from typing import Annotated, Any

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]

class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items/")
async def read_items(commons: Annotated[Any, Depends(CommonQueryParams)]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
```
But declaring the type is encouraged, as your editor will know what will be passed as the parameter `commons`, and then it can help you with completion, type checking, etc:

![Editor: type hints for commons.skip](assets/29-dependencies-classes-as-dependencies-official-image02.png)

## Shortcut { #shortcut }

But you can see that we have some code duplication here, writing `CommonQueryParams` twice:

**Python**

```Python
commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]
```
**Python without Annotated**

/// tip | Tip

Use the `Annotated` version if possible.

///

```Python
commons: CommonQueryParams = Depends(CommonQueryParams)
```
**FastAPI** provides a shortcut for these cases, where the dependency is *explicitly* a class that **FastAPI** will "call" to create an instance of the class itself.

For these specific cases, you can do this:

Instead of writing:

**Python**

```Python
commons: Annotated[CommonQueryParams, Depends(CommonQueryParams)]
```
**Python without Annotated**

/// tip | Tip

Use the `Annotated` version if possible.

///

```Python
commons: CommonQueryParams = Depends(CommonQueryParams)
```
...write it like this:

**Python**

```Python
commons: Annotated[CommonQueryParams, Depends()]
```
**Python without Annotated**

/// tip | Tip

Use the `Annotated` version if possible.

///

```Python
commons: CommonQueryParams = Depends()
```
You declare the dependency as the type of the parameter, and use `Depends()` without any parameters, instead of writing the full class *again* inside `Depends(CommonQueryParams)`.

The same example would look like this:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

fake_items_db = [{"item_name": "Foo"}, {"item_name": "Bar"}, {"item_name": "Baz"}]

class CommonQueryParams:
    def __init__(self, q: str | None = None, skip: int = 0, limit: int = 100):
        self.q = q
        self.skip = skip
        self.limit = limit

@app.get("/items/")
async def read_items(commons: Annotated[CommonQueryParams, Depends()]):
    response = {}
    if commons.q:
        response.update({"q": commons.q})
    items = fake_items_db[commons.skip : commons.skip + commons.limit]
    response.update({"items": items})
    return response
```
...and **FastAPI** will know what to do.

> **Tip: Tip**
>
>
> If this seems more confusing than helpful, ignore it, you don't *need* it.
>
> It's just a shortcut. Because **FastAPI** cares about helping you reduce code duplication.
>

## Summary

In one sentence: **a class itself or a callable instance can both be a dependency**. `__init__` fixes the configuration, `__call__` handles the request — be clear about the scope of the state.
