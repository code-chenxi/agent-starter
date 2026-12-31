# Cookie Parameters

Learning index: [Tutorial - User Guide 13-cookie-params](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/cookie-params/ (MIT license)

## Goals for this section

- Be able to declare an optional Cookie parameter with `Cookie()`
- Know that without declaring `Cookie` it will be treated as a query parameter
- Know that the browser's special handling of cookies affects debugging in `/docs`
- Know that cookie values are not trustworthy and must be verified on the server side

You can define `Cookie` parameters the same way you define `Query` and `Path` parameters.

## Import `Cookie` { #import-cookie }

First import `Cookie`:

```python
from typing import Annotated

from fastapi import Cookie, FastAPI

app = FastAPI()

@app.get("/items/")
async def read_items(ads_id: Annotated[str | None, Cookie()] = None):
    return {"ads_id": ads_id}
```

## Declare `Cookie` parameters { #declare-cookie-parameters }

Then declare the cookie parameters using the same structure as with `Path` and `Query`.

You can define the default value as well as all the extra validation or annotation parameters:

```python
from typing import Annotated

from fastapi import Cookie, FastAPI

app = FastAPI()

@app.get("/items/")
async def read_items(ads_id: Annotated[str | None, Cookie()] = None):
    return {"ads_id": ads_id}
```

> **Note: Technical details**
>
>
> `Cookie` is a **sister class** of `Path` and `Query`. It also inherits from the same common `Param` class.
>
> But remember that when you import `Query`, `Path`, `Cookie` and others from `fastapi`, those are actually functions that return special classes.
>

> **Note**
>
>
> To declare cookies, you need to use `Cookie`, otherwise the parameters will be interpreted as query parameters.
>

> **Note**
>
>
> Keep in mind that **browsers** handle cookies in a special way and behind the scenes, and they **don't** easily allow **JavaScript** to access them.
>
> If you go to the **API docs interface** at `/docs`, you will see the **documentation** for the cookies of your *path operation*.
>
> But even if you **fill in the data** and click "Execute", the cookies won't be sent, as the docs interface depends on **JavaScript** to work, and you will see an **error** message, as if you hadn't filled in any values.
>

## Recap { #recap }

You declare cookie parameters the same way as `Query` and `Path`, using `Cookie`.

## Summary

In one sentence: **declare cookie parameters with Annotated[..., Cookie()]**. The optional spelling avoids a 422 when no cookie is sent, and the value itself is not trustworthy — it must be verified on the server side.
