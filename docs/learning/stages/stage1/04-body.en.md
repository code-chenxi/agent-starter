# Request Body ⭐

Learning index: [Tutorial - User Guide 04-body](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/body/ (MIT license)

## Goals for this section

- Be able to declare a `BaseModel` and receive a request body in a POST endpoint
- Know that fields with a default value are optional, and fields without one are required
- Be able to use `model_dump()` to convert a model to a dict
- Be able to explain the rules for recognizing path, query, and request body parameters

When you need to send data from a client (let's say, a browser) to your API, you send it as a **request body**.

A **request body** is data sent by the client to your API. A **response body** is the data your API sends to the client.

Your API almost always has to send a **response body**. But clients don't necessarily need to send **request bodies** all the time, sometimes they only request a path, maybe with some query parameters, but don't send a body.

To declare a **request body**, you use [Pydantic](https://pydantic.dev/docs/) models with all their power and benefits.

> **Note**
>
>
> To send data, you should use one of: `POST` (the most common), `PUT`, `DELETE` or `PATCH`.
>
> Sending a body with a `GET` request has undefined behavior in the specifications, nevertheless, it is supported by FastAPI, only for very complex/extreme use cases.
>
> As it is discouraged, the interactive docs with Swagger UI won't show the documentation for the body when using `GET`, and proxies in the middle might not support it.
>

## Import Pydantic's `BaseModel` { #import-pydantics-basemodel }

First, you need to import `BaseModel` from `pydantic`:

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.post("/items/")
async def create_item(item: Item):
    return item
```

## Create your data model { #create-your-data-model }

Then you declare your data model as a class that inherits from `BaseModel`.

Use standard Python types for all the attributes:

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.post("/items/")
async def create_item(item: Item):
    return item
```

The same as when declaring query parameters, when a model attribute has a default value, it is not required. Otherwise, it is required. Use `None` to make it just optional.

For example, the model above would declare a JSON "`object`" (or Python `dict`) like:

```JSON
{
    "name": "Foo",
    "description": "An optional description",
    "price": 45.2,
    "tax": 3.5
}
```

...as `description` and `tax` are optional (with a default value of `None`), this JSON "`object`" would also be valid:

```JSON
{
    "name": "Foo",
    "price": 45.2
}
```

## Declare it as a parameter { #declare-it-as-a-parameter }

To add it to your *path operation*, declare it the same way you declared path and query parameters:

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.post("/items/")
async def create_item(item: Item):
    return item
```

...and declare its type as the model you created, `Item`.

## Results { #results }

With just that Python type declaration, **FastAPI** will:

* Read the body of the request as JSON.
* Convert the corresponding types (if needed).
* Validate the data.
    * If the data is invalid, it will return a nice and clear error, indicating exactly where and what was the incorrect data.
* Give you the received data in the parameter `item`.
    * As you declared it in the function to be of type `Item`, you will also have all the editor support (completion, etc.) for all of the attributes and their types.
* Generate [JSON Schema](https://json-schema.org) definitions for your model, you can also use them somewhere else if it makes sense for your project.
* Those schemas will be part of the generated OpenAPI schema, and used by the automatic documentation <abbr title="User Interfaces">UIs</abbr>.

## Automatic docs { #automatic-docs }

The JSON Schemas of your models will be part of the generated OpenAPI schema, and will be shown in the interactive API docs:

![The Item model in the Swagger UI Schemas](assets/04-body-official-image01.png)

And will also be used in the API docs for each *path operation* that needs them:

![Swagger UI: POST /items/ request body](assets/04-body-official-image02.png)

## Editor support { #editor-support }

In your editor, inside your function, you will get type hints and completion everywhere (this wouldn't happen if you received a `dict` instead of a Pydantic model):

![VS Code: type completion for item.name](assets/04-body-official-image03.png)

You will also get error checks for incorrect type operations:

![Editor error: a str cannot be added to a float](assets/04-body-official-image04.png)

This is not a coincidence, it's all the framework design around it.

And it was thoroughly tested at design stages, before implementation, to ensure it would work with all the editors.

Even some changes were made to Pydantic itself to support this.

The screenshots above are from [Visual Studio Code](https://code.visualstudio.com).

But you would get the same editor support with [PyCharm](https://www.jetbrains.com/pycharm/) and most of the other Python editors:

![PyCharm: type completion for item.name](assets/04-body-official-image05.png)

> **Tip**
>
>
> If you use [PyCharm](https://www.jetbrains.com/pycharm/) as your editor, you can use the [Pydantic PyCharm Plugin](https://github.com/koxudaxi/pydantic-pycharm-plugin/).
>
> It improves editor support for Pydantic models, including:
>
> * auto-completion
> * type checks
> * refactoring
> * searching
> * code inspections
>

## Use the model { #use-the-model }

Inside of the function, you can access all the attributes of the model object directly:

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.post("/items/")
async def create_item(item: Item):
    item_dict = item.model_dump()
    if item.tax is not None:
        price_with_tax = item.price + item.tax
        item_dict.update({"price_with_tax": price_with_tax})
    return item_dict
```

## Request body + path parameters { #request-body-path-parameters }

You can declare path parameters and request body at the same time.

**FastAPI** will recognize that the function parameters that match **path parameters** should be **taken from the path**, and that function parameters that are declared to be Pydantic models should be **taken from the request body**.

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    return {"item_id": item_id, **item.model_dump()}
```

## Request body + path + query parameters { #request-body-path-query-parameters }

You can also declare **body**, **path** and **query** parameters, all at the same time.

**FastAPI** will recognize each of them and take the data from the correct place.

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item, q: str | None = None):
    result = {"item_id": item_id, **item.model_dump()}
    if q:
        result.update({"q": q})
    return result
```

The function parameters will be recognized as follows:

* If the parameter is also declared in the **path**, it will be used as a path parameter.
* If the parameter is of a **singular type** (like `int`, `float`, `str`, `bool`, etc) it will be interpreted as a **query** parameter.
* If the parameter is declared to be of the type of a **Pydantic model**, it will be interpreted as a request **body**.

> **Note**
>
>
> FastAPI will know that `q` is not required because of the default value `= None`.
>
> The `str | None` is not used by FastAPI to determine whether it is required; whether it is required is determined by whether there is a default value `= None`.
>
> But adding those type annotations will let your editor give you better support and detect errors.
>

## Without Pydantic { #without-pydantic }

If you don't want to use Pydantic models, you can also use **Body** parameters. See the docs for [Body - Multiple Parameters: Singular values in body](https://fastapi.tiangolo.com/tutorial/body-multiple-params/#singular-values-in-body).

## Summary

In one sentence: **declare the request body with a BaseModel, and annotating a parameter with the model type parses and validates it automatically**. Whether a field is required depends on whether it has a default value, and inside the function you get an object, not a dict.
