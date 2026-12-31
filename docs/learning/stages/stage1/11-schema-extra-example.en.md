# Body - Fields - Schema Extra Example

Learning index: [Tutorial - User Guide 11-schema-extra-example](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/schema-extra-example/ (MIT license)

## Goals for this section

- Be able to give a model a complete request body example
- Know the differences between the three levels of examples and their trade-offs
- Know that examples are not validated but must be self-consistent and valid

You can declare examples of the data your application will receive.

There are several ways to do it.

## Extra JSON Schema data in Pydantic models { #extra-json-schema-data-in-pydantic-models }

You can declare `examples` for a Pydantic model, and they will be added to the generated JSON Schema.

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "name": "Foo",
                    "description": "A very nice Item",
                    "price": 35.4,
                    "tax": 3.2,
                }
            ]
        }
    }

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    results = {"item_id": item_id, "item": item}
    return results
```

That extra info will be added as-is to the output **JSON Schema** for that model, and will be used in the API docs.

You can use the attribute `model_config`, which takes a `dict`, see [Pydantic docs: Configuration](https://pydantic.dev/docs/validation/latest/api/pydantic/config/).

You can set `"json_schema_extra"` with a `dict` containing any additional data you want to show up in the generated JSON Schema, including `examples`.

> **Tip**
>
>
> You can use that same technique to extend the JSON Schema and add your own custom extra info.
>
> For example, you could use it to add metadata for a frontend user interface, etc.
>

> **Note**
>
>
> OpenAPI 3.1.0 (used since FastAPI 0.99.0) added support for `examples`, which is part of the **JSON Schema** standard.
>
> Before that, only the keyword `example` with a single example was supported. OpenAPI 3.1.0 still supports it, but it is deprecated and is not part of the JSON Schema standard. So, it is recommended to migrate `example` to `examples`. 🤓
>
> You can read more at the end of this page.
>

## `Field` additional arguments { #field-additional-arguments }

When using `Field()` with Pydantic models, you can also declare additional `examples`:

```python
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

class Item(BaseModel):
    name: str = Field(examples=["Foo"])
    description: str | None = Field(default=None, examples=["A very nice Item"])
    price: float = Field(examples=[35.4])
    tax: float | None = Field(default=None, examples=[3.2])

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    results = {"item_id": item_id, "item": item}
    return results
```

## `examples` in JSON Schema - OpenAPI { #examples-in-json-schema-openapi }

When using any of:

- `Path()`
- `Query()`
- `Header()`
- `Cookie()`
- `Body()`
- `Form()`
- `File()`

You can also declare a set of `examples` with additional information that will be added to their **JSON Schema** inside of **OpenAPI**.

### `Body` with `examples` { #body-with-examples }

Here we pass `examples` to `Body()`, containing an example of the expected data:

```python
from typing import Annotated

from fastapi import Body, FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

@app.put("/items/{item_id}")
async def update_item(
    item_id: int,
    item: Annotated[
        Item,
        Body(
            examples=[
                {
                    "name": "Foo",
                    "description": "A very nice Item",
                    "price": 35.4,
                    "tax": 3.2,
                }
            ],
        ),
    ],
):
    results = {"item_id": item_id, "item": item}
    return results
```

### Example in the docs UI { #example-in-the-docs-ui }

With any of the methods above, it would look like this in the `/docs`:

![Swagger UI: example values for the request body](assets/11-schema-extra-example-official-image01.png)

### `Body` with multiple `examples` { #body-with-multiple-examples }

Of course, you can also pass multiple `examples`:

```python
from typing import Annotated

from fastapi import Body, FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

@app.put("/items/{item_id}")
async def update_item(
    *,
    item_id: int,
    item: Annotated[
        Item,
        Body(
            examples=[
                {
                    "name": "Foo",
                    "description": "A very nice Item",
                    "price": 35.4,
                    "tax": 3.2,
                },
                {
                    "name": "Bar",
                    "price": "35.4",
                },
                {
                    "name": "Baz",
                    "price": "thirty five point four",
                },
            ],
        ),
    ],
):
    results = {"item_id": item_id, "item": item}
    return results
```

When you do that, the examples will be part of the internal **JSON Schema** for that body data.

However, at the time of <dfn title="2023-08-26">writing this</dfn>, Swagger UI, which is in charge of showing the docs UI, does not support showing multiple examples of the data in **JSON Schema**. But keep reading, there's a workaround below.

### OpenAPI-specific `examples` { #openapi-specific-examples }

Before **JSON Schema** supported `examples`, OpenAPI already supported a different field also called `examples`.

This **OpenAPI-specific** `examples` goes in another place in the OpenAPI specification. It goes in the **details for each *path operation***, not in each JSON Schema.

And Swagger UI has supported this specific `examples` field for a long time. So, you can use it to **show** different **examples** in the docs UI.

The structure of this OpenAPI-specific field `examples` is a `dict` with **multiple examples** (instead of a `list`), each with extra information that will be added to **OpenAPI**.

This doesn't go inside each of the JSON Schemas contained in OpenAPI, it goes directly in the *path operation*.

### Using the `openapi_examples` parameter { #using-the-openapi-examples-parameter }

You can declare this OpenAPI-specific `examples` in FastAPI using the parameter `openapi_examples` for:

- `Path()`
- `Query()`
- `Header()`
- `Cookie()`
- `Body()`
- `Form()`
- `File()`

The keys of the `dict` identify each example, and each value is another `dict`.

Each specific example `dict` in the `examples` can contain:

- `summary`: a short description for the example.
- `description`: a long description that can contain Markdown text.
- `value`: this is the actual example shown, e.g. a `dict`.
- `externalValue`: alternative to `value`, a URL pointing to the example. Although it might not be as well supported by tools as `value`.

You can use it like:

```python
from typing import Annotated

from fastapi import Body, FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

@app.put("/items/{item_id}")
async def update_item(
    *,
    item_id: int,
    item: Annotated[
        Item,
        Body(
            openapi_examples={
                "normal": {
                    "summary": "A normal example",
                    "description": "A **normal** item works correctly.",
                    "value": {
                        "name": "Foo",
                        "description": "A very nice Item",
                        "price": 35.4,
                        "tax": 3.2,
                    },
                },
                "converted": {
                    "summary": "An example with converted data",
                    "description": "FastAPI can convert price `strings` to actual `numbers` automatically",
                    "value": {
                        "name": "Bar",
                        "price": "35.4",
                    },
                },
                "invalid": {
                    "summary": "Invalid data is rejected with an error",
                    "value": {
                        "name": "Baz",
                        "price": "thirty five point four",
                    },
                },
            },
        ),
    ],
):
    results = {"item_id": item_id, "item": item}
    return results
```

### OpenAPI examples in the docs UI { #openapi-examples-in-the-docs-ui }

With `openapi_examples` added to `Body()`, the `/docs` would look like:

![Swagger UI: drop-down selection of multiple OpenAPI examples](assets/11-schema-extra-example-official-image02.png)

## Technical details { #technical-details }

> **Tip**
>
>
> If you are already using **FastAPI** version **0.99.0 or above**, you can probably **skip** these details.
>
> They are more relevant for earlier versions, before OpenAPI 3.1.0 was available.
>
> You can take this as a short **history lesson** about OpenAPI and JSON Schema. 🤓
>

> **Warning**
>
>
> These are very technical details about the **JSON Schema** and **OpenAPI** standards.
>
> If the ideas above are already enough for you, you might not need these details, you can just skip them.
>

Before OpenAPI 3.1.0, OpenAPI used an older, modified version of **JSON Schema**.

JSON Schema didn't have `examples` at the time, so OpenAPI added its own `example` field in its modified version.

OpenAPI also added `example` and `examples` fields in other parts of the specification:

- [`Parameter Object` (in the specification)](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.1.0.md#parameter-object), used by FastAPI's:
    - `Path()`
    - `Query()`
    - `Header()`
    - `Cookie()`
- [`Media Type Object` in the `content` field of the `Request Body Object` (in the specification)](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.1.0.md#media-type-object), used by FastAPI's:
    - `Body()`
    - `File()`
    - `Form()`

> **Note**
>
>
> This old, OpenAPI-specific `examples` parameter was renamed to `openapi_examples` since FastAPI `0.103.0`.
>

### JSON Schema's `examples` field { #json-schemas-examples-field }

Later, JSON Schema added an [`examples`](https://json-schema.org/draft/2019-09/json-schema-validation.html#rfc.section.9.5) field in a new version of the specification.

Then the new OpenAPI 3.1.0 was based on the latest version (JSON Schema 2020-12), which includes this new `examples` field.

Now, this new `examples` field is preferred over the old, single (and custom) `example` field, which is deprecated.

In JSON Schema, this new `examples` field is **just a `list` of examples**, not a `dict` with extra metadata as in the other places in OpenAPI mentioned above.

> **Note**
>
>
> Even after OpenAPI 3.1.0 was released with this simpler integration with JSON Schema, for a while Swagger UI, which provides the automatic docs, didn't support OpenAPI 3.1.0 (it has supported it since version 5.0.0 🎉).
>
> So, versions of FastAPI before 0.99.0 still used an OpenAPI version lower than 3.1.0.
>

### Pydantic and FastAPI `examples` { #pydantic-and-fastapi-examples }

When you add `examples` in a Pydantic model, using `schema_extra` or `Field(examples=["something"])`, those examples will be added to the **JSON Schema** for that Pydantic model.

And that **JSON Schema** for the Pydantic model will be included in the **OpenAPI** for your API, and then used in the docs UI.

In versions of FastAPI before 0.99.0 (0.99.0 and above use the newer OpenAPI 3.1.0), when you used `example` or `examples` with the other tools (`Query()`, `Body()`, etc.), those examples were not added to the JSON Schema describing that data (not even to OpenAPI's own version of JSON Schema), but were added directly to the *path operation* declaration in OpenAPI (outside of the part where OpenAPI uses JSON Schema).

But now that FastAPI 0.99.0 and above use OpenAPI 3.1.0 (which uses JSON Schema 2020-12) and Swagger UI 5.0.0 and above, everything is more consistent, and examples are included in the JSON Schema.

### Swagger UI and OpenAPI-specific `examples` { #swagger-ui-and-openapi-specific-examples }

As Swagger UI didn't support multiple JSON Schema examples as of 2023-08-26, users couldn't show multiple examples in the docs.

To solve this, FastAPI `0.103.0` **added support** for declaring the same old **OpenAPI-specific** `examples` field with the new parameter `openapi_examples`. 🤓

### Summary { #summary }

I used to say I didn't like history... and now here I am teaching "technical history". 😅

In short, **upgrade to FastAPI 0.99.0 or above**, everything will be **simpler, more consistent and intuitive**, and you won't need to know these historical details. 😎

## Summary

In one sentence: **example data comes at three levels: model, field, and endpoint**. Examples are there for people to copy, so they must pass their own validation, otherwise they mislead callers.
