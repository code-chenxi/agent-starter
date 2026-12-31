# Path Operation Configuration

Learning index: [Tutorial - User Guide 25-path-operation-configuration](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/path-operation-configuration/ (MIT license)

## Goals for This Section

- Be able to use `tags` to group path operations, and use an `Enum` to manage tags
- Be able to use `summary`/`description` or a docstring to describe an endpoint
- Be able to use `response_description` to describe the response
- Be able to use `deprecated` to mark a path operation as deprecated

You can configure and add metadata to your *path operations* easily by passing parameters to the *path operation decorator*.

> **Warning: Warning**
>
>
> Note that these parameters should be passed directly to the *path operation decorator*, not to your *path operation function*.
>

## Response Status Code { #response-status-code }

You can define the (HTTP) `status_code` used for the response of your *path operation*.

You can pass directly an `int` code, like `404`.

Or if you don't remember what each code means for, you can use the shortcut constants from `status`:

```python
from fastapi import FastAPI, status
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post("/items/", status_code=status.HTTP_201_CREATED)
async def create_item(item: Item) -> Item:
    return item
```
That status code will be used for the response and will be added to the OpenAPI schema.

> **Note: Technical Details**
>
>
> You can also use `from starlette import status`.
>
> **FastAPI** provides the same `starlette.status` as `fastapi.status` just as a convenience for you, the developer. But it comes directly from Starlette.
>

## Tags { #tags }

You can add tags to your *path operation* by passing the parameter `tags` with a `list` of `str` (normally just one `str`):

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post("/items/", tags=["items"])
async def create_item(item: Item) -> Item:
    return item

@app.get("/items/", tags=["items"])
async def read_items():
    return [{"name": "Foo", "price": 42}]

@app.get("/users/", tags=["users"])
async def read_users():
    return [{"username": "johndoe"}]
```
Those tags will be added to the OpenAPI schema and used by the automatic documentation interfaces:

![Swagger UI: endpoints grouped by tag](assets/25-path-operation-configuration-official-image01.png)

### Tags with Enums { #tags-with-enums }

If your application is big, you might end up accumulating a lot of tags, and you might want to make sure you always use the same tags for related *path operations*.

For those cases, you can store the tags in an `Enum`.

**FastAPI** supports it the same as with plain strings:

```python
from enum import Enum

from fastapi import FastAPI

app = FastAPI()

class Tags(Enum):
    items = "items"
    users = "users"

@app.get("/items/", tags=[Tags.items])
async def get_items():
    return ["Portal gun", "Plumbus"]

@app.get("/users/", tags=[Tags.users])
async def read_users():
    return ["Rick", "Morty"]
```
## Summary and Description { #summary-and-description }

You can add a `summary` and `description`:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post(
    "/items/",
    summary="Create an item",
    description="Create an item with all the information, name, description, price, tax and a set of unique tags",
)
async def create_item(item: Item) -> Item:
    return item
```
## Description from Docstring { #description-from-docstring }

As descriptions tend to be long and cover multiple lines, you can declare the *path operation* description in the function <dfn title="a multiline string as the first expression inside a function (not assigned to any variable) used for documentation">docstring</dfn> and **FastAPI** will read it from there.

You can write [Markdown](https://en.wikipedia.org/wiki/Markdown) in the docstring, it will be interpreted and displayed correctly (taking into account docstring indentation).

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post("/items/", summary="Create an item")
async def create_item(item: Item) -> Item:
    """
    Create an item with all the information:

    - **name**: each item must have a name
    - **description**: a long description
    - **price**: required
    - **tax**: if the item doesn't have tax, you can omit this
    - **tags**: a set of unique tag strings for this item
    """
    return item
```
It will be used in the interactive docs:

![Swagger UI: endpoint summary and description](assets/25-path-operation-configuration-official-image02.png)

## Response Description { #response-description }

You can specify the `response_description` parameter to define the description for the response:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post(
    "/items/",
    summary="Create an item",
    response_description="The created item",
)
async def create_item(item: Item) -> Item:
    """
    Create an item with all the information:

    - **name**: each item must have a name
    - **description**: a long description
    - **price**: required
    - **tax**: if the item doesn't have tax, you can omit this
    - **tags**: a set of unique tag strings for this item
    """
    return item
```
> **Note: Note**
>
>
> Note that `response_description` is specifically for the response, while `description` is for the *path operation* in general.
>

> **Tip: Tip**
>
>
> OpenAPI requires a response description for each *path operation*.
>
> If you don't provide one, **FastAPI** will automatically generate one with "Successful response".
>

![Swagger UI: custom response description](assets/25-path-operation-configuration-official-image03.png)

## Deprecate a *Path Operation* { #deprecate-a-path-operation }

If you need to mark a *path operation* as <dfn title="obsolete, recommended not to use it">deprecated</dfn>, but not delete it, pass the parameter `deprecated`:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/", tags=["items"])
async def read_items():
    return [{"name": "Foo", "price": 42}]

@app.get("/users/", tags=["users"])
async def read_users():
    return [{"username": "johndoe"}]

@app.get("/elements/", tags=["items"], deprecated=True)
async def read_elements():
    return [{"item_id": "Foo"}]
```
It will be marked as deprecated in the docs:

![Swagger UI: deprecated endpoint greyed out](assets/25-path-operation-configuration-official-image04.png)

Check how the deprecated *path operation* looks compared to the normal ones:

![Swagger UI: normal vs. deprecated endpoints](assets/25-path-operation-configuration-official-image05.png)

## Recap { #recap }

You can easily configure and add metadata to your *path operations* by passing parameters to the *path operation decorators*.

## Summary

In one sentence: **the docs are the configuration: `tags` for grouping, `summary`/`description` for explanations, `deprecated` for deprecation**. It all goes in the decorator, and OpenAPI is generated automatically.
