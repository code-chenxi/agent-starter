# JSON Compatible Encoder - `jsonable_encoder`

Learning index: [Tutorial - User Guide 26-encoder](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/encoder/ (MIT license)

## Goals for This Section

- Be able to explain that Pydantic models, `datetime`, etc. cannot be stored directly in a store that only accepts JSON-compatible data.
- Be able to use `jsonable_encoder` to turn a model into a `dict` and a `datetime` into an ISO-format string.
- Know that the result of the conversion is a JSON-compatible Python structure that can then be serialized with `json.dumps`.
- Know that the framework also uses it internally to convert data, and that you need to call it yourself when storing data manually.

In some cases, you might need to convert a data type (like a Pydantic model) to something compatible with JSON (like a `dict`, `list`, etc).

For example, if you need to store it in a database.

For that, **FastAPI** provides a `jsonable_encoder()` function.

## Using the `jsonable_encoder` { #using-the-jsonable-encoder }

Let's imagine that you have a database `fake_db` that only receives JSON-compatible data.

For example, it doesn't receive `datetime` objects, because those are not compatible with JSON.

So, a `datetime` object has to be converted to a `str` containing the data in [ISO format](https://en.wikipedia.org/wiki/ISO_8601).

Similarly, this database won't receive a Pydantic model (an object with attributes), only a `dict`.

For those cases, you can use the `jsonable_encoder`.

It receives an object, like a Pydantic model, and returns a JSON-compatible version:

```python
from datetime import datetime

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

fake_db = {}

class Item(BaseModel):
    title: str
    timestamp: datetime
    description: str | None = None

app = FastAPI()

@app.put("/items/{id}")
def update_item(id: str, item: Item):
    json_compatible_item_data = jsonable_encoder(item)
    fake_db[id] = json_compatible_item_data
```
In this example, it would convert the Pydantic model to a `dict`, and the `datetime` to a `str`.

The result of calling it can then be encoded with the Python standard [`json.dumps()`](https://docs.python.org/3/library/json.html#json.dumps).

Note that the result is not a big `str` containing the data in JSON format (as a string). The result is a Python standard data structure (e.g. a `dict`) with values and sub-values that are all compatible with JSON.

> **Note: Note**
>
>
> `jsonable_encoder` is actually used internally by **FastAPI** to convert data. But it is useful in many other scenarios too.
>

## Summary

In one sentence: **`jsonable_encoder` turns any object into a JSON-compatible structure**. The framework does it automatically for responses; you only need it when storing data manually.
