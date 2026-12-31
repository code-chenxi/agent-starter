# Custom Response

Learning index: [Advanced User Guide 05-custom-response](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/custom-response/ (MIT License)

## Goals for this section

- Be able to write a custom `Response` subclass
- Know the difference between `response_class` and `default_response_class`
- Check the ready-made response classes before building your own

By default, **FastAPI** returns JSON responses.

You can override it by returning a `Response` directly, as in [Return a Response Directly](https://fastapi.tiangolo.com/advanced/response-directly/).

But if you return a `Response` directly (or any of its subclasses, like `JSONResponse`), the returned data won't be converted automatically (even if you declared a `response_model`), nor will it be documented automatically (for example, in the generated OpenAPI, the specific "media type" in the HTTP header `Content-Type` won't be included).

You can also declare the `Response` to use (for example, any `Response` subclass) in the *path operation decorator* with the `response_class` parameter.

Whatever you return from your *path operation function* will be put in that `Response`.

> **Note: Note**
>
>
> If you use a response class with no media type, FastAPI will assume your response has no content, so it won't document the response format in the generated OpenAPI docs.

## JSON Responses { #json-responses }

By default FastAPI returns JSON responses.

If you declare a [response model](https://fastapi.tiangolo.com/tutorial/response-model/), FastAPI will use Pydantic to serialize the data to JSON.

If you don't declare a response model, FastAPI will use the `jsonable_encoder` explained in the [JSON Compatible Encoder](https://fastapi.tiangolo.com/tutorial/encoder/) and put the result in a `JSONResponse`.

If you declare a class with a JSON media type (`application/json`) in `response_class` (like `JSONResponse`), the data you return will be automatically converted (and filtered) using any Pydantic `response_model` you declared in the *path operation decorator*. But the data won't be serialized to JSON bytes by Pydantic; instead it will first be converted with the `jsonable_encoder` and passed to the `JSONResponse`, which will serialize it to bytes using Python's standard JSON library.

### JSON Performance { #json-performance }

In short, if you want maximum performance, use a [response model](https://fastapi.tiangolo.com/tutorial/response-model/) and don't declare a `response_class` in the *path operation decorator*.

```python
@app.post("/items/")
async def create_item(item: Item) -> Item:
    return item
```
## HTML Response { #html-response }

Use `HTMLResponse` to return an HTML response directly from **FastAPI**.

* Import `HTMLResponse`.
* Pass `HTMLResponse` as the `response_class` parameter of your *path operation*.

```python
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()

@app.get("/items/", response_class=HTMLResponse)
async def read_items():
    return """
    <html>
        <head>
            <title>Some HTML in here</title>
        </head>
        <body>
            <h1>Look ma! HTML!</h1>
        </body>
    </html>
    """
```

> **Note: Note**
>
>
> The `response_class` parameter will also be used to define the response's "media type".
>
> In this example, the `Content-Type` HTTP header will be set to `text/html`.
>
> And it will be documented that way in the OpenAPI docs.

### Return a `Response` { #return-a-response }

As you learned in [Return a Response Directly](https://fastapi.tiangolo.com/advanced/response-directly/), you can also override the response directly in a *path operation* by returning the response directly.

The same example as above, returning an `HTMLResponse`, could look like this:

```python
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()

@app.get("/items/")
async def read_items():
    html_content = """
    <html>
        <head>
            <title>Some HTML in here</title>
        </head>
        <body>
            <h1>Look ma! HTML!</h1>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content, status_code=200)
```

> **Warning: Warning**
>
>
> A `Response` returned directly from a *path operation function* won't be documented in OpenAPI (for example, `Content-Type` won't be documented), and won't be visible in the automatic interactive docs.

> **Note: Note**
>
>
> Of course, the actual `Content-Type` header, status code, etc., will come from the `Response` object you return.

### Document in OpenAPI and Override the `Response` { #document-in-openapi-and-override-response }

If you want to override the response inside the function, but also document the "media type" in OpenAPI, you can use the `response_class` parameter and return a `Response` object.

Then the `response_class` parameter will only be used to document the *path operation* in OpenAPI, and your `Response` will be used to return the response.

#### Return an `HTMLResponse` Directly { #return-an-htmlresponse-directly }

For example, like this:

```python
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()

def generate_html_response():
    html_content = """
    <html>
        <head>
            <title>Some HTML in here</title>
        </head>
        <body>
            <h1>Look ma! HTML!</h1>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content, status_code=200)

@app.get("/items/", response_class=HTMLResponse)
async def read_items():
    return generate_html_response()
```
In this example, the function `generate_html_response()` already generates and returns a `Response` object instead of returning HTML in a `str`.

By returning the result of calling the function `generate_html_response()`, you return a `Response` object that overrides **FastAPI**'s default behavior.

But if you also pass `HTMLResponse` in `response_class`, **FastAPI** will know how to document it as HTML with `text/html` in OpenAPI and the interactive docs:

![response_class=HTMLResponse shown as text/html in the docs](assets/05-custom-response-official-image01.png)

## Available Responses { #available-responses }

Here are some of the available responses.

Remember that you can use `Response` to return anything else, or even create a custom subclass.

> **Note: Technical Details**
>
>
> You can also use `from starlette.responses import HTMLResponse`.
>
> **FastAPI** provides `fastapi.responses` as the same as `starlette.responses` just for the convenience of developers. But most of the available responses come directly from Starlette.

### `Response` { #response }

All the other responses inherit from the main class `Response`.

You can return it directly.

The `Response` class accepts the following parameters:

* `content` - a `str` or `bytes`.
* `status_code` - an `int` HTTP status code.
* `headers` - a `dict` of strings.
* `media_type` - a `str` giving the media type, for example `"text/html"`.

FastAPI (actually Starlette) will automatically include a Content-Length header. It will also include a Content-Type header based on `media_type`, appending a charset for text types.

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
### `HTMLResponse` { #htmlresponse }

As described above, it takes text or bytes and returns an HTML response.

### `PlainTextResponse` { #plaintextresponse }

It takes text or bytes and returns a plain text response.

```python
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

app = FastAPI()

@app.get("/", response_class=PlainTextResponse)
async def main():
    return "Hello World"
```
### `JSONResponse` { #jsonresponse }

It takes data and returns an `application/json` encoded response.

As described above, this is the default response used in **FastAPI**.

> **Note: Technical Details**
>
>
> But if you declare a response model or return type, it will be used directly to serialize the data to JSON, and a response with the correct JSON media type will be returned directly, without using the `JSONResponse` class.
>
> This is the ideal way to get the best performance.

### `RedirectResponse` { #redirectresponse }

It returns an HTTP redirect. By default it uses the 307 status code (temporary redirect).

You can return a `RedirectResponse` directly:

```python
from fastapi import FastAPI
from fastapi.responses import RedirectResponse

app = FastAPI()

@app.get("/typer")
async def redirect_typer():
    return RedirectResponse("https://typer.tiangolo.com")
```
---

Or you can use it for the `response_class` parameter:

```python
from fastapi import FastAPI
from fastapi.responses import RedirectResponse

app = FastAPI()

@app.get("/fastapi", response_class=RedirectResponse)
async def redirect_fastapi():
    return "https://fastapi.tiangolo.com"
```
If you do that, you can return the URL directly in your *path operation* function.

In this case, the `RedirectResponse`'s default `status_code`, `307`, will be used.

---

You can also combine the `status_code` parameter with the `response_class` parameter:

```python
from fastapi import FastAPI
from fastapi.responses import RedirectResponse

app = FastAPI()

@app.get("/pydantic", response_class=RedirectResponse, status_code=302)
async def redirect_pydantic():
    return "https://docs.pydantic.dev/"
```
### `StreamingResponse` { #streamingresponse }

It takes an async generator or a normal generator/iterator (a function with `yield`) and streams the response body.

```python
import anyio
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()

async def fake_video_streamer():
    for i in range(10):
        yield b"some fake video bytes"
        await anyio.sleep(0)

@app.get("/")
async def main():
    return StreamingResponse(fake_video_streamer())
```

> **Note: Technical Details**
>
>
> An `async` task can only be cancelled when it reaches an `await`. If there is no `await`, the generator (the function with `yield`) can't be cancelled correctly and may keep running even if cancellation was requested.
>
> Since this small example doesn't need any `await` statement, we added `await anyio.sleep(0)` to give the event loop a chance to handle cancellation.
>
> This is even more important for large or infinite streams.

> **Tip: Tip**
>
>
> Instead of returning a `StreamingResponse` directly, it's recommended to follow the approach in [Stream Data](https://fastapi.tiangolo.com/advanced/stream-data/), which is more convenient and handles cancellation for you behind the scenes.
>
> If you are streaming JSON Lines, see the tutorial: [Stream JSON Lines](https://fastapi.tiangolo.com/tutorial/stream-json-lines/).

### `FileResponse` { #fileresponse }

It asynchronously streams a file as the response.

Compared with other response types, it takes a different set of parameters to instantiate:

* `path` - the file path of the file to stream.
* `headers` - any custom response headers, passed as a dict.
* `media_type` - a string giving the media type. If not set, the filename or path will be used to guess the media type.
* `filename` - if given, it will be included in the response's `Content-Disposition`.

The file response will include appropriate `Content-Length`, `Last-Modified`, and `ETag` response headers.

```python
from fastapi import FastAPI
from fastapi.responses import FileResponse

some_file_path = "large-video-file.mp4"
app = FastAPI()

@app.get("/")
async def main():
    return FileResponse(some_file_path)
```
You can also use the `response_class` parameter:

```python
from fastapi import FastAPI
from fastapi.responses import FileResponse

some_file_path = "large-video-file.mp4"
app = FastAPI()

@app.get("/", response_class=FileResponse)
async def main():
    return some_file_path
```
In this case, you can return the file path directly in your *path operation* function.

## Custom Response Class { #custom-response-class }

You can create your own custom response class, inheriting from `Response`, and use it.

For example, suppose you want to use [`orjson`](https://github.com/ijl/orjson) with some settings.

Suppose you want it to return indented, formatted JSON, so you want to use the orjson option `orjson.OPT_INDENT_2`.

You can create a `CustomORJSONResponse`. The main thing you need to do is implement a `Response.render(content)` method and return `bytes`:

```python
from typing import Any

import orjson
from fastapi import FastAPI, Response

app = FastAPI()

class CustomORJSONResponse(Response):
    media_type = "application/json"

    def render(self, content: Any) -> bytes:
        assert orjson is not None, "orjson must be installed"
        return orjson.dumps(content, option=orjson.OPT_INDENT_2)

@app.get("/", response_class=CustomORJSONResponse)
async def main():
    return {"message": "Hello World"}
```
Now, instead of returning:

```json
{"message": "Hello World"}
```

...this response will return:

```json
{
  "message": "Hello World"
}
```

Of course, you will probably find better ways to take advantage of this than formatting JSON. 😉

### `orjson` or Response Model { #orjson-or-response-model }

If you are after performance, using a [response model](https://fastapi.tiangolo.com/tutorial/response-model/) is often better than returning an `orjson` response.

When using a response model, FastAPI uses Pydantic to serialize the data directly to JSON, without intermediate steps like converting with the `jsonable_encoder` (which happens in other cases).

And under the hood, Pydantic uses the same Rust machinery as `orjson` to serialize JSON, so with a response model you already get the best performance.

## Default Response Class { #default-response-class }

When creating a **FastAPI** class instance or an `APIRouter`, you can specify the default response class to use.

The parameter to define it is `default_response_class`.

In the example below, **FastAPI** will use `HTMLResponse` by default in all *path operations*, instead of JSON.

```python
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(default_response_class=HTMLResponse)

@app.get("/items/")
async def read_items():
    return "<h1>Items</h1><p>This is a list of items.</p>"
```

> **Tip: Tip**
>
>
> You can still override `response_class` in a *path operation* as before.

## Additional Documentation { #additional-documentation }

You can also use `responses` to declare media types and many other details in OpenAPI: [Additional Responses in OpenAPI](https://fastapi.tiangolo.com/advanced/additional-responses/).
