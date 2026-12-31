# Body - Fields ⭐

Learning index: [Tutorial - User Guide 09-body-fields](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/body-fields/ (MIT license)

## Goals for this section

- Be able to use `Field` to declare validation and descriptions for model fields
- Know that `Field` takes the same parameters as `Query`/`Path`/`Body`
- Be able to use `json_schema_extra` to add extra Schema information to a field
- Know to use `default_factory` for mutable default values

The same way as `Query`, `Path`, and `Body` declare validations and metadata for *path operation function* parameters, you can declare validations and metadata inside of Pydantic models using Pydantic's `Field`.

## Import `Field` { #import-field }

First, import `Field` from Pydantic:

```python
from typing import Annotated

from fastapi import Body, FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = Field(
        default=None, title="The description of the item", max_length=300
    )
    price: float = Field(gt=0, description="The price must be greater than zero")
    tax: float | None = None

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Annotated[Item, Body(embed=True)]):
    results = {"item_id": item_id, "item": item}
    return results
```

> **Warning**
>
>
> Notice that `Field` is imported directly from `pydantic`, not from `fastapi` like all the rest (`Query`, `Path`, `Body`, etc).
>

## Declare model attributes { #declare-model-attributes }

Then, use `Field` inside of your model attributes:

```python
from typing import Annotated

from fastapi import Body, FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = Field(
        default=None, title="The description of the item", max_length=300
    )
    price: float = Field(gt=0, description="The price must be greater than zero")
    tax: float | None = None

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Annotated[Item, Body(embed=True)]):
    results = {"item_id": item_id, "item": item}
    return results
```

`Field` works the same way as `Query`, `Path` and `Body`, it has all the same parameters, etc.

> **Note: Technical details**
>
>
> Actually, `Query`, `Path`, and others you will see next create objects of subclasses of a common `Param` class, which is itself a subclass of Pydantic's `FieldInfo` class.
>
> Pydantic's `Field` also returns an instance of a `FieldInfo` class.
>
> `Body` also returns objects of a subclass of `FieldInfo` directly. And there are other subclasses you will see later that are subclasses of the `Body` class.
>
> Notice that when you import `Query`, `Path`, and others from `fastapi`, they are actually functions that return special classes.
>

> **Tip**
>
>
> Notice that each model attribute with a type, default value and `Field` has the same structure as a *path operation function* parameter, with `Field` instead of `Path`, `Query` and `Body`.
>

## Add extra information { #add-extra-information }

You can use `json_schema_extra` in `Field`, `Query`, `Body`, etc. to declare more information, and it will be integrated into the generated JSON Schema.

You will learn more about adding extra information in the chapter about *declaring examples*.

> **Warning**
>
>
> The extra keys passed in `json_schema_extra` will also appear in the OpenAPI schema generated for your application.
> As those keys might not necessarily be part of the OpenAPI specification, some OpenAPI tools (for example, the [OpenAPI validator](https://validator.swagger.io/)) might not work with the generated schema.
>

## Recap { #recap }

You can use Pydantic's `Field` to declare extra validations and metadata for model attributes.

You can also use the `json_schema_extra` parameter to pass extra JSON Schema metadata.

## Summary

In one sentence: **Field puts the default value, validation, and documentation right at the field declaration**. Use default_factory for mutable defaults, and never write = [].
