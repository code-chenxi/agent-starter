# Path Operation Advanced Configuration

Learning index: [Advanced User Guide 02-path-operation-advanced-configuration](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/path-operation-advanced-configuration/ (MIT License)

## Goals for this section

- Be able to set a unique `operation_id` for a path operation
- Be able to use `generate_unique_id_function` to use the function name as the `operationId`
- Be able to use `include_in_schema=False` to remove an endpoint from OpenAPI
- Be able to use a docstring with `\f` to truncate the documentation description
- Be able to use `openapi_extra` to extend a path operation's OpenAPI schema

## OpenAPI `operationId` { #openapi-operationid }

> **Warning: Warning**
>
>
> If you are not an OpenAPI "expert", you probably don't need this.

You can set the OpenAPI `operationId` to use in your *path operation* with the parameter `operation_id`.

Make sure each operation's `operation_id` is unique.

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/", operation_id="some_specific_id_you_define")
async def read_items():
    return [{"item_id": "Foo"}]
```
### Using the *path operation function* name as the `operationId` { #using-the-path-operation-function-name-as-the-operationid }

If you want to use your API function names as the `operationId`s, you can pass a custom `generate_unique_id_function` to `FastAPI`.

That function will receive each `APIRoute` and return the `operationId` to use for that path operation.

```python
from fastapi import FastAPI
from fastapi.routing import APIRoute

def custom_generate_unique_id(route: APIRoute) -> str:
    return route.name

app = FastAPI(generate_unique_id_function=custom_generate_unique_id)

@app.get("/items/")
async def read_items():
    return [{"item_id": "Foo"}]
```

> **Warning: Warning**
>
>
> If you do this, make sure each of your *path operation functions* has a unique name.
>
> Even if they are in different modules (Python files).

## Exclude from OpenAPI { #exclude-from-openapi }

Use the parameter `include_in_schema` and set it to `False` to exclude a *path operation* from the generated OpenAPI schema (and thus, from the automatic documentation systems):

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/", include_in_schema=False)
async def read_items():
    return [{"item_id": "Foo"}]
```
## Advanced Description from Docstring { #advanced-description-from-docstring }

You can limit the lines of the *path operation function*'s `docstring` used for OpenAPI.

Adding a `\f` (a "form feed" escape character) will make **FastAPI** truncate the output used for OpenAPI at that point.

The rest won't be in the docs, but other tools (like Sphinx) can use the rest.

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post("/items/", summary="Create an item")
async def create_item(item: Item) -> Item:
    """
    Create an item with all the information:

    - **name**: each item must have a name
    - **description**: a long description
    - **price**: required
    - **tax**: if the item doesn't have tax, you can omit this
    - **tags**: a set of unique tag strings for this item
    \f
    :param item: User input.
    """
    return item
```
## Additional Responses { #additional-responses }

You might have already seen how to declare a `response_model` and `status_code` for a *path operation*.

That defines the metadata for the main response of that *path operation*.

You can also declare additional responses for it, with their own models, status codes, etc.

There's a whole section in the docs about that, you can read about [Additional Responses in OpenAPI](https://fastapi.tiangolo.com/advanced/additional-responses/) here.

## OpenAPI Extra { #openapi-extra }

When you declare a *path operation* in your application, **FastAPI** automatically generates the metadata related to that *path operation* to include in the OpenAPI schema.

> **Note: Technical Details**
>
>
> In the OpenAPI specification, this is called the [Operation Object](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.0.3.md#operation-object).

It contains all the information about that *path operation* and is used to generate the automatic docs.

It includes `tags`, `parameters`, `requestBody`, `responses`, etc.

This OpenAPI schema specific to the *path operation* is normally generated automatically by **FastAPI**, but you can also extend it.

> **Tip: Tip**
>
>
> This is a lower-level extension point.
>
> If you only need to declare additional responses, a more convenient way is to use [Additional Responses in OpenAPI](https://fastapi.tiangolo.com/advanced/additional-responses/).

You can use the parameter `openapi_extra` to extend the OpenAPI schema for a *path operation*.

### OpenAPI Extensions { #openapi-extensions }

For example, this `openapi_extra` can be used to declare [OpenAPI Extensions](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.0.3.md#specificationExtensions):

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/", openapi_extra={"x-aperture-labs-portal": "blue"})
async def read_items():
    return [{"item_id": "portal-gun"}]
```
When you open the automatic API docs, your extension will be shown at the bottom of that *path operation*.

![The openapi_extra extension field shown at the bottom of the path operation](assets/02-path-operation-advanced-configuration-official-image01.png)

If you look at the final generated OpenAPI (at your API's `/openapi.json`), you will also see your extension as part of that *path operation*:

```JSON hl_lines="22"
{
    "openapi": "3.1.0",
    "info": {
        "title": "FastAPI",
        "version": "0.1.0"
    },
    "paths": {
        "/items/": {
            "get": {
                "summary": "Read Items",
                "operationId": "read_items_items__get",
                "responses": {
                    "200": {
                        "description": "Successful Response",
                        "content": {
                            "application/json": {
                                "schema": {}
                            }
                        }
                    }
                },
                "x-aperture-labs-portal": "blue"
            }
        }
    }
}
```

### Custom OpenAPI Path Operation Schema { #custom-openapi-path-operation-schema }

The dictionary in `openapi_extra` will be deep-merged with the automatically generated OpenAPI schema for that *path operation*.

So, you can add extra data on top of the automatically generated schema.

For example, you could decide to read and validate the request with your own code, without using FastAPI's and Pydantic's automatic features, but you still want to define that request in the OpenAPI schema.

You can do it with `openapi_extra`:

```python
from fastapi import FastAPI, Request

app = FastAPI()

def magic_data_reader(raw_body: bytes):
    return {
        "size": len(raw_body),
        "content": {
            "name": "Maaaagic",
            "price": 42,
            "description": "Just kiddin', no magic here. ✨",
        },
    }

@app.post(
    "/items/",
    openapi_extra={
        "requestBody": {
            "content": {
                "application/json": {
                    "schema": {
                        "required": ["name", "price"],
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "price": {"type": "number"},
                            "description": {"type": "string"},
                        },
                    }
                }
            },
            "required": True,
        },
    },
)
async def create_item(request: Request):
    raw_body = await request.body()
    data = magic_data_reader(raw_body)
    return data
```
In this example, we didn't declare any Pydantic model. In fact, the request body wasn't even <dfn title="converting from some plain text format (like bytes) to a Python object">parsed</dfn> as JSON, it was read directly as `bytes` and the function `magic_data_reader()` is somehow in charge of parsing it.

Nevertheless, we can still declare the expected schema for the request body.

### Custom OpenAPI Content Type { #custom-openapi-content-type }

Using the same trick, you can use a Pydantic model to define the JSON Schema and then include it in the custom OpenAPI schema part of that *path operation*.

You can do this even if the data type in the request is not JSON.

For example, in this app we don't use FastAPI's integrated feature of extracting the JSON Schema from a Pydantic model, nor the automatic validation of JSON. In fact, we declare the request's content type as YAML instead of JSON:

```python
import yaml
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ValidationError

app = FastAPI()

class Item(BaseModel):
    name: str
    tags: list[str]

@app.post(
    "/items/",
    openapi_extra={
        "requestBody": {
            "content": {"application/x-yaml": {"schema": Item.model_json_schema()}},
            "required": True,
        },
    },
)
async def create_item(request: Request):
    raw_body = await request.body()
    try:
        data = yaml.safe_load(raw_body)
    except yaml.YAMLError:
        raise HTTPException(status_code=422, detail="Invalid YAML")
    try:
        item = Item.model_validate(data)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors(include_url=False))
    return item
```
Although we are not using the default integrated features, we still use the Pydantic model to manually generate the JSON Schema for the data we want to receive as YAML.

Then we use the request directly and extract the request body as `bytes`. This means FastAPI won't even try to parse the request payload as JSON.

Then in our code, we parse that YAML content directly, and then use the same Pydantic model again to validate that YAML content:

```python
import yaml
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ValidationError

app = FastAPI()

class Item(BaseModel):
    name: str
    tags: list[str]

@app.post(
    "/items/",
    openapi_extra={
        "requestBody": {
            "content": {"application/x-yaml": {"schema": Item.model_json_schema()}},
            "required": True,
        },
    },
)
async def create_item(request: Request):
    raw_body = await request.body()
    try:
        data = yaml.safe_load(raw_body)
    except yaml.YAMLError:
        raise HTTPException(status_code=422, detail="Invalid YAML")
    try:
        item = Item.model_validate(data)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors(include_url=False))
    return item
```

> **Tip: Tip**
>
>
> Here we reused the same Pydantic model.
>
> But likewise, we could validate it in other ways.
