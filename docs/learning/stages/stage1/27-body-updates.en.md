# Body - Updates with PUT/PATCH

Learning index: [Tutorial - User Guide 27-body-updates](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/body-updates/ (MIT license)

## Goals for This Section

- Be able to explain the difference between PUT full replacement and PATCH partial updates, and that fields not sent with PUT take the model's default values.
- Be able to receive a PATCH with an all-optional model, sending only the fields to update.
- Be able to use `model_dump(exclude_unset=True)` to get only the fields actually sent, avoiding defaults overwriting stored data.
- Be able to use `model_copy(update=...)` to merge updates, and `jsonable_encoder` to convert to a storable form.

## Update Replacing with `PUT` { #update-replacing-with-put }

To update an item you can use the [HTTP `PUT`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/PUT) operation.

You can use the `jsonable_encoder` to convert the input data to data that can be stored as JSON (e.g. with a NoSQL database). For example, converting a `datetime` to a `str`.

```python
from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str | None = None
    description: str | None = None
    price: float | None = None
    tax: float = 10.5
    tags: list[str] = []

items = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The bartenders", "price": 62, "tax": 20.2},
    "baz": {"name": "Baz", "description": None, "price": 50.2, "tax": 10.5, "tags": []},
}

@app.get("/items/{item_id}", response_model=Item)
async def read_item(item_id: str):
    return items[item_id]

@app.put("/items/{item_id}", response_model=Item)
async def update_item(item_id: str, item: Item):
    update_item_encoded = jsonable_encoder(item)
    items[item_id] = update_item_encoded
    return update_item_encoded
```
`PUT` is used to receive data that should replace the existing data.

### Warning about Replacing { #warning-about-replacing }

If you update the item `bar` with a `PUT` with this body:

```Python
{
    "name": "Barz",
    "price": 3,
    "description": None,
}
```
As it doesn't include the previously stored attribute `"tax": 20.2`, the input model will have the default value of `"tax": 10.5`.

And the data saved would have that "new" `tax` value of `10.5`.

## Partial Updates with `PATCH` { #partial-updates-with-patch }

You can also use the [HTTP `PATCH`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/PATCH) operation to *partially* update data.

This means that you can send only the data that you want to update, leaving the rest intact.

> **Note: Note**
>
>
> `PATCH` is less known and used than `PUT`.
>
> And many teams actually just use `PUT` even for partial updates.
>
> You are **free** to use them as you wish, **FastAPI** doesn't impose any restrictions.
>
> But this guide will show you more or less the intended usage.
>

### Using Pydantic's `exclude_unset` Parameter { #using-pydantics-exclude-unset-parameter }

If you want to receive partial updates, it's very useful to use the `exclude_unset` parameter in Pydantic models' `.model_dump()`.

Like `item.model_dump(exclude_unset=True)`.

That generates a `dict` with only the data that was explicitly set when creating the `item` model, excluding default values.

Then you can use it to generate a `dict` with only the data set (sent in the request), omitting default values:

```python
from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str | None = None
    description: str | None = None
    price: float | None = None
    tax: float = 10.5
    tags: list[str] = []

items = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The bartenders", "price": 62, "tax": 20.2},
    "baz": {"name": "Baz", "description": None, "price": 50.2, "tax": 10.5, "tags": []},
}

@app.get("/items/{item_id}", response_model=Item)
async def read_item(item_id: str):
    return items[item_id]

@app.patch("/items/{item_id}")
async def update_item(item_id: str, item: Item) -> Item:
    stored_item_data = items[item_id]
    stored_item_model = Item(**stored_item_data)
    update_data = item.model_dump(exclude_unset=True)
    updated_item = stored_item_model.model_copy(update=update_data)
    items[item_id] = jsonable_encoder(updated_item)
    return updated_item
```
### Using Pydantic's `update` Parameter { #using-pydantics-update-parameter }

Then you can use `.model_copy()` to create a copy of the stored model, passing the `update` parameter with a `dict` containing the data to update.

Like `stored_item_model.model_copy(update=update_data)`:

```python
from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str | None = None
    description: str | None = None
    price: float | None = None
    tax: float = 10.5
    tags: list[str] = []

items = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The bartenders", "price": 62, "tax": 20.2},
    "baz": {"name": "Baz", "description": None, "price": 50.2, "tax": 10.5, "tags": []},
}

@app.get("/items/{item_id}", response_model=Item)
async def read_item(item_id: str):
    return items[item_id]

@app.patch("/items/{item_id}")
async def update_item(item_id: str, item: Item) -> Item:
    stored_item_data = items[item_id]
    stored_item_model = Item(**stored_item_data)
    update_data = item.model_dump(exclude_unset=True)
    updated_item = stored_item_model.model_copy(update=update_data)
    items[item_id] = jsonable_encoder(updated_item)
    return updated_item
```
### Partial Updates Recap { #partial-updates-recap }

In summary, to apply partial updates you should:

* (Optionally) Use `PATCH` instead of `PUT`.
* Retrieve the stored data.
* Put that data in a Pydantic model.
* Generate a `dict` without default values from the input model (using `exclude_unset`).
    * This way you can update only the values actually set by the user, instead of overriding values already stored with default values in your model.
* Create a copy of the stored model, updating its attributes with the received partial updates (using the `update` parameter).
* Convert the copied model to a form that can be stored in the DB (e.g. using the `jsonable_encoder`).
    * This is comparable to using the model's `.model_dump()` again, but it makes sure (and converts) the values to data types that can be converted to JSON, for example, `datetime` to `str`.
* Save the data to your DB.
* Return the updated model.

```python
from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str | None = None
    description: str | None = None
    price: float | None = None
    tax: float = 10.5
    tags: list[str] = []

items = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The bartenders", "price": 62, "tax": 20.2},
    "baz": {"name": "Baz", "description": None, "price": 50.2, "tax": 10.5, "tags": []},
}

@app.get("/items/{item_id}", response_model=Item)
async def read_item(item_id: str):
    return items[item_id]

@app.patch("/items/{item_id}")
async def update_item(item_id: str, item: Item) -> Item:
    stored_item_data = items[item_id]
    stored_item_model = Item(**stored_item_data)
    update_data = item.model_dump(exclude_unset=True)
    updated_item = stored_item_model.model_copy(update=update_data)
    items[item_id] = jsonable_encoder(updated_item)
    return updated_item
```
> **Tip: Tip**
>
>
> You can actually use this same trick with HTTP `PUT`.
>
> But the example here uses `PATCH` because that's what it was designed for.
>

> **Note: Note**
>
>
> Note that the input model will still be validated.
>
> So if you want to receive partial updates that can omit all the attributes, you need to have a model with all the attributes marked as optional (with default values or `None`).
>
> To differentiate between models for **updates** (all optional) and for **creation** (required attributes), you can get some ideas from [Extra Models](https://fastapi.tiangolo.com/tutorial/extra-models/).
>

## Summary

In one sentence: **PUT is full, PATCH is partial; PATCH relies on `exclude_unset` to update only the fields sent**. All fields of the PATCH model are optional.
