# Advanced Middleware

Learning index: [Advanced User Guide 16-middleware](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/middleware/ (MIT License)

## Goals for this section

- Be able to add any ASGI middleware with `app.add_middleware`
- Know that the middleware class is the first parameter and the remaining parameters are passed to the middleware
- Be able to use `HTTPSRedirectMiddleware` to enforce https/wss
- Be able to use `TrustedHostMiddleware` to validate the `Host` header and prevent Host header attacks
- Be able to use `GZipMiddleware` and tune `minimum_size` and `compresslevel`

The user guide introduced how to add [custom middleware](https://fastapi.tiangolo.com/tutorial/middleware/) to an application.

And how to [handle CORS with `CORSMiddleware`](https://fastapi.tiangolo.com/tutorial/cors/).

This chapter covers how to use other middleware.

## Adding ASGI Middlewares { #adding-asgi-middlewares }

Because **FastAPI** is based on Starlette and implements the <abbr title="Asynchronous Server Gateway Interface">ASGI</abbr> specification, you can use any ASGI middleware.

The middleware doesn't have to be made specifically for FastAPI or Starlette, as long as it follows the ASGI specification.

In short, an ASGI middleware is a class that takes an ASGI app as its first parameter.

So, the documentation for some third-party ASGI middleware recommends using the middleware like this:

```Python
from unicorn import UnicornMiddleware

app = SomeASGIApp()

new_app = UnicornMiddleware(app, some_config="rainbow")
```

But FastAPI (actually Starlette) provides a simpler way that lets the internal middleware handle server errors while still letting custom exception handlers work correctly.

For this, use `app.add_middleware()` (as in the CORS example).

```Python
from fastapi import FastAPI
from unicorn import UnicornMiddleware

app = FastAPI()

app.add_middleware(UnicornMiddleware, some_config="rainbow")
```

The first parameter of `app.add_middleware()` is the middleware class, and the other parameters are the parameters to pass to the middleware.

## Integrated Middlewares { #integrated-middlewares }

**FastAPI** provides some middleware for common use cases; below is how to use them.

> **Note: Technical Details**
>
>
> In the following examples you can also use `from starlette.middleware.something import SomethingMiddleware`.
>
> The middleware **FastAPI** provides in `fastapi.middleware` is just for the convenience of developers, but most of the available middleware inherits directly from Starlette.

## `HTTPSRedirectMiddleware` { #httpsredirectmiddleware }

Enforces that all incoming requests must be `https` or `wss`.

Any request to `http` or `ws` will be redirected to the secure scheme.

```python
from fastapi import FastAPI
from fastapi.middleware.httpsredirect import HTTPSRedirectMiddleware

app = FastAPI()

app.add_middleware(HTTPSRedirectMiddleware)

@app.get("/")
async def main():
    return {"message": "Hello World"}
```
## `TrustedHostMiddleware` { #trustedhostmiddleware }

Enforces that all incoming requests must have a correctly set `Host` header, to prevent HTTP Host header attacks.

```python
from fastapi import FastAPI
from fastapi.middleware.trustedhost import TrustedHostMiddleware

app = FastAPI()

app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["example.com", "*.example.com"]
)

@app.get("/")
async def main():
    return {"message": "Hello World"}
```
It supports the following parameters:

* `allowed_hosts` - a list of allowed domain names (hostnames). Wildcard domains like `*.example.com` can match subdomains. To allow any hostname, use `allowed_hosts=["*"]` or omit this middleware.
* `www_redirect` - if set to `True`, requests to the non-www version of an allowed host will be redirected to its www version. Defaults to `True`.

If an incoming request doesn't pass validation, a `400` response is sent.

## `GZipMiddleware` { #gzipmiddleware }

Handles GZip responses for requests that include `"gzip"` in the `Accept-Encoding` header.

The middleware will handle both standard responses and streaming responses.

```python
from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware

app = FastAPI()

app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=5)

@app.get("/")
async def main():
    return "somebigcontent"
```
It supports the following parameters:

* `minimum_size` - responses smaller than this minimum number of bytes won't use GZip. The default is `500`.
* `compresslevel` - the level used for GZip compression, an integer from 1 to 9. Defaults to `9`. Lower values compress faster but produce larger files, higher values compress slower but produce smaller files.

## Other Middlewares { #other-middlewares }

There are many other ASGI middlewares.

For example:

* [Uvicorn's `ProxyHeadersMiddleware`](https://github.com/Kludex/uvicorn/blob/main/uvicorn/middleware/proxy_headers.py)
* [MessagePack](https://github.com/florimondmanca/msgpack-asgi)

For other available middleware, see [Starlette's middleware documentation](https://starlette.dev/middleware/) and the [ASGI Awesome list](https://github.com/florimondmanca/awesome-asgi).
