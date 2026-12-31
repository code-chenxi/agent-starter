# Dataclasses

Learning index: [Advanced User Guide 15-dataclasses](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/dataclasses/ (MIT License)

## Goals for this section

- Be able to receive a request body with a dataclass
- Know the trade-offs versus `BaseModel`
- Use `default_factory` for mutable default values

FastAPI is built on **Pydantic**, and I have already shown you how to declare requests and responses using Pydantic models.

But FastAPI also supports using [`dataclasses`](https://docs.python.org/3/library/dataclasses.html) in the same way:

```python
from dataclasses import dataclass

from fastapi import FastAPI

@dataclass
class Item:
    name: str
    price: float
    description: str | None = None
    tax: float | None = None

app = FastAPI()

@app.post("/items/")
async def create_item(item: Item):
    return item
```
This still benefits from **Pydantic**, because of its [built-in support for `dataclasses`](https://pydantic.dev/docs/validation/latest/concepts/dataclasses/#usage-of-stdlib-dataclasses-with-basemodel).

So, even though the code above doesn't explicitly use Pydantic, FastAPI will use Pydantic to convert those standard dataclasses into Pydantic-style dataclasses.

And it still supports the following features:

* Data validation
* Data serialization
* Data documentation, etc.

This works the same way as when using Pydantic models. And under the hood it is actually implemented with Pydantic.

> **Note: Note**
>
>
> Note that dataclasses can't do everything Pydantic models can do.
>
> So you might still need to use Pydantic models.
>
> But if you already have a bunch of dataclasses, this trick can make them work well for a Web API using FastAPI. 🤓

## Dataclasses in `response_model` { #dataclasses-in-response-model }

You can also use `dataclasses` in the `response_model` parameter:

```python
from dataclasses import dataclass, field

from fastapi import FastAPI

@dataclass
class Item:
    name: str
    price: float
    tags: list[str] = field(default_factory=list)
    description: str | None = None
    tax: float | None = None

app = FastAPI()

@app.get("/items/next", response_model=Item)
async def read_next_item():
    return {
        "name": "Island In The Moon",
        "price": 12.99,
        "description": "A place to be playin' and havin' fun",
        "tags": ["breater"],
    }
```
That dataclass will be automatically converted to a Pydantic dataclass.

This way, its schema will be shown in the API documentation interface:

![The dataclass schema automatically shown in the API docs](assets/15-dataclasses-official-image01.png)

## Dataclasses in Nested Data Structures { #dataclasses-in-nested-data-structures }

You can also combine `dataclasses` with other type annotations to create nested data structures.

In some cases, you might still need to use Pydantic's version of `dataclasses`. For example, if the automatically generated API docs have errors.

In that case, you can directly replace the standard `dataclasses` with `pydantic.dataclasses`, which is a drop-in replacement:

```python
from dataclasses import field  # (1)

from fastapi import FastAPI
from pydantic.dataclasses import dataclass  # (2)

@dataclass
class Item:
    name: str
    description: str | None = None

@dataclass
class Author:
    name: str
    items: list[Item] = field(default_factory=list)  # (3)

app = FastAPI()

@app.post("/authors/{author_id}/items/", response_model=Author)  # (4)
async def create_author_items(author_id: str, items: list[Item]):  # (5)
    return {"name": author_id, "items": items}  # (6)

@app.get("/authors/", response_model=list[Author])  # (7)
def get_authors():  # (8)
    return [  # (9)
        {
            "name": "Breaters",
            "items": [
                {
                    "name": "Island In The Moon",
                    "description": "A place to be playin' and havin' fun",
                },
                {"name": "Holy Buddies"},
            ],
        },
        {
            "name": "System of an Up",
            "items": [
                {
                    "name": "Salt",
                    "description": "The kombucha mushroom people's favorite",
                },
                {"name": "Pad Thai"},
                {
                    "name": "Lonely Night",
                    "description": "The mostests lonliest nightiest of allest",
                },
            ],
        },
    ]
```
1. We still import `field` from the standard library `dataclasses`.
2. `pydantic.dataclasses` is a drop-in replacement for `dataclasses`.
3. The `Author` dataclass contains a list of `Item` dataclasses.
4. The `Author` dataclass is used as the `response_model` parameter.
5. You can use other standard type annotations together with dataclasses as the request body.

   In this example, it is a list of `Item` dataclasses.
6. Here we return a dict, where `items` is a list of dataclasses.

   FastAPI can still <dfn title="convert data into a format that can be transmitted">serialize</dfn> the data to JSON.
7. Here the `response_model` uses the type annotation "list of `Author` dataclasses".

   Likewise, you can combine `dataclasses` with standard type annotations.
8. Note that this *path operation function* uses a regular `def` instead of `async def`.

   As always, in FastAPI you can combine `def` and `async def` as needed.

   If you need a refresher on when to use which, check the _"In a hurry?"_ section in the docs about [`async` and `await`](https://fastapi.tiangolo.com/async/#in-a-hurry).
9. This *path operation function* doesn't return a dataclass (of course it could), but a list of dicts containing the internal data.

   FastAPI will use the `response_model` parameter (which contains dataclasses) to convert the response.

You can combine `dataclasses` with other type annotations in many different ways to build complex data structures.

For more details, see the inline comment hints in the code above.

## Learn More { #learn-more }

You can also combine `dataclasses` with other Pydantic models, inherit from them, include them in your own models, etc.

To learn more, check the [Pydantic documentation on dataclasses](https://pydantic.dev/docs/validation/latest/concepts/dataclasses/).

## Version { #version }

Available since FastAPI version `0.67.0`. 🔖
