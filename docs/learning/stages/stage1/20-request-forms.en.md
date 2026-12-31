# Request Forms

Learning index: [Tutorial - User Guide 20-request-forms](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/request-forms/ (MIT license)

## Goals for this section

- Be able to explain the difference between form encoding and JSON encoding, and when each is appropriate.
- Be able to declare form fields with validation using `Annotated[..., Form()]`.
- Know what python-multipart does, and not get the client's sending method wrong.

When you need to receive form fields instead of JSON, you can use `Form`.

> **Note**
>
>
> To use forms, first install [`python-multipart`](https://github.com/Kludex/python-multipart).
>
> Add it to your project:
>
> ```console
> $ uv add python-multipart
> ```
>

## Import `Form` { #import-form }

Import `Form` from `fastapi`:

```python
from typing import Annotated

from fastapi import FastAPI, Form

app = FastAPI()

@app.post("/login/")
async def login(username: Annotated[str, Form()], password: Annotated[str, Form()]):
    return {"username": username}
```

## Define `Form` parameters { #define-form-parameters }

Create the form parameters the same way as `Body` or `Query`:

```python
from typing import Annotated

from fastapi import FastAPI, Form

app = FastAPI()

@app.post("/login/")
async def login(username: Annotated[str, Form()], password: Annotated[str, Form()]):
    return {"username": username}
```

For example, one of the ways to use the OAuth2 specification (called the "password flow") requires sending a `username` and `password` as form fields.

The <dfn title="specification">spec</dfn> requires that the fields are named exactly `username` and `password`, and sent as form fields, not JSON.

With `Form` you can declare the same configurations as with `Body` (and `Query`, `Path`, `Cookie`), including validation, examples, aliases (e.g. `username` as `user-name`), etc.

> **Note**
>
>
> `Form` is a class that inherits directly from `Body`.
>

> **Tip**
>
>
> To declare form bodies, you need to use `Form` explicitly, otherwise the parameters will be interpreted as query parameters or body (JSON) parameters.
>

## Boolean form fields { #boolean-form-fields }

Browsers omit unchecked checkboxes when submitting HTML forms. Declare a boolean form parameter with a default of `False` to receive `False` when the checkbox is unchecked:

```python
from typing import Annotated

from fastapi import FastAPI, Form

app = FastAPI()

@app.post("/preferences/")
async def update_preferences(subscribe: Annotated[bool, Form()] = False):
    return {"subscribe": subscribe}
```

A checked checkbox sends its value, which defaults to `"on"`. **FastAPI** parses `"on"` as `True`.

## About "form fields" { #about-form-fields }

The way HTML forms (`<form></form>`) send the data to the server normally uses a "special" encoding for that data, it's different from JSON.

**FastAPI** will make sure to read that data from the right place instead of JSON.

> **Warning: `Json` in form fields**
>
>
> A form field containing JSON is still form data. If you declare the field with Pydantic's `Json[Item]`, Pydantic parses the text in that field after **FastAPI** reads the form. A browser can submit that form from another origin without a CORS preflight.
>
> You rarely need Pydantic's `Json` in a form field, and we don't recommend using it here. If submitting the form changes data, consider how your application prevents cross-site request forgery (CSRF).
>

> **Note: Technical details**
>
>
> Form data is normally encoded using the "media type" `application/x-www-form-urlencoded`.
>
> But when the form includes files, it is encoded as `multipart/form-data`. You will read about handling files in the next chapter.
>
> You can use `Form(media_type="multipart/form-data")` to describe a multipart form in OpenAPI. When combining form parameters or models, you only need to set it on one parameter.
>
> If you want to read more about these encodings and form fields, head to the [<abbr title="Mozilla Developer Network">MDN</abbr> web docs for `POST`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/POST).
>

> **Warning**
>
>
> You can declare multiple `Form` parameters in a *path operation*, but you can't also declare `Body` fields that you expect to receive as JSON, as the body of the request will be encoded using `application/x-www-form-urlencoded` instead of `application/json`.
>
> This is not a limitation of **FastAPI**, it's part of the HTTP protocol.
>

## Recap { #recap }

Use `Form` to declare form data input parameters.

## Summary

In one sentence: **declare form fields with Form(); the encoding is urlencoded, not JSON**. OAuth2 login is a form, and on the client, data= and json= must not be mixed up.
