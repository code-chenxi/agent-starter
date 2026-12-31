# Response Headers

Learning index: [Advanced User Guide 08-response-headers](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/response-headers/ (MIT License)

## Goals for this section

- Be able to set custom headers on the response using a `Response` parameter and return an object as usual
- Know that headers from the temporary `Response` are merged into the final response and `response_model` still filters
- Be able to return a `JSONResponse` with `headers` directly
- Know that for custom headers to be visible to browser clients, you need to configure CORS `expose_headers`

## Use a `Response` Parameter { #use-a-response-parameter }

You can declare a parameter of type `Response` in your *path operation function* (just as you can for cookies).

Then you can set headers in that *temporary* response object.

```python
from fastapi import FastAPI, Response

app = FastAPI()

@app.get("/headers-and-object/")
def get_headers(response: Response):
    response.headers["X-Cat-Dog"] = "alone in the world"
    return {"message": "Hello World"}
```
Then you can return whatever object you need as usual (for example, a `dict` or a database model).

If you declare a `response_model`, it will still be used to filter and convert the object you return.

**FastAPI** will use that *temporary* response to extract the headers (and also cookies and status code) and put them in the final response containing the value you returned, filtered by any `response_model`.

You can also declare a `Response` parameter in a dependency and set headers (and cookies) in it.

## Return a `Response` Directly { #return-a-response-directly }

You can also add headers when returning a `Response` directly.

Create the response as described in [Return a Response Directly](https://fastapi.tiangolo.com/advanced/response-directly/) and pass the headers as an additional parameter:

```python
from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI()

@app.get("/headers/")
def get_headers():
    content = {"message": "Hello World"}
    headers = {"X-Cat-Dog": "alone in the world", "Content-Language": "en-US"}
    return JSONResponse(content=content, headers=headers)
```

> **Note: Technical Details**
>
>
> You can also use `from starlette.responses import Response` or `from starlette.responses import JSONResponse`.
>
> **FastAPI** provides `fastapi.responses` as the same as `starlette.responses`, just for your (the developer's) convenience. However, most of the available responses come directly from Starlette.
>
> Since `Response` is often used to set headers and cookies, **FastAPI** also provides it in `fastapi.Response`.

## Custom Headers { #custom-headers }

Note that you can add custom proprietary headers by [using the `X-` prefix](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers).

But if you have custom headers and want clients in the browser to be able to see them, you need to add them to your CORS configuration (read more in [CORS (Cross-Origin Resource Sharing)](https://fastapi.tiangolo.com/tutorial/cors/)), using the `expose_headers` parameter documented in [Starlette's CORS documentation](https://starlette.dev/middleware/#corsmiddleware).
