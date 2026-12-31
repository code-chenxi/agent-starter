# Query Parameter Models

Learning index: [Tutorial - User Guide 07-query-param-models](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/query-param-models/ (MIT license)

## Goals for this section

- Be able to define and inject a query parameter model
- Know what extra='forbid' does
- Be able to judge the trade-off between individual parameters and a model

If you have a group of **query parameters** that are related, you can create a **Pydantic model** to declare them.

This would allow you to **re-use the model** in **multiple places** and also to declare validations and metadata for all the parameters at once. 😎

> **Note**
>
>
> FastAPI supports this feature since version `0.115.0`. 🤓
>

## Query parameters with a Pydantic model { #query-parameters-with-a-pydantic-model }

Declare the **query parameters** you need in a **Pydantic model**, and then declare the parameter as `Query`:

```python
from typing import Annotated, Literal

from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

app = FastAPI()

class FilterParams(BaseModel):
    limit: int = Field(100, gt=0, le=100)
    offset: int = Field(0, ge=0)
    order_by: Literal["created_at", "updated_at"] = "created_at"
    tags: list[str] = []

@app.get("/items/")
async def read_items(filter_query: Annotated[FilterParams, Query()]):
    return filter_query
```

**FastAPI** will **extract** the data for **each field** from the **query parameters** in the request and give you the Pydantic model you defined.

## Check the docs { #check-the-docs }

You can check the query parameters in the UI at `/docs`:

![Swagger UI: the expanded fields of a query parameter model](assets/07-query-param-models-official-image01.png)

## Forbid extra query parameters { #forbid-extra-query-parameters }

In some special use cases (maybe not very common), you might want to **limit** the query parameters that you want to receive.

You can use Pydantic's model config to `forbid` any `extra` fields:

```python
from typing import Annotated, Literal

from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

app = FastAPI()

class FilterParams(BaseModel):
    model_config = {"extra": "forbid"}

    limit: int = Field(100, gt=0, le=100)
    offset: int = Field(0, ge=0)
    order_by: Literal["created_at", "updated_at"] = "created_at"
    tags: list[str] = []

@app.get("/items/")
async def read_items(filter_query: Annotated[FilterParams, Query()]):
    return filter_query
```

If a client tries to send some **extra** data in the **query parameters**, it will receive an **error** response.

For example, if a client tries to send a `tool` query parameter with a value of `plumbus`, like:

```http
https://example.com/items/?limit=10&tool=plumbus
```

they will receive an **error** response telling them that the query parameter `tool` is not allowed:

```json
{
    "detail": [
        {
            "type": "extra_forbidden",
            "loc": ["query", "tool"],
            "msg": "Extra inputs are not permitted",
            "input": "plumbus"
        }
    ]
}
```

## Combine parameter models { #combine-parameter-models }

You can declare multiple query parameter models and combine them with individual query parameters or dependencies.

```python
from typing import Annotated

from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

app = FastAPI()

class Pagination(BaseModel):
    limit: int = Field(10, ge=1)
    offset: int = Field(0, ge=0)

class Filters(BaseModel):
    tags: list[str] = []

@app.get("/items/")
def read_items(
    pagination: Annotated[Pagination, Query()],
    filters: Annotated[Filters, Query()],
    search: str | None = None,
):
    return {"pagination": pagination, "filters": filters, "search": search}
```

The request parameters are still at the same level.

```http
https://example.com/items/?limit=5&offset=10&tags=red&tags=blue&search=shirt
```

There is no `pagination` or `filters` key in the query string. Each model validates the query parameters independently, using its own defaults, field validators, and model validators. The same applies when declaring models or individual parameters in dependencies.

If models share a parameter name or alias, each model validates that request parameter independently. Use different names or aliases for independent values. OpenAPI lists a shared parameter only once, as it does for parameters shared with dependencies, so the declarations of a shared parameter should describe the same type and constraints.

Each model's `extra` configuration applies to all query parameters, including those declared in other models or dependencies. With `extra="forbid"`, any parameter outside that model is rejected. With `extra="allow"`, those parameters are included as the model's extra data.

This also applies to `Header` and `Cookie` models.

## Optional query parameter models { #optional-query-parameter-models }

When declaring a query parameter model, use `| None` and set the default to `None` to make the group of parameters optional.

```python
from datetime import date
from typing import Annotated

from fastapi import FastAPI, Query
from pydantic import BaseModel

app = FastAPI()

class DateRange(BaseModel):
    start: date
    end: date

@app.get("/items/")
async def read_items(
    limit: int = 10,
    date_range: Annotated[DateRange | None, Query()] = None,
):
    return {"limit": limit, "date_range": date_range}
```

If neither `start` nor `end` is sent, `date_range` is `None`. If either one is sent, FastAPI validates the model and requires both fields.

Using `| None` without setting a default still makes the parameter required.

Extra parameters follow the model's `extra` configuration. Ignored extra parameters do not make the model count as provided.

OpenAPI lists the fields of this group of parameters one by one and marks them as optional.

You can also declare optional [header parameter models](https://fastapi.tiangolo.com/tutorial/header-param-models/#optional-header-parameter-models) and [cookie parameter models](https://fastapi.tiangolo.com/tutorial/cookie-param-models/#optional-cookie-parameter-models).

## Summary { #summary }

You can declare **query parameters** in **FastAPI** using a **Pydantic model**. 😎

> **Tip**
>
>
> Spoiler alert: you can also use Pydantic models to declare cookies and headers, but you will read about that later in the tutorial. 🤫
>

## Summary

In one sentence: **bundle a group of query parameters into a BaseModel and inject it with Annotated[..., Query()]**. Reusing combinations like pagination parameters is where this pays off most, and extra=forbid guards against typos.
