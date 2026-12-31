# Return a Response Directly

Learning index: [Advanced User Guide 04-response-directly](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/response-directly/ (MIT License)

## Goals for this section

- Be able to explain that after returning a `Response` directly, the framework no longer converts or validates the data
- Know how to use `jsonable_encoder` first to convert data to JSON-compatible types
- Be able to return a `Response` with a custom `media_type` directly (for example, XML)
- Know that response model serialization performs better than returning a `JSONResponse` directly

When you create a **FastAPI** *path operation*, you can normally return any of the following data: a `dict`, a `list`, a Pydantic model, a database model, etc.

If you declare a [response model](https://fastapi.tiangolo.com/tutorial/response-model/), FastAPI will use it to serialize the data to JSON with Pydantic.

If you don't declare a response model, **FastAPI** will use the `jsonable_encoder` described in the [JSON Compatible Encoder](https://fastapi.tiangolo.com/tutorial/encoder/).
Then, **FastAPI** will put it in a `JSONResponse`.

You can also create a `JSONResponse` yourself and return it.

> **Tip: Tip**
>
>
> Normally, using a [response model](https://fastapi.tiangolo.com/tutorial/response-model/) will give you better performance than returning a `JSONResponse` directly, because it serializes the data with Pydantic in Rust.

## Return a `Response` { #return-a-response }

You can return a `Response` or any of its subclasses.

> **Note: Note**
>
>
> `JSONResponse` itself is a subclass of `Response`.

When you return a `Response`, **FastAPI** will pass it through directly.

**FastAPI** won't do any data conversion with Pydantic models, won't convert the response content to any type, etc.

This gives you great flexibility. You can return any data type, override any data declaration or validation, etc.

It also comes with great responsibility. You must make sure the data you return is correct, correctly formatted, serializable, etc.

## Using the `jsonable_encoder` in a `Response` { #using-the-jsonable-encoder-in-a-response }

Since **FastAPI** doesn't change the `Response` you return in any way, you must make sure you have prepared the response content.

For example, you can't put a Pydantic model in a `JSONResponse` without first converting it to a `dict` and converting all data types (like `datetime`, `UUID`, etc.) to JSON-compatible types.

For these cases, you can use the `jsonable_encoder` to convert your data before passing it to the response:

```python
from datetime import datetime

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel

class Item(BaseModel):
    title: str
    timestamp: datetime
    description: str | None = None

app = FastAPI()

@app.put("/items/{id}")
def update_item(id: str, item: Item):
    json_compatible_item_data = jsonable_encoder(item)
    return JSONResponse(content=json_compatible_item_data)
```

> **Note: Technical Details**
>
>
> You can also use `from starlette.responses import JSONResponse`.
>
> For convenience, **FastAPI** provides `fastapi.responses` as the same as `starlette.responses` for developers. But most of the available responses come directly from Starlette.

## Returning a Custom `Response` { #returning-a-custom-response }

The example above shows all the pieces needed, but it's not very useful, because you could have just returned the `item` directly, and **FastAPI** would by default put that `item` in a `JSONResponse` for you, and by default convert it to a `dict`, etc.

Now, let's see how you can return a custom response.

Suppose you want to return an [XML](https://en.wikipedia.org/wiki/XML) response.

You can put your XML content in a string, put it in a `Response`, and return it:

```python
from fastapi import FastAPI, Response

app = FastAPI()

@app.get("/legacy/")
def get_legacy_data():
    data = """<?xml version="1.0"?>
    <shampoo>
    <Header>
        Apply shampoo here.
    </Header>
    <Body>
        You'll have to use soap here.
    </Body>
    </shampoo>
    """
    return Response(content=data, media_type="application/xml")
```
## How a Response Model Works { #how-a-response-model-works }

When you declare a [Response Model - Return Type](https://fastapi.tiangolo.com/tutorial/response-model/) in a path operation, **FastAPI** will use it to serialize the data to JSON with Pydantic.

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list[str] = []

@app.post("/items/")
async def create_item(item: Item) -> Item:
    return item

@app.get("/items/")
async def read_items() -> list[Item]:
    return [
        Item(name="Portal Gun", price=42.0),
        Item(name="Plumbus", price=32.0),
    ]
```
Since this work is done on the Rust side, performance will be much better than doing it in regular Python with the `JSONResponse` class.

When using a `response_model` or return type, FastAPI won't use the `jsonable_encoder` to convert the data (that would be slower), nor will it use the `JSONResponse` class.

Instead, it will take the JSON bytes generated by Pydantic using that response model (or return type) and directly return a `Response` with the correct JSON media type (`application/json`).

## Notes { #notes }

When you return a `Response` directly, its data is not validated, not converted (serialized), and not automatically documented.

But you can still document the response by referring to [Additional Responses in OpenAPI](https://fastapi.tiangolo.com/advanced/additional-responses/).

In the following chapters you can learn how to use/declare these custom `Response`s while still keeping the automatic data conversion and documentation, etc.
