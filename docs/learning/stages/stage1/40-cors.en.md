# CORS: Letting a Browser Frontend Call Your API

Learning index: [Tutorial - User Guide 40-cors](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/cors/ (MIT license)

## Goals for This Section

- Be able to explain the same-origin policy and preflight requests
- Be able to configure a `CORSMiddleware` allowlist
- Know why you can't use `*` when credentials are involved

[CORS or "Cross-Origin Resource Sharing"](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS) refers to the situation when a frontend running in a browser has JavaScript code that communicates with a backend, and the backend is in a different "origin" than the frontend.

## Origin { #origin }

Origin is the combination of protocol (`http`, `https`), domain (`myapp.com`, `localhost`, `localhost.tiangolo.com`), and port (`80`, `443`, `8080`).

So, all these are different origins:

* `http://localhost`
* `https://localhost`
* `http://localhost:8080`

Even though they are all in the `localhost`, they use different protocols or ports, so they are different "origins".

## Steps { #steps }

Let's say you have a frontend in your browser at `http://localhost:8080`, and its JavaScript is trying to communicate with a backend at `http://localhost` (because we didn't specify the port, the browser will assume the default port `80`).

Then, the browser will send an HTTP `OPTIONS` request to the backend at `:80`, and if the backend sends the appropriate headers authorizing the communication from this different origin (`http://localhost:8080`), then the browser will let the JavaScript in the frontend at `:8080` send its request to the backend at `:80`.

For this, the backend at `:80` must have a list of "allowed origins".

In this case, it must include `http://localhost:8080` for the frontend at `:8080` to work correctly.

## Wildcards { #wildcards }

It is also possible to declare the list as `"*"` (a "wildcard") to say that all are allowed.

But that will only allow certain types of communication, excluding everything that involves credentials: Cookies, Authorization headers like those used with Bearer tokens, etc.

So, for everything to work correctly, it's better to specify explicitly the allowed origins.

## Use `CORSMiddleware` { #use-corsmiddleware }

You can configure it in your **FastAPI** application using the `CORSMiddleware`.

* Import `CORSMiddleware`.
* Create a list of allowed origins (as strings).
* Add it as a "middleware" to your **FastAPI** application.

You can also specify if your backend allows:

* Credentials (Authorization headers, Cookies, etc).
* Specific HTTP methods (`POST`, `PUT`) or all of them with the wildcard `"*"`.
* Specific HTTP headers or all of them with the wildcard `"*"`.

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

origins = [
    "http://localhost.tiangolo.com",
    "https://localhost.tiangolo.com",
    "http://localhost",
    "http://localhost:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def main():
    return {"message": "Hello World"}
```
By default, this `CORSMiddleware` implementation uses quite restrictive default parameters, so you need to explicitly enable specific origins, methods, or headers for browsers to use them in a cross-origin context.

The following parameters are supported:

* `allow_origins` - A list of origins that should be permitted to make cross-origin requests. E.g. `['https://example.org', 'https://www.example.org']`. You can use `['*']` to allow any origin.
* `allow_origin_regex` - A regex string to match against origins that should be permitted to make cross-origin requests. E.g. `'https://.*\.example\.org'`.
* `allow_methods` - A list of HTTP methods that should be allowed for cross-origin requests. Defaults to `['GET']`. You can use `['*']` to allow all standard methods.
* `allow_headers` - A list of HTTP request headers that should be supported for cross-origin requests. Defaults to `[]`. You can use `['*']` to allow all headers. The `Accept`, `Accept-Language`, `Content-Language` and `Content-Type` headers are always allowed for [simple CORS requests](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS#simple_requests).
* `allow_credentials` - Indicate that cookies should be supported for cross-origin requests. Defaults to `False`.

    When `allow_credentials` is `True`, `allow_origins`, `allow_methods` and `allow_headers` cannot be set to `['*']`. They must be [specified explicitly](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS#credentialed_requests_and_wildcards).

* `expose_headers` - Indicate any response headers that should be made accessible to the browser. Defaults to `[]`.
* `max_age` - Sets a maximum time in seconds for browsers to cache CORS responses. Defaults to `600`.

The middleware responds to two particular types of HTTP requests...

### CORS Preflight Requests { #cors-preflight-requests }

These are any `OPTIONS` requests with `Origin` and `Access-Control-Request-Method` headers.

In this case the middleware will intercept the incoming request and respond with an appropriate CORS headers, and either a `200` or `400` response for informational purposes.

### Simple Requests { #simple-requests }

Any request with an `Origin` header. In this case the middleware will pass the request through as normal, but will include the appropriate CORS headers on the response.

## More Info { #more-info }

You can read more about <abbr title="Cross-Origin Resource Sharing">CORS</abbr> in the [Mozilla CORS documentation](https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS).

> **Note: Technical Details**
>
>
> You can also use `from starlette.middleware.cors import CORSMiddleware`.
>
> **FastAPI** provides several middlewares in `fastapi.middleware` for you, the developer. But most of the available middlewares come directly from Starlette.
>

## Summary

In one sentence: **CORS is the browser blocking and the server declaring what's allowed**. Write origins as an allowlist, don't use `*` with credentials, and preflight requests are answered automatically by the middleware.
