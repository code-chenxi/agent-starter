# Handling Errors ⭐

Learning index: [Tutorial - User Guide 24-handling-errors](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/handling-errors/ (MIT license)

## Goals for this section

- Be able to raise an error with `detail` and `headers` using `HTTPException`
- Be able to handle domain exceptions uniformly with a custom exception handler
- Be able to override the default handlers for `RequestValidationError` and `HTTPException`
- Know that you can reuse FastAPI's default exception handlers

There are situations in which you need to notify an error to a client using your API.

This client could be a browser with a frontend, someone else's code, an IoT device, etc.

You could need to tell the client that:

* The client doesn't have enough privileges for that operation.
* The client doesn't have access to that resource.
* The item the client was trying to access doesn't exist.
* etc.

In these cases, you would normally return an **HTTP status code** in the range of **400** (from 400 to 499).

This is similar to the 200 HTTP status codes (from 200 to 299). Those "200" codes indicate that somehow there was a "success" in the request.

And the status codes in the 400 range mean that there was an error from the client.

You probably know the famous **"404 Not Found"** error. And the jokes about it.

## Use `HTTPException` { #use-httpexception }

To return HTTP responses with errors to the client you use `HTTPException`.

### Import `HTTPException` { #import-httpexception }

```python
from fastapi import FastAPI, HTTPException

app = FastAPI()

items = {"foo": "The Foo Wrestlers"}

@app.get("/items/{item_id}")
async def read_item(item_id: str):
    if item_id not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"item": items[item_id]}
```

### Raise an `HTTPException` in your code { #raise-an-httpexception-in-your-code }

`HTTPException` is a normal Python exception with additional data relevant for APIs.

Because it's a Python exception, you don't `return` it, you `raise` it.

This also means that if you raise an `HTTPException` from inside of a utility function that you call in your *path operation function*, the rest of the code in the *path operation function* won't be executed, the request will terminate right away and will send the HTTP error from the `HTTPException` to the client.

Later in the chapters about dependencies and security you will see more clearly the utility of `raise`-ing exceptions instead of `return`-ing values.

In this example, when the client requests an `item` with an `ID` that doesn't exist, you raise an exception with a status code of `404`:

```python
from fastapi import FastAPI, HTTPException

app = FastAPI()

items = {"foo": "The Foo Wrestlers"}

@app.get("/items/{item_id}")
async def read_item(item_id: str):
    if item_id not in items:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"item": items[item_id]}
```

### The resulting response { #the-resulting-response }

When the client requests `http://example.com/items/foo` (the `item_id` is `"foo"`), the client will receive an HTTP status code of 200, and JSON like:

```JSON
{
  "item": "The Foo Wrestlers"
}
```

But if the client requests `http://example.com/items/bar` (a non-existing `item_id` `"bar"`), the client will receive an HTTP status code of 404 ("Not Found" error) and JSON like:

```JSON
{
  "detail": "Item not found"
}
```

> **Tip**
>
>
> When you raise an `HTTPException`, you can pass any value that can be converted to JSON in the parameter `detail`, not only `str`.
>
> You can pass a `dict`, a `list`, etc.
>
> They will be handled automatically by **FastAPI** and converted to JSON.
>

## Add custom headers { #add-custom-headers }

There are some scenarios where you might want to add custom headers to an HTTP error. For example, it's useful for some types of security.

You probably wouldn't use it in your code directly in many cases.

But if you need it in some advanced scenario, you can add custom headers:

```python
from fastapi import FastAPI, HTTPException

app = FastAPI()

items = {"foo": "The Foo Wrestlers"}

@app.get("/items-header/{item_id}")
async def read_item_header(item_id: str):
    if item_id not in items:
        raise HTTPException(
            status_code=404,
            detail="Item not found",
            headers={"X-Error": "There goes my error"},
        )
    return {"item": items[item_id]}
```

## Install custom exception handlers { #install-custom-exception-handlers }

You can add custom exception handlers with [the same exception handling tools from Starlette](https://starlette.dev/exceptions/).

Let's say you have a custom exception `UnicornException` that you (or a library you use) might `raise`.

And you want to handle this exception globally with FastAPI.

You can add a custom exception handler with `@app.exception_handler()`:

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

class UnicornException(Exception):
    def __init__(self, name: str):
        self.name = name

app = FastAPI()

@app.exception_handler(UnicornException)
async def unicorn_exception_handler(request: Request, exc: UnicornException):
    return JSONResponse(
        status_code=418,
        content={"message": f"Oops! {exc.name} did something. There goes a rainbow..."},
    )

@app.get("/unicorns/{name}")
async def read_unicorn(name: str):
    if name == "yolo":
        raise UnicornException(name=name)
    return {"unicorn_name": name}
```

Here, when you request `/unicorns/yolo`, the path operation will raise the `UnicornException`.

But the exception will be handled by the `unicorn_exception_handler`.

You will receive a nice error, with HTTP status code `418`, and JSON content:

```JSON
{"message": "Oops! yolo did something. There goes a rainbow..."}
```

> **Note: Technical Details**
>
>
> You could also use `from starlette.requests import Request` and `from starlette.responses import JSONResponse`.
>
> **FastAPI** provides the same `starlette.responses` as `fastapi.responses` just as a convenience for you, the developer. But most of the available responses come directly from Starlette. The same for `Request`.
>

## Override the default exception handlers { #override-the-default-exception-handlers }

**FastAPI** has some default exception handlers.

These handlers are in charge of returning the default JSON responses when you raise an `HTTPException` or when the request has invalid data.

You can override these handlers with your own.

### Override request validation exceptions { #override-request-validation-exceptions }

When the request contains invalid data, **FastAPI** internally raises a `RequestValidationError`.

It also has a default exception handler for it.

To override it, import the `RequestValidationError` and decorate your exception handler with `@app.exception_handler(RequestValidationError)`.

The exception handler will receive the `Request` and the exception.

```python
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    return PlainTextResponse(str(exc.detail), status_code=exc.status_code)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    message = "Validation errors:"
    for error in exc.errors():
        message += f"\nField: {error['loc']}, Error: {error['msg']}"
    return PlainTextResponse(message, status_code=400)

@app.get("/items/{item_id}")
async def read_item(item_id: int):
    if item_id == 3:
        raise HTTPException(status_code=418, detail="Nope! I don't like 3.")
    return {"item_id": item_id}
```

Now, if you go to `/items/foo`, instead of the default JSON error you would get:

```JSON
{
    "detail": [
        {
            "loc": [
                "path",
                "item_id"
            ],
            "msg": "value is not a valid integer",
            "type": "type_error.integer"
        }
    ]
}
```

you will get a text like:

```
Validation errors:
Field: ('path', 'item_id'), Error: Input should be a valid integer, unable to parse string as an integer
```

### Override the `HTTPException` error handler { #override-the-httpexception-error-handler }

Similarly, you can override the handler for `HTTPException`.

For example, to return a plain text response for those errors, instead of JSON:

```python
from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    return PlainTextResponse(str(exc.detail), status_code=exc.status_code)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    message = "Validation errors:"
    for error in exc.errors():
        message += f"\nField: {error['loc']}, Error: {error['msg']}"
    return PlainTextResponse(message, status_code=400)

@app.get("/items/{item_id}")
async def read_item(item_id: int):
    if item_id == 3:
        raise HTTPException(status_code=418, detail="Nope! I don't like 3.")
    return {"item_id": item_id}
```

> **Note: Technical Details**
>
>
> You could also use `from starlette.responses import PlainTextResponse`.
>
> **FastAPI** provides the same `starlette.responses` as `fastapi.responses` just as a convenience for you, the developer. But most of the available responses come directly from Starlette.
>

> **Warning**
>
>
> Note that `RequestValidationError` contains information about the file name and line number where the validation error occurred, and you can log it when needed to provide that information.
>
> But that also means that if you just convert it directly to a string and return it, you might leak some details about your system. So, the code here extracts and shows each error separately.
>

### Use the `RequestValidationError` body { #use-the-requestvalidationerror-body }

The `RequestValidationError` contains the `body` it received with invalid data.

When developing, you could use it to log that body, debug errors, or return it to the user, etc.

```python
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI()

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=jsonable_encoder({"detail": exc.errors(), "body": exc.body}),
    )

class Item(BaseModel):
    title: str
    size: int

@app.post("/items/")
async def create_item(item: Item):
    return item
```

Now try sending an invalid `item`, for example:

```JSON
{
  "title": "towel",
  "size": "XL"
}
```

the response you receive will tell you that the data is invalid and will include the received body:

```JSON hl_lines="12-15"
{
  "detail": [
    {
      "loc": [
        "body",
        "size"
      ],
      "msg": "value is not a valid integer",
      "type": "type_error.integer"
    }
  ],
  "body": {
    "title": "towel",
    "size": "XL"
  }
}
```

#### FastAPI's `HTTPException` vs Starlette's `HTTPException` { #fastapis-httpexception-vs-starlettes-httpexception }

**FastAPI** also provides its own `HTTPException`.

**FastAPI**'s `HTTPException` error class inherits from Starlette's `HTTPException` error class.

The only difference between them is that **FastAPI**'s `HTTPException` accepts any data that can be converted to JSON in the `detail` field, while Starlette's `HTTPException` only accepts strings.

So, you can keep raising **FastAPI**'s `HTTPException` in your code as usual.

But when you register an exception handler, you should register it for Starlette's `HTTPException`.

This way, when Starlette's internal code, extensions, or plugins raise Starlette's `HTTPException`, your handler will catch and handle it.

In this example, to use both `HTTPException`s in the same code, Starlette's exception is renamed to `StarletteHTTPException`:

```Python
from starlette.exceptions import HTTPException as StarletteHTTPException
```

### Reuse **FastAPI**'s exception handlers { #reuse-fastapis-exception-handlers }

If you want to use the exception while still using **FastAPI**'s same default exception handlers, you can import and reuse the default handlers from `fastapi.exception_handlers`:

```python
from fastapi import FastAPI, HTTPException
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI()

@app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(request, exc):
    print(f"OMG! An HTTP error!: {repr(exc)}")
    return await http_exception_handler(request, exc)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    print(f"OMG! The client sent invalid data!: {exc}")
    return await request_validation_exception_handler(request, exc)

@app.get("/items/{item_id}")
async def read_item(item_id: int):
    if item_id == 3:
        raise HTTPException(status_code=418, detail="Nope! I don't like 3.")
    return {"item_id": item_id}
```

Although this example just prints the error with a very exaggerated message, it's enough to show that you can use the exception and then reuse the default exception handler directly.

## Summary

In one sentence: **raise HTTPException(status_code, detail) for business errors**. Validation errors (422) are provided automatically by the framework, and custom exceptions use exception_handler.
