# Header Parameter Models

Learning index: [Tutorial - User Guide 16-header-param-models](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/header-param-models/ (MIT license)

## Goals for this section

- Be able to define and inject a Header model
- Know the trade-off against individual parameters and the extra strategy

If you have a group of **header parameters** that are related, you can create a **Pydantic model** to declare them.

This would allow you to **re-use the model** in **multiple places** and also to declare validations and metadata for all the parameters at once. 😎

> **Note**
>
>
> FastAPI supports this feature since version `0.115.0`. 🤓
>

## Header parameters with a Pydantic model { #header-parameters-with-a-pydantic-model }

Declare the **header parameters** you need in a **Pydantic model**, and then declare the parameter as `Header`:

```python
from typing import Annotated

from fastapi import FastAPI, Header
from pydantic import BaseModel

app = FastAPI()

class CommonHeaders(BaseModel):
    host: str
    save_data: bool
    if_modified_since: str | None = None
    traceparent: str | None = None
    x_tag: list[str] = []

@app.get("/items/")
async def read_items(headers: Annotated[CommonHeaders, Header()]):
    return headers
```

**FastAPI** will **extract** the data for **each field** from the **headers** received in the request and give you the Pydantic model you defined.

## Check the docs { #check-the-docs }

You can check the required headers in the docs UI at `/docs`:

![Swagger UI: the expanded fields of a Header parameter model](assets/16-header-param-models-official-image01.png)

## Forbid extra headers { #forbid-extra-headers }

In some special use cases (maybe not very common), you might want to **limit** the headers that you want to receive.

You can use Pydantic's model config to `forbid` any `extra` fields:

```python
from typing import Annotated

from fastapi import FastAPI, Header
from pydantic import BaseModel

app = FastAPI()

class CommonHeaders(BaseModel):
    model_config = {"extra": "forbid"}

    host: str
    save_data: bool
    if_modified_since: str | None = None
    traceparent: str | None = None
    x_tag: list[str] = []

@app.get("/items/")
async def read_items(headers: Annotated[CommonHeaders, Header()]):
    return headers
```

If a client tries to send some **extra headers**, they will receive an **error** response.

For example, if a client tries to send a `tool` header with a value of `plumbus`, the client will receive an **error** response telling them that the header parameter `tool` is not allowed:

```json
{
    "detail": [
        {
            "type": "extra_forbidden",
            "loc": ["header", "tool"],
            "msg": "Extra inputs are not permitted",
            "input": "plumbus",
        }
    ]
}
```

## Disable convert underscores { #disable-convert-underscores }

Same as with regular header parameters, when the parameter name contains underscores, they are **automatically converted to hyphens**.

For example, if you have a header parameter named `save_data` in your code, the expected HTTP header will be `save-data`, and it will also be shown that way in the docs.

If for some reason you need to disable this automatic conversion, you can also set it in the Pydantic model used for the header parameters.

```python
from typing import Annotated

from fastapi import FastAPI, Header
from pydantic import BaseModel

app = FastAPI()

class CommonHeaders(BaseModel):
    host: str
    save_data: bool
    if_modified_since: str | None = None
    traceparent: str | None = None
    x_tag: list[str] = []

@app.get("/items/")
async def read_items(
    headers: Annotated[CommonHeaders, Header(convert_underscores=False)],
):
    return headers
```

> **Warning**
>
>
> Before setting `convert_underscores` to `False`, bear in mind that some HTTP proxies and servers disallow the usage of headers with underscores.
>

## Combine parameter models { #combine-parameter-models }

You can combine multiple header parameter models with individual header parameters and dependencies. Each model extracts and validates independently, as described in [Query Parameter Models](https://fastapi.tiangolo.com/tutorial/query-param-models/#combine-parameter-models).

Each model's `extra` configuration applies to all header parameters, including those declared in other models or dependencies. With `extra="forbid"`, any header that does not belong to that model is rejected. With `extra="allow"`, those headers are included as the model's extra fields.

Each model uses its own `Header(convert_underscores=...)` setting when reading the request and generating OpenAPI. Explicitly specified field aliases are used as-is as header names.

## Optional header parameter models { #optional-header-parameter-models }

Declare a header parameter model with `| None` and set the default to `None` to make the group of parameters optional.

```python
from typing import Annotated

from fastapi import FastAPI, Header
from pydantic import BaseModel

app = FastAPI()

class ClientHeaders(BaseModel):
    x_client_name: str
    x_client_version: str

@app.get("/items/")
async def read_items(client: Annotated[ClientHeaders | None, Header()] = None):
    return client
```

If neither `x-client-name` nor `x-client-version` is sent, `client` is `None`. If either one is sent, FastAPI validates the model and requires both fields.

The rules for defaults, extra fields, and OpenAPI are the same as for [optional query parameter models](https://fastapi.tiangolo.com/tutorial/query-param-models/#optional-query-parameter-models).

Headers such as `Host` also follow the model's `extra` configuration. With `extra="allow"`, these headers make the model count as provided even if none of the declared fields are provided.

## Summary { #summary }

You can declare **headers** in **FastAPI** using a **Pydantic model**. 😎

## Summary

In one sentence: **bundle a group of headers into a model and inject it with Header()**. Declare cross-cutting fields such as trace IDs and client versions in one place and reuse them across endpoints.
