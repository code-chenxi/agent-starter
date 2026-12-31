# Path Parameters and Numeric Validations ⭐

Learning index: [Tutorial - User Guide 06-path-params-numeric-validations](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/path-params-numeric-validations/ (MIT license)

## Goals for this section

- Be able to use `Path` to declare `gt`/`ge`/`lt`/`le` numeric validations for path parameters
- Know that `Query` can declare the same numeric validations and metadata
- Know that numeric validation completes before entering the function, so the function receives valid values

Same as with `Query` you can declare more validations and metadata for query parameters, you can also declare the same type of validations and metadata for path parameters using `Path`.

## Import `Path` { #import-path }

First, import `Path` from `fastapi`, and import `Annotated`:

```python
from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get")],
    q: Annotated[str | None, Query(alias="item-query")] = None,
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

> **Note**
>
>
> FastAPI added support for `Annotated` (and started recommending it) in version 0.95.0.
>
> If you have an older version, you will get errors when trying to use `Annotated`.
>
> Make sure you [upgrade](https://fastapi.tiangolo.com/tutorial/.deployment/versions/#upgrading-the-fastapi-versions) the FastAPI version to at least 0.95.1 before using `Annotated`.
>

## Declare metadata { #declare-metadata }

You can declare all the same parameters as with `Query`.

For example, to declare a `title` metadata value for the path parameter `item_id`, you can do:

```python
from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get")],
    q: Annotated[str | None, Query(alias="item-query")] = None,
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

> **Note**
>
>
> A path parameter is always required as it has to be part of the path. Adding `None` to its type does not make it optional. Parameters declared with `Path` cannot have a default value.
>

## Order the parameters as you need { #order-the-parameters-as-you-need }

> **Tip**
>
>
> If you use `Annotated`, this might not be as important or necessary.
>

Let's say you want to declare the query parameter `q` as a required `str`.

And you don't need to declare anything else for that parameter, so you don't actually need `Query`.

But you still need to use `Path` for the path parameter `item_id`. And for some reason you don't want to use `Annotated`.

If you put a parameter with a "default" before a parameter without a "default", Python will error.

But you can reorder them, putting the parameter without a default value (the query parameter `q`) first.

For **FastAPI** it doesn't matter. It will detect the parameters by their names, types and default declarations (`Query`, `Path`, etc), not by their order.

So, you can declare your function like:

```python
from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(q: str, item_id: int = Path(title="The ID of the item to get")):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

But remember, if you use `Annotated`, you won't have this problem, because you are not using `Query()` or `Path()` as the default value of the function parameter.

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    q: str, item_id: Annotated[int, Path(title="The ID of the item to get")]
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

## Order the parameters as you need, tricks { #order-the-parameters-as-you-need-tricks }

> **Tip**
>
>
> If you use `Annotated`, this might not be as important or necessary.
>

There is a **little trick** that might be convenient, although you won't need it often.

If you want to:

* declare the query parameter `q` without `Query` and without any default value
* declare the path parameter `item_id` with `Path`
* have them in a different order than above
* not use `Annotated`

...Python has a small special syntax for that.

Pass `*` as the first parameter of the function.

Python won't do anything with that `*`, but it will know that all the following parameters should be called as keyword arguments (key-value pairs), also known as <abbr title="from: K-ey W-ord Arg-uments"><code>kwargs</code></abbr>. Even if they don't have a default value.

```python
from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(*, item_id: int = Path(title="The ID of the item to get"), q: str):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

### Better with `Annotated` { #better-with-annotated }

Remember that if you use `Annotated`, because you are not using function parameter default values, you won't have this problem, and you probably won't need to use `*`.

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get")], q: str
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

## Number validations: greater than or equal { #number-validations-greater-than-or-equal }

With `Query` and `Path` (and others you'll see later) you can declare number constraints.

Here, with `ge=1`, `item_id` will have to be an integer number greater than or equal (`g`reater than or `e`qual) to `1`.

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get", ge=1)], q: str
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

## Number validations: greater than and less than or equal { #number-validations-greater-than-and-less-than-or-equal }

The same applies for:

* `gt`: greater than (`g`reater `t`han)
* `le`: less than or equal (`l`ess than or `e`qual)

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get", gt=0, le=1000)],
    q: str,
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

## Number validations: floats, greater than and less than { #number-validations-floats-greater-than-and-less-than }

Number validations also work for `float` values.

Being able to declare <abbr title="greater than"><code>gt</code></abbr> and not only <abbr title="greater than or equal"><code>ge</code></abbr> becomes important here. For example, you can require a value to be greater than `0`, even if it's less than `1`.

So, `0.5` will be a valid value. But `0.0` or `0` won't be.

The same goes for <abbr title="less than"><code>lt</code></abbr>.

```python
from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    *,
    item_id: Annotated[int, Path(title="The ID of the item to get", ge=0, le=1000)],
    q: str,
    size: Annotated[float, Query(gt=0, lt=10.5)],
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    if size:
        results.update({"size": size})
    return results
```

## Recap { #recap }

You can declare metadata and string validations with `Query`, `Path`, and others you haven't seen yet, in the same way as for [Query Parameters and String Validations](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/).

And you can also declare number validations:

* `gt`: greater than (`g`reater `t`han)
* `ge`: greater than or equal (`g`reater than or `e`qual)
* `lt`: less than (`l`ess `t`han)
* `le`: less than or equal (`l`ess than or `e`qual)

> **Note**
>
>
> `Query`, `Path`, and others you will see later are subclasses of a common `Param` class.
>
> They all share the same parameters for additional validation and metadata that you have seen.
>

> **Note: Technical details**
>
>
> When you import `Query`, `Path`, and others from `fastapi`, they are actually functions.
>
> When called, they return instances of classes of the same name.
>
> That is, you import the function `Query`. When you call it, it returns an instance of a class also called `Query`.
>
> The reason for using these functions instead of using the classes directly is so that your editor doesn't mark errors because of their types.
>
> That way you can use normal editors and coding tools without having to add custom configurations to ignore those errors.
>

## Summary

In one sentence: **declare numeric ranges with gt/ge/lt/le in Path/Query**. Validation completes before entering the function, so the function always receives valid values.
