# Additional Status Codes

Learning index: [Advanced User Guide 03-additional-status-codes](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/additional-status-codes/ (MIT License)

## Goals for this section

- Be able to return a `JSONResponse` directly to give a status code other than the main one
- Be able to write an upsert that returns 200 on update and 201 on creation
- Know how to write status codes using the `status` constants
- Know that returning a `Response` directly does not go through model serialization
- Know that additional status codes are not included in OpenAPI by default

By default, **FastAPI** returns responses using `JSONResponse`, putting the content you return from your *path operation* inside that `JSONResponse`.

**FastAPI** will automatically use the default status code, or the one you set in your *path operation*.

## Additional Status Codes { #additional-status-codes_1 }

If you want to return a status code other than the main one, you can do it by returning a `Response` directly, like a `JSONResponse`, and setting the additional status code directly.

For example, suppose you want a *path operation* that can update an item, and when the update succeeds, return the HTTP status code 200 "OK".

But you also want it to accept new items. And when those items don't exist, it creates them automatically and returns the HTTP status code 201 "Created".

To implement it, import `JSONResponse`, return your content directly in it, and set `status_code` to the value you want.

```python
from typing import Annotated

from fastapi import Body, FastAPI, status
from fastapi.responses import JSONResponse

app = FastAPI()

items = {"foo": {"name": "Fighters", "size": 6}, "bar": {"name": "Tenders", "size": 3}}

@app.put("/items/{item_id}")
async def upsert_item(
    item_id: str,
    name: Annotated[str | None, Body()] = None,
    size: Annotated[int | None, Body()] = None,
):
    if item_id in items:
        item = items[item_id]
        item["name"] = name
        item["size"] = size
        return item
    else:
        item = {"name": name, "size": size}
        items[item_id] = item
        return JSONResponse(status_code=status.HTTP_201_CREATED, content=item)
```

> **Warning: Warning**
>
>
> When you return a `Response` object directly like in the example above, it is returned directly.
>
> It won't be serialized with models, etc.
>
> Make sure it contains the data you want, and that the returned value is valid JSON (if you are using a `JSONResponse`).

> **Note: Technical Details**
>
>
> You can also use `from starlette.responses import JSONResponse`.
>
> For convenience, **FastAPI** provides `fastapi.responses` as the same as `starlette.responses` for developers. But most of the available responses come directly from Starlette. The same goes for `status`.

## OpenAPI and API Docs { #openapi-and-api-docs }

If you return additional status codes and responses directly, they won't be included in the OpenAPI schema (the API docs), because FastAPI has no way of knowing in advance what you are going to return.

But you can use [Additional Responses](https://fastapi.tiangolo.com/advanced/additional-responses/) to document these in your code.
