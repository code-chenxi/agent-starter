# Response Cookies

Learning index: [Advanced User Guide 07-response-cookies](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/response-cookies/ (MIT License)

## Goals for this section

- Be able to set a cookie with `set_cookie` on a `Response` parameter and return an object as usual
- Know that cookies from the temporary `Response` are merged into the final response and `response_model` still filters
- Be able to declare a `Response` parameter in a dependency to set cookies
- Be able to return a `JSONResponse` with cookies directly and take responsibility for the data being correct

## Use a `Response` Parameter { #use-a-response-parameter }

You can declare a parameter of type `Response` in your *path operation function*.

Then you can set cookies in that *temporary* response object.

```python
from fastapi import FastAPI, Response

app = FastAPI()

@app.post("/cookie-and-object/")
def create_cookie(response: Response):
    response.set_cookie(key="fakesession", value="fake-cookie-session-value")
    return {"message": "Come to the dark side, we have cookies"}
```
Then you can return whatever object you need as usual (a `dict`, a database model, etc.).

If you declare a `response_model`, it will still be used to filter and convert the object you return.

**FastAPI** will use that *temporary* response to extract the cookies (and headers and status code) and put them in the final response; the final response contains the value you returned, filtered by any `response_model`.

You can also declare a `Response` parameter in a dependency and set cookies (and headers) in it.

## Return a `Response` Directly { #return-a-response-directly }

When returning a `Response` directly in your code, you can also create cookies.

To do this, you can create a response as described in [Return a Response Directly](https://fastapi.tiangolo.com/advanced/response-directly/).

Then set the cookie in it and return it:

```python
from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI()

@app.post("/cookie/")
def create_cookie():
    content = {"message": "Come to the dark side, we have cookies"}
    response = JSONResponse(content=content)
    response.set_cookie(key="fakesession", value="fake-cookie-session-value")
    return response
```

> **Tip: Tip**
>
>
> Remember that if you return the response directly, instead of using a `Response` parameter, FastAPI will return it directly.
>
> So you must make sure your data types are correct. For example, if you return a `JSONResponse`, the data needs to be JSON-compatible.
>
> And also make sure you are not sending data that should have been filtered by the `response_model`.

### More Info { #more-info }

> **Note: Technical Details**
>
>
> You can also use `from starlette.responses import Response` or `from starlette.responses import JSONResponse`.
>
> **FastAPI** provides `fastapi.responses` as the same as `starlette.responses` for the convenience of developers. But most of the available responses come directly from Starlette.
>
> Since `Response` is often used to set headers and cookies, **FastAPI** also provides it in `fastapi.Response`.

To see all the available parameters and options, check the [Starlette documentation](https://starlette.dev/responses/#set-cookie).
