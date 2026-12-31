# Query Parameters and String Validations ⭐

Learning index: [Tutorial - User Guide 05-query-params-str-validations](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/query-params-str-validations/ (MIT license)

## Goals for this section

- Be able to write length-limit validation with Annotated + Query
- Know the matching semantics of pattern and its anchors
- Be able to use alias to handle hyphenated parameter names
- Be able to receive list-type query parameters

**FastAPI** allows you to declare additional information and validation for your parameters.

Let's take this application as an example:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/")
async def read_items(q: str | None = None):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

The query parameter `q` is of type `str | None`, meaning that it's of type `str` but could also be `None`, and indeed, the default value is `None`, so FastAPI will know it's not required.

> **Note**
>
>
> FastAPI will know that the value of `q` is not required because of the default value `= None`.
>
> Having the type annotated as `str | None` will let your editor give you better support and detect errors.
>

## Additional validation { #additional-validation }

We are going to enforce that even though `q` is optional, whenever it is provided, **the length doesn't exceed 50 characters**.

### Import `Query` and `Annotated` { #import-query-and-annotated }

To achieve that, first import:

- `Query` from `fastapi`
- `Annotated` from `typing`

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(q: Annotated[str | None, Query(max_length=50)] = None):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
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
> Make sure you [upgrade the FastAPI version](https://fastapi.tiangolo.com/tutorial/.deployment/versions/#upgrading-the-fastapi-versions) to at least 0.95.1 before using `Annotated`.
>

## Use `Annotated` in the type for the `q` parameter { #use-annotated-in-the-type-for-the-q-parameter }

Remember I told you in the [Python Types Intro](https://fastapi.tiangolo.com/tutorial/.python-types/#type-hints-with-metadata-annotations) that you could add metadata to your parameters with `Annotated`?

Now is the time to use it with FastAPI. 🚀

Our previous type annotation was:

```Python
q: str | None = None
```

What we are going to do is wrap it with `Annotated`, so it becomes:

```Python
q: Annotated[str | None] = None
```

They mean the same, `q` is a parameter that can be a `str` or `None`, and by default it's `None`.

Now comes the interesting part. 🎉

## Add `Query` to `Annotated` in the `q` parameter { #add-query-to-annotated-in-the-q-parameter }

Now that we have `Annotated`, we can put more information in it (in this case, additional validation). Add `Query` inside `Annotated`, and set the parameter `max_length` to `50`:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(q: Annotated[str | None, Query(max_length=50)] = None):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

Notice that the default value is still `None`, so the parameter is still optional.

But now by putting `Query(max_length=50)` inside of `Annotated`, we are telling FastAPI that we want it to have **additional validation** for this value, we want it to have maximum 50 characters. 😎

> **Tip**
>
>
> We are using `Query()` because this is a **query parameter**. Later we will see others like `Path()`, `Body()`, `Header()` and `Cookie()`, which also accept the same parameters as `Query()`.
>

FastAPI will now:

- **Validate** the data making sure that the max length is 50 characters
- Show a **clear error** for the client when the data is not valid
- **Document** the parameter in the OpenAPI schema *path operation* (so it will show up in the **automatic docs UI**)

## Alternative (old) `Query` as the default value { #alternative-old-query-as-the-default-value }

Earlier versions of FastAPI (before <dfn title="earlier than 2023-03">0.95.0</dfn>) required you to put `Query` as the default value of the parameter, instead of inside `Annotated`. You will probably see it used that way in many places, so I'm showing it to you as well.

> **Tip**
>
>
> For new code, and when possible, use `Annotated` as described above. It has several advantages (described below) and no disadvantages. 🍰
>

Use `Query()` as the default value of your function parameter, and set the parameter `max_length` to 50:

```python
from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(q: str | None = Query(default=None, max_length=50)):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

As in this case (without `Annotated`) we have to replace the default value `None` in the function with `Query()`, we need to set the default value with the parameter `Query(default=None)`, it serves the same purpose (at least for FastAPI).

So:

```Python
q: str | None = Query(default=None)
```

...will make the parameter optional, with a default value of `None`, equivalent to:

```Python
q: str | None = None
```

But the version with `Query` will explicitly declare it as a query parameter.

Then we can pass more parameters to `Query`. In this case, the `max_length` parameter that applies to strings:

```Python
q: str | None = Query(default=None, max_length=50)
```

This will validate the data, show a clear error when the data is not valid, and document the parameter in the OpenAPI schema *path operation*.

### `Query` as the default value or in `Annotated` { #query-as-the-default-value-or-in-annotated }

Notice that when you use `Query` in `Annotated`, you cannot use the `default` parameter of `Query` anymore.

Instead, you should use the actual default value of the function parameter. Otherwise, it would be inconsistent.

For example, this would not be allowed:

```Python
q: Annotated[str, Query(default="rick")] = "morty"
```

...because it's not clear if the default value should be `"rick"` or `"morty"`.

So, you should use (recommended):

```Python
q: Annotated[str, Query()] = "rick"
```

...or in old code bases you would see:

```Python
q: str = Query(default="rick")
```

### Advantages of `Annotated` { #advantages-of-annotated }

It is **recommended** to use `Annotated` instead of putting `Query` in the default value of the function parameter, it's **better** in many ways. 🤓

The **default value** of the function parameter is the **actual default value**, that's more intuitive for Python. 😌

You can **call the function directly** somewhere **else** without FastAPI, and it will **work as expected**. If there are **required** parameters (without a default value), your **editor** will complain, and **Python** will also complain if you don't pass the required parameters when running it.

When you don't use `Annotated` and use the **(old) default value style** instead, if you call the function somewhere **else** without FastAPI, you have to **remember** to pass the arguments to the function, or you will get values different from what you expect (like a `QueryInfo` object instead of a `str`). And your editor won't complain, and Python won't complain when calling it, only when the operations inside the function fail.

As `Annotated` can include multiple metadata annotations, you can even use the same function with other tools, like [Typer](https://typer.tiangolo.com/). 🚀

## Add more validations { #add-more-validations }

You can also add a parameter `min_length`:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(
    q: Annotated[str | None, Query(min_length=3, max_length=50)] = None,
):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

## Add regular expressions { #add-regular-expressions }

You can define a regular expression `pattern` that the parameter should match:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(
    q: Annotated[
        str | None, Query(min_length=3, max_length=50, pattern="^fixedquery$")
    ] = None,
):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

This specific regular expression checks that the received parameter value:

- `^`: starts with the following characters, doesn't have characters before.
- `fixedquery`: has the exact value `fixedquery`.
- `$`: ends there, doesn't have any more characters after `fixedquery`.

If you feel lost with all these **"regular expressions"** concepts, don't worry. They are difficult for many people. You can still do a lot of things without needing regular expressions yet.

But now you know you can use them directly in **FastAPI** when you need them.

## Default values { #default-values }

Of course, you can also use default values other than `None`.

Let's say that you want to declare the query parameter `q` with a `min_length` of `3`, and a default value of `"fixedquery"`:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(q: Annotated[str, Query(min_length=3)] = "fixedquery"):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

> **Note**
>
>
> Having a default value of any type, including `None`, makes the parameter optional (not required).
>

## Required parameters { #required-parameters }

When we don't need to declare more validations or metadata, we can make the query parameter `q` required by just not declaring any default, like:

```Python
q: str
```

instead of:

```Python
q: str | None = None
```

But now we are declaring it with `Query`, for example:

```Python
q: Annotated[str | None, Query(min_length=3)] = None
```

So, when using `Query` and needing to declare a value as required, you can simply not declare a default value:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(q: Annotated[str, Query(min_length=3)]):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

### Required parameters and `None` { #required-parameters-and-none }

The type `str | None` allows the Python value `None`, but it does not make the query parameter optional. With no default value, the parameter is still required:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(q: Annotated[str | None, Query(min_length=3)]):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

Query parameter values arrive as strings, and there is no built-in representation of `None`. Sending `?q=None` or `?q=null` passes the strings `"None"` and `"null"` respectively. Sending `?q=` passes an empty string, which in this example fails the `min_length=3` validation.

To let clients omit `q` and use `None` as its value, set its default to `None`:

```Python
q: Annotated[str | None, Query(min_length=3)] = None
```

Unlike query parameters, a JSON request body can contain an explicit `null` value.

## Query parameter list / multiple values { #query-parameter-list-multiple-values }

When you define a query parameter explicitly with `Query`, you can also declare it to receive a list of values, or said in another way, to receive multiple values.

For example, to declare a query parameter `q` that can appear multiple times in the URL, you could write:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(q: Annotated[list[str] | None, Query()] = None):
    query_items = {"q": q}
    return query_items
```

Then, with a URL like:

```
http://localhost:8000/items/?q=foo&q=bar
```

you would receive the multiple values of the `q` *query parameter* (`foo` and `bar`) in your *path operation function* parameter `q`, as a Python `list`.

So, the response for that URL would be:

```JSON
{
  "q": [
    "foo",
    "bar"
  ]
}
```

> **Tip**
>
>
> To declare a query parameter with a type of `list`, like in the example above, you need to explicitly use `Query`, otherwise it would be interpreted as a request body.
>

The interactive API docs will be updated accordingly, to allow multiple values:

![Swagger UI: multiple values for the list query parameter q](assets/05-query-params-str-validations-official-image02.png)

### Query parameter list / multiple values with defaults { #query-parameter-list-multiple-values-with-defaults }

You can also define a default `list` when no values are given:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(q: Annotated[list[str], Query()] = ["foo", "bar"]):
    query_items = {"q": q}
    return query_items
```

If you go to:

```
http://localhost:8000/items/
```

the default value of `q` will be: `["foo", "bar"]`, and your response will be:

```JSON
{
  "q": [
    "foo",
    "bar"
  ]
}
```

#### Using just `list` { #using-just-list }

You can also use `list` directly instead of `list[str]`:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(q: Annotated[list, Query()] = []):
    query_items = {"q": q}
    return query_items
```

> **Note**
>
>
> Keep in mind that FastAPI won't check the contents of the list in that case.
>
> For example, `list[int]` would check (and document in the docs) that the contents of the list are integers. But `list` alone won't.
>

## Declare more metadata { #declare-more-metadata }

You can add more information about the parameter.

That information will be included in the generated OpenAPI and used by the documentation user interfaces and external tools.

> **Note**
>
>
> Remember that different tools might have different levels of OpenAPI support.
>
> Some of them might not show all the extra information declared yet, although in most cases, the missing functionality is already planned for development.
>

You can add a `title`:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(
    q: Annotated[str | None, Query(title="Query string", min_length=3)] = None,
):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

And a `description`:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(
    q: Annotated[
        str | None,
        Query(
            title="Query string",
            description="Query string for the items to search in the database that have a good match",
            min_length=3,
        ),
    ] = None,
):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

## Alias parameters { #alias-parameters }

Imagine that you want the parameter to be named `item-query`.

Like in:

```
http://127.0.0.1:8000/items/?item-query=foobaritems
```

But `item-query` is not a valid Python variable name.

The closest would be `item_query`.

But you still need it to be exactly `item-query` in the URL...

Then you can declare an alias, and that alias is what will be used to find the parameter value in the URL:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(q: Annotated[str | None, Query(alias="item-query")] = None):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

## Deprecating parameters { #deprecating-parameters }

Now let's say you don't like this parameter anymore.

You have to leave it there for a while because clients are using it, but you want the docs to clearly show it as <dfn title="obsolete, recommended not to use it">deprecated</dfn>.

Then pass the parameter `deprecated=True` to `Query`:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(
    q: Annotated[
        str | None,
        Query(
            alias="item-query",
            title="Query string",
            description="Query string for the items to search in the database that have a good match",
            min_length=3,
            max_length=50,
            pattern="^fixedquery$",
            deprecated=True,
        ),
    ] = None,
):
    results = {"items": [{"item_id": "Foo"}, {"item_id": "Bar"}]}
    if q:
        results.update({"q": q})
    return results
```

The docs will show it like this:

![Swagger UI: the deprecated query parameter item-query](assets/05-query-params-str-validations-official-image01.png)

## Exclude parameters from OpenAPI { #exclude-parameters-from-openapi }

To exclude a query parameter from the generated OpenAPI schema (and thus, from the automatic documentation systems), set the parameter `include_in_schema` of `Query` to `False`:

```python
from typing import Annotated

from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/items/")
async def read_items(
    hidden_query: Annotated[str | None, Query(include_in_schema=False)] = None,
):
    if hidden_query:
        return {"hidden_query": hidden_query}
    else:
        return {"hidden_query": "Not found"}
```

## Custom validation { #custom-validation }

Sometimes you need to do some **custom validation** that cannot be done with the parameters above.

In those cases, you can use a **custom validation function** that will be applied after the normal validation (for example, after checking that the value is a `str`).

You can do that using [Pydantic's `AfterValidator`](https://pydantic.dev/docs/validation/latest/concepts/validators/#field-after-validator) in `Annotated`.

> **Tip**
>
>
> Pydantic also has [`BeforeValidator`](https://pydantic.dev/docs/validation/latest/concepts/validators/#field-before-validator) and others. 🤓
>

For example, this custom validator checks that the item ID starts with `isbn-` (for <abbr title="International Standard Book Number">ISBN</abbr> book numbers) or `imdb-` (for <abbr title="Internet Movie Database: a website with movie information">IMDB</abbr> movie URL IDs):

```python
import random
from typing import Annotated

from fastapi import FastAPI
from pydantic import AfterValidator

app = FastAPI()

data = {
    "isbn-9781529046137": "The Hitchhiker's Guide to the Galaxy",
    "imdb-tt0371724": "The Hitchhiker's Guide to the Galaxy",
    "isbn-9781439512982": "Isaac Asimov: The Complete Stories, Vol. 2",
}

def check_valid_id(id: str):
    if not id.startswith(("isbn-", "imdb-")):
        raise ValueError('Invalid ID format, it must start with "isbn-" or "imdb-"')
    return id

@app.get("/items/")
async def read_items(
    id: Annotated[str | None, AfterValidator(check_valid_id)] = None,
):
    if id:
        item = data.get(id)
    else:
        id, item = random.choice(list(data.items()))
    return {"id": id, "name": item}
```

> **Note**
>
>
> This is available in Pydantic 2 or above. 😎
>

> **Tip**
>
>
> If you need to do any validation that requires communication with **external components**, like a database or other API, you should use **FastAPI dependencies** instead, you will learn about them later.
>
> These custom validators are for things that can be done by just checking the **same data** in the request.
>

### Understand that code { #understand-that-code }

The key point is just: use **`AfterValidator`** with a function in `Annotated`. You can skip this section if you are not interested. 🤸

---

But if you are curious about this specific example and still want to keep reading, here are some extra details.

#### String with `value.startswith()` { #string-with-value-startswith }

Did you notice that `value.startswith()` for strings can receive a tuple, and it will check each of the values in the tuple:

```python
import random
from typing import Annotated

from fastapi import FastAPI
from pydantic import AfterValidator

app = FastAPI()

data = {
    "isbn-9781529046137": "The Hitchhiker's Guide to the Galaxy",
    "imdb-tt0371724": "The Hitchhiker's Guide to the Galaxy",
    "isbn-9781439512982": "Isaac Asimov: The Complete Stories, Vol. 2",
}

def check_valid_id(id: str):
    if not id.startswith(("isbn-", "imdb-")):
        raise ValueError('Invalid ID format, it must start with "isbn-" or "imdb-"')
    return id

@app.get("/items/")
async def read_items(
    id: Annotated[str | None, AfterValidator(check_valid_id)] = None,
):
    if id:
        item = data.get(id)
    else:
        id, item = random.choice(list(data.items()))
    return {"id": id, "name": item}
```

#### A random item { #a-random-item }

With `data.items()` we get an <dfn title="something that can be iterated with a for loop, like a list, set, etc.">iterable</dfn> of tuples, each with the key and value of each item in the dict.

We convert that iterable to an actual `list` with `list(data.items())`.

Then with `random.choice()` we can get a **random value** from that list, which is a tuple of `(id, name)`. It could look like `("imdb-tt0371724", "The Hitchhiker's Guide to the Galaxy")`.

Then we assign the **two values** of that tuple to the variables `id` and `name`.

So, even if the user doesn't provide an item ID, they will still get a random recommendation.

...and we did all that in **one simple line of code**. 🤯 Don't you love Python? 🐍

```python
import random
from typing import Annotated

from fastapi import FastAPI
from pydantic import AfterValidator

app = FastAPI()

data = {
    "isbn-9781529046137": "The Hitchhiker's Guide to the Galaxy",
    "imdb-tt0371724": "The Hitchhiker's Guide to the Galaxy",
    "isbn-9781439512982": "Isaac Asimov: The Complete Stories, Vol. 2",
}

def check_valid_id(id: str):
    if not id.startswith(("isbn-", "imdb-")):
        raise ValueError('Invalid ID format, it must start with "isbn-" or "imdb-"')
    return id

@app.get("/items/")
async def read_items(
    id: Annotated[str | None, AfterValidator(check_valid_id)] = None,
):
    if id:
        item = data.get(id)
    else:
        id, item = random.choice(list(data.items()))
    return {"id": id, "name": item}
```

## Recap { #recap }

You can declare additional validations and metadata for your parameters.

Generic validations and metadata:

- `alias`
- `title`
- `description`
- `deprecated`

String specific validations:

- `min_length`
- `max_length`
- `pattern`

You can also use `AfterValidator` for custom validation.

In these examples, you saw how to declare validations for `str` values.

See the next chapter to learn how to declare validations for other types, like numbers.

## Summary

In one sentence: **declare string validations with Annotated + Query**. If length or regex requirements are not met you get a 422 right away, and list parameters are passed by repeating the same name.
