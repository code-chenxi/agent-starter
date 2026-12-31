# Use the Request Object Directly

Learning index: [Advanced User Guide 14-using-request-directly](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/using-request-directly/ (MIT License)

## Goals for this section

- Be able to declare a `Request` parameter to access the request object directly
- Be able to get the client address with `request.client.host`
- Know that data taken directly from the `Request` is not validated, converted, or documented
- Know that other normally declared parameters can still be validated, converted, and included in the docs

So far, we have declared the various components of the request with many types.

And extracted data from:

* Path parameters
* Headers
* Cookies
* Etc.

**FastAPI** uses this to validate the data, convert the data, and automatically generate the API docs.

But sometimes, we also need to access the `Request` object directly.

## Details About the `Request` Object { #details-about-the-request-object }

In fact, **FastAPI** is based on **Starlette** underneath, and **FastAPI** is just providing some tools on top of **Starlette**, so you can use Starlette's [`Request`](https://starlette.dev/requests/) object directly.

But when you extract data directly from the `Request` object (for example, reading the request body), that data won't be validated, converted, or documented (using OpenAPI, for the automatic API user interface) by **FastAPI**.

However, other normally declared parameters can still be validated, converted, and annotated (with a Pydantic model request body, etc.).

But in some specific cases, you still need to extract the `Request` object.

## Use the `Request` Object Directly { #use-the-request-object-directly }

Suppose you want to get the client IP address/host in a *path operation function*.

In that case, you need to access the request directly.

```python
from fastapi import FastAPI, Request

app = FastAPI()

@app.get("/items/{item_id}")
def read_root(item_id: str, request: Request):
    client_host = request.client.host
    return {"client_host": client_host, "item_id": item_id}
```
Declare the type of a parameter in your *path operation function* as `Request`, and **FastAPI** will pass the `Request` into that parameter.

> **Tip: Tip**
>
>
> Note that in this example, in addition to declaring the request parameter, we also declared a path parameter.
>
> So the path parameter can be extracted, validated, and converted to the specified type, and also annotated with OpenAPI.
>
> Likewise, you can declare other parameters normally, and also extract the `Request`.

## `Request` Documentation { #request-documentation }

You can read more details in the [`Request` object on Starlette's official documentation site](https://starlette.dev/requests/).

> **Note: Technical Details**
>
>
> You can also use `from starlette.requests import Request`.
>
> **FastAPI** provides it directly just for the convenience of developers, but it comes directly from Starlette.
