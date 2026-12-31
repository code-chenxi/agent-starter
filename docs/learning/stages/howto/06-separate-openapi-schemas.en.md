# Whether to Generate Separate OpenAPI JSON Schemas for Input and Output

Learning index: [How-To 06-separate-openapi-schemas](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/how-to/separate-openapi-schemas/ (MIT license)

## Goals for This Section

- Understand that the same model may have different schemas in the "input" and "output" directions;
- Know what the `separate_input_output_schemas` parameter does and its default value;
- Be able to judge whether your own API should turn it on or off, and anticipate the impact on client generation.

Since the release of **Pydantic v2**, the generated OpenAPI is more precise and more **correct** than before. 😎

In fact, in some cases, for the same Pydantic model, OpenAPI will generate **two JSON Schemas** for input and output separately, depending on whether it has **default values**.

Let's see how it works, and how to modify it when needed.

## Pydantic Model for Input and Output { #pydantic-model-for-input-and-output }

Suppose you have a Pydantic model with a default value, for example:

```python
from fastapi import FastAPI
from pydantic import BaseModel


class Item(BaseModel):
    name: str
    description: str | None = None


# Code below omitted 👇
```

**👀 Full file preview**

```python
from fastapi import FastAPI
from pydantic import BaseModel


class Item(BaseModel):
    name: str
    description: str | None = None


app = FastAPI()


@app.post("/items/")
def create_item(item: Item):
    return item


@app.get("/items/")
def read_items() -> list[Item]:
    return [
        Item(
            name="Portal Gun",
            description="Device to travel through the multi-rick-verse",
        ),
        Item(name="Plumbus"),
    ]
```

### Model for Input { #model-for-input }

If you use that model as input like this:

```python
from fastapi import FastAPI
from pydantic import BaseModel


class Item(BaseModel):
    name: str
    description: str | None = None


app = FastAPI()


@app.post("/items/")
def create_item(item: Item):
    return item


# Code below omitted 👇
```

**👀 Full file preview**

```python
from fastapi import FastAPI
from pydantic import BaseModel


class Item(BaseModel):
    name: str
    description: str | None = None


app = FastAPI()


@app.post("/items/")
def create_item(item: Item):
    return item


@app.get("/items/")
def read_items() -> list[Item]:
    return [
        Item(
            name="Portal Gun",
            description="Device to travel through the multi-rick-verse",
        ),
        Item(name="Plumbus"),
    ]
```

...then the `description` field will **not be required**, because its default value is `None`.

### Input Model in the Docs { #input-model-in-the-docs }

You can confirm in the documentation that the `description` field has no **red asterisk**, i.e., it is not marked as required:

![Input model in the documentation: description has no red asterisk, not required](https://fastapi.tiangolo.com/img/tutorial/separate-openapi-schemas/image01.png)

### Model for Output { #model-for-output }

But if you use the same model as output, for example:

```python
from fastapi import FastAPI
from pydantic import BaseModel


class Item(BaseModel):
    name: str
    description: str | None = None


app = FastAPI()


@app.post("/items/")
def create_item(item: Item):
    return item


@app.get("/items/")
def read_items() -> list[Item]:
    return [
        Item(
            name="Portal Gun",
            description="Device to travel through the multi-rick-verse",
        ),
        Item(name="Plumbus"),
    ]
```

...then because `description` has a default value, even if you **don't return that field**, it will still have this **default value**.

### Model for Output Response Data { #model-for-output-response-data }

If you interact in the documentation and look at the response, even if the code does not assign a value to some `description` field, the JSON response still contains the default value (`null`):

![In the output response JSON, description is null](https://fastapi.tiangolo.com/img/tutorial/separate-openapi-schemas/image02.png)

This means it **will always have a value**, just sometimes that value may be `None` (in JSON, `null`).

This also means that clients using your API don't need to check whether the value exists; they can **assume the field will always be present**, just sometimes it will be the default value `None`.

The way to describe this in OpenAPI is to mark the field as **required**, because it will always be present.

Therefore, a model's JSON Schema will differ depending on whether it is used for **input or output**:

* When used for **input**, `description` is **not required**
* When used for **output**, it is **required** (and may be `None`, in JSON `null`)

### Output Model in the Docs { #output-model-in-the-docs }

You can also look at the output model in the documentation, where both `name` and `description` are marked as **required** with a **red asterisk**:

![Output model in the documentation: both name and description have red asterisks](https://fastapi.tiangolo.com/img/tutorial/separate-openapi-schemas/image03.png)

### Input/Output Models in the Docs { #input-output-models-in-the-docs }

If you look at all the schemas (JSON Schemas) available in OpenAPI, you will see there are two, one `Item-Input` and one `Item-Output`.

For `Item-Input`, `description` is **not required**, with no red asterisk.

But for `Item-Output`, `description` is **required**, with a red asterisk.

![The two schemas Item-Input and Item-Output in OpenAPI](https://fastapi.tiangolo.com/img/tutorial/separate-openapi-schemas/image04.png)

With this feature of **Pydantic v2**, your API documentation will be more **precise**, and if you have automatically generated clients and SDKs, they will also be more precise, bringing a better **developer experience** and consistency. 🎉

## Don't Separate the Schemas { #dont-separate-the-schemas }

Of course, in some cases, you may want **input and output to use the same schema**.

The most common situation is: you already have some automatically generated client code / SDKs, and you don't want to update all of that automatically generated client code / SDKs for now (maybe in the future, but not now).

In this case, you can disable this feature in **FastAPI** with the parameter `separate_input_output_schemas=False`.

> **Note: Note**
>
>
> Support for `separate_input_output_schemas` was added in FastAPI `0.102.0`. 🤓

```python
from fastapi import FastAPI
from pydantic import BaseModel


class Item(BaseModel):
    name: str
    description: str | None = None


app = FastAPI(separate_input_output_schemas=False)


@app.post("/items/")
def create_item(item: Item):
    return item


@app.get("/items/")
def read_items() -> list[Item]:
    return [
        Item(
            name="Portal Gun",
            description="Device to travel through the multi-rick-verse",
        ),
        Item(name="Plumbus"),
    ]
```

### Model for Input/Output in the Docs { #model-for-input-output-in-the-docs }

Now the model's input and output will use only one schema, `Item`, and `description` in it is **not required**:

![Input and output share the Item schema, description not required](https://fastapi.tiangolo.com/img/tutorial/separate-openapi-schemas/image05.png)
