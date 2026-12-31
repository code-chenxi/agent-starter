# Cookie Parameter Models

Learning index: [Tutorial - User Guide 15-cookie-param-models](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/cookie-param-models/ (MIT license)

## Goals for this section

- Be able to define and inject a Cookie parameter model
- Be able to use `extra='forbid'` to forbid extra cookies
- Be able to combine multiple Cookie models with individual Cookie parameters
- Be able to declare an optional Cookie parameter model

If you have a group of **cookies** that are related, you can create a **Pydantic model** to declare them. 🍪

This would allow you to **re-use the model** in **multiple places** and also to declare validations and metadata for all the parameters at once. 😎

> **Note**
>
>
> FastAPI supports this feature since version `0.115.0`. 🤓
>

> **Tip**
>
>
> The same technique applies to `Query`, `Cookie` and `Header`. 😎
>

## Cookies with a Pydantic model { #cookies-with-a-pydantic-model }

Declare the **cookie** parameters you need in a **Pydantic model**, and then declare the parameter as `Cookie`:

```python
from typing import Annotated

from fastapi import Cookie, FastAPI
from pydantic import BaseModel

app = FastAPI()

class Cookies(BaseModel):
    session_id: str
    fatebook_tracker: str | None = None
    googall_tracker: str | None = None

@app.get("/items/")
async def read_items(cookies: Annotated[Cookies, Cookie()]):
    return cookies
```

**FastAPI** will **extract** the data for **each field** from the **cookies** received in the request and give you the Pydantic model you defined.

## Check the docs { #check-the-docs }

You can check the cookies defined in the docs UI at `/docs`:

![Swagger UI: the expanded fields of a Cookie parameter model](assets/15-cookie-param-models-official-image01.png)

> **Note**
>
>
> Keep in mind that **browsers** handle cookies in a special way and behind the scenes, and they **don't** easily allow **JavaScript** to access them.
>
> If you go to the **API docs UI** at `/docs`, you will see the **documentation** for the cookies of your *path operation*.
>
> But even if you **fill in the data** and click "Execute", the cookies won't be sent, as the docs interface uses **JavaScript**, and you will see an **error** message, as if you hadn't entered any values.
>

## Forbid extra cookies { #forbid-extra-cookies }

In some special use cases (maybe not very common), you might want to **limit** the cookies that you want to receive.

Your API can now control its own <dfn title="Just a joke, don't take it seriously. It has nothing to do with cookie consent, but it's fun that even an API can now reject poor cookies. Here, have a cookie. 🍪">cookie consent</dfn>. 🤪🍪

You can use Pydantic's model config to `forbid` any `extra` fields:

```python
from typing import Annotated

from fastapi import Cookie, FastAPI
from pydantic import BaseModel

app = FastAPI()

class Cookies(BaseModel):
    model_config = {"extra": "forbid"}

    session_id: str
    fatebook_tracker: str | None = None
    googall_tracker: str | None = None

@app.get("/items/")
async def read_items(cookies: Annotated[Cookies, Cookie()]):
    return cookies
```

If a client tries to send some **extra cookies**, they will receive an **error** response.

The poor cookie banner, going to all that trouble to get your consent, only to be <dfn title="Another joke, ignore me. Have some coffee with your cookie. ☕">rejected by the API</dfn>. 🍪

For example, if a client tries to send a `santa_tracker` cookie with a value of `good-list-please`, the client will receive an **error** response telling them that the `santa_tracker` <dfn title="Santa disapproves of no cookies. 🎅 Okay, no more cookie jokes.">cookie is not allowed</dfn>:

```json
{
    "detail": [
        {
            "type": "extra_forbidden",
            "loc": ["cookie", "santa_tracker"],
            "msg": "Extra inputs are not permitted",
            "input": "good-list-please",
        }
    ]
}
```

## Combine parameter models { #combine-parameter-models }

You can combine multiple cookie parameter models with individual cookie parameters and dependencies. Each model extracts and validates independently, as described in [Query Parameter Models](https://fastapi.tiangolo.com/tutorial/query-param-models/#combine-parameter-models).

Each model's `extra` configuration applies to all cookie parameters, including those declared in other models or dependencies. With `extra="forbid"`, any cookie outside that model is rejected. With `extra="allow"`, those cookies are included as the model's extra fields.

## Optional cookie parameter models { #optional-cookie-parameter-models }

Declare a cookie parameter model with `| None` and set the default to `None` to make the group of parameters optional.

```python
from typing import Annotated

from fastapi import Cookie, FastAPI
from pydantic import BaseModel

app = FastAPI()

class Preferences(BaseModel):
    theme: str
    locale: str

@app.get("/items/")
async def read_items(preferences: Annotated[Preferences | None, Cookie()] = None):
    return preferences
```

If neither `theme` nor `locale` is sent, `preferences` is `None`. If either one is sent, FastAPI validates the model and requires both fields to be present.

The rules for defaults, extra fields, and OpenAPI are the same as for [optional query parameter models](https://fastapi.tiangolo.com/tutorial/query-param-models/#optional-query-parameter-models).

## Summary { #summary }

You can declare <dfn title="Have one more cookie before you go. 🍪">**cookies**</dfn> in **FastAPI** using a **Pydantic model**. 😎

## Summary

In one sentence: **bundle a group of cookies into a BaseModel and inject it with Cookie()**. It follows the same approach as query/form models, with defaults handling preference-type cookies.
