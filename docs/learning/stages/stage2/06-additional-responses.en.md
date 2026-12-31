# Additional Responses

Learning index: [Advanced User Guide 06-additional-responses](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/additional-responses/ (MIT License)

## Goals for this section

- Be able to use `responses` to declare additional response models such as 404 for an endpoint
- Know that after declaring them, you still have to return the corresponding `Response` directly at runtime
- Be able to declare additional media types for the main response
- Be able to use dict unpacking to combine predefined responses with custom responses

> **Warning: Warning**
>
>
> This is a relatively advanced topic.
>
> If you are just starting with **FastAPI**, you might not need it yet.

You can declare additional responses, including additional status codes, media types, descriptions, etc.

These additional responses will be included in the OpenAPI schema, so they will also appear in the API docs.

But for these additional responses, you must make sure to return a `Response` directly (for example, a `JSONResponse`), carrying your status code and content.

## Additional Response with `model` { #additional-response-with-model }

You can pass the parameter `responses` to your *path operation decorator*.

It takes a `dict`: the keys are the status codes for each response (for example, `200`), and the values are another `dict` containing information about that response.

Each of those response `dict`s can have a key `model`, containing a Pydantic model, just like `response_model`.

**FastAPI** will take that model, generate its JSON Schema, and put it in the correct place in OpenAPI.

For example, to declare another response with status code `404` and a Pydantic model `Message`, you can write:

```python
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

class Item(BaseModel):
    id: str
    value: str

class Message(BaseModel):
    message: str

app = FastAPI()

@app.get("/items/{item_id}", response_model=Item, responses={404: {"model": Message}})
async def read_item(item_id: str):
    if item_id == "foo":
        return {"id": "foo", "value": "there goes my hero"}
    return JSONResponse(status_code=404, content={"message": "Item not found"})
```

> **Note: Note**
>
>
> Remember that you need to return the `JSONResponse` directly.

> **Note: Note**
>
>
> The `model` key is not part of OpenAPI.
>
> **FastAPI** will take the Pydantic model from there, generate the JSON Schema, and put it in the correct place.
>
> The correct place is:
>
> * In the key `content`, whose value is another JSON object (a `dict`) that contains:
>     * A media type as the key, for example `application/json`, whose value is another JSON object that contains:
>         * A key `schema`, whose value is the JSON Schema from that model; that is the correct place.
>             * **FastAPI** will add a reference there to the global JSON Schemas elsewhere in your OpenAPI, instead of inlining it directly. This way, other apps and clients can use those JSON Schemas directly, providing better code generation tools, etc.

The response generated in OpenAPI for that *path operation* will be:

```JSON hl_lines="3-12"
{
    "responses": {
        "404": {
            "description": "Additional Response",
            "content": {
                "application/json": {
                    "schema": {
                        "$ref": "#/components/schemas/Message"
                    }
                }
            }
        },
        "200": {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "schema": {
                        "$ref": "#/components/schemas/Item"
                    }
                }
            }
        },
        "422": {
            "description": "Validation Error",
            "content": {
                "application/json": {
                    "schema": {
                        "$ref": "#/components/schemas/HTTPValidationError"
                    }
                }
            }
        }
    }
}
```

These schemas are referenced in another place in the OpenAPI schema:

```JSON hl_lines="4-16"
{
    "components": {
        "schemas": {
            "Message": {
                "title": "Message",
                "required": [
                    "message"
                ],
                "type": "object",
                "properties": {
                    "message": {
                        "title": "Message",
                        "type": "string"
                    }
                }
            },
            "Item": {
                "title": "Item",
                "required": [
                    "id",
                    "value"
                ],
                "type": "object",
                "properties": {
                    "id": {
                        "title": "Id",
                        "type": "string"
                    },
                    "value": {
                        "title": "Value",
                        "type": "string"
                    }
                }
            },
            "ValidationError": {
                "title": "ValidationError",
                "required": [
                    "loc",
                    "msg",
                    "type"
                ],
                "type": "object",
                "properties": {
                    "loc": {
                        "title": "Location",
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },
                    "msg": {
                        "title": "Message",
                        "type": "string"
                    },
                    "type": {
                        "title": "Error Type",
                        "type": "string"
                    }
                }
            },
            "HTTPValidationError": {
                "title": "HTTPValidationError",
                "type": "object",
                "properties": {
                    "detail": {
                        "title": "Detail",
                        "type": "array",
                        "items": {
                            "$ref": "#/components/schemas/ValidationError"
                        }
                    }
                }
            }
        }
    }
}
```

## Additional Media Types for the Main Response { #additional-media-types-for-the-main-response }

You can use the same `responses` parameter to add different media types for the same main response.

For example, you can add an additional media type `image/png`, declaring that your *path operation* can return a JSON object (with media type `application/json`) or a PNG image:

```python
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

class Item(BaseModel):
    id: str
    value: str

app = FastAPI()

@app.get(
    "/items/{item_id}",
    response_model=Item,
    responses={
        200: {
            "content": {"image/png": {}},
            "description": "Return the JSON item or an image.",
        }
    },
)
async def read_item(item_id: str, img: bool | None = None):
    if img:
        return FileResponse("image.png", media_type="image/png")
    else:
        return {"id": "foo", "value": "there goes my hero"}
```

> **Note: Note**
>
>
> Note that you must return the image directly using a `FileResponse`.

> **Note: Note**
>
>
> Unless you explicitly specify a different media type in the `responses` parameter, FastAPI will assume the response has the same media type as the main response class (by default, `application/json`).
>
> But if you specify a custom response class with a media type of `None`, FastAPI will use `application/json` for any additional response with an associated model.

## Combining Information { #combining-information }

You can also combine response information from multiple places, including the `response_model`, `status_code`, and `responses` parameters.

You can declare a `response_model`, use the default status code `200` (or a custom status code if needed), and then declare additional information for the same response directly in the OpenAPI schema in `responses`.

**FastAPI** will keep the additional information from `responses` and merge it with the JSON Schema generated from your model.

For example, you can declare a response with status code `404` that uses a Pydantic model and has a custom `description`.

And a response with status code `200` that uses your `response_model` but includes a custom `example`:

```python
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

class Item(BaseModel):
    id: str
    value: str

class Message(BaseModel):
    message: str

app = FastAPI()

@app.get(
    "/items/{item_id}",
    response_model=Item,
    responses={
        404: {"model": Message, "description": "The item was not found"},
        200: {
            "description": "Item requested by ID",
            "content": {
                "application/json": {
                    "example": {"id": "bar", "value": "The bar tenders"}
                }
            },
        },
    },
)
async def read_item(item_id: str):
    if item_id == "foo":
        return {"id": "foo", "value": "there goes my hero"}
    else:
        return JSONResponse(status_code=404, content={"message": "Item not found"})
```
All of this will be merged and included in your OpenAPI, and shown in the API docs:

![Additional responses merged into OpenAPI: 200 and 404 shown together](assets/06-additional-responses-official-image01.png)

## Combine Predefined Responses and Custom Ones { #combine-predefined-responses-and-custom-ones }

You might want some predefined responses that apply to many *path operations*, but also want to combine them with the custom responses each *path operation* needs.

In these cases, you can use Python's "unpacking" a `dict` trick, `**dict_to_unpack`:

```Python
old_dict = {
    "old key": "old value",
    "second old key": "second old value",
}
new_dict = {**old_dict, "new key": "new value"}
```

Here, `new_dict` will contain all the key-value pairs from `old_dict`, plus the new key-value pairs:

```Python
{
    "old key": "old value",
    "second old key": "second old value",
    "new key": "new value",
}
```

You can use that trick to reuse some predefined responses in a *path operation* and combine them with additional custom responses.

For example:

```python
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

class Item(BaseModel):
    id: str
    value: str

responses = {
    404: {"description": "Item not found"},
    302: {"description": "The item was moved"},
    403: {"description": "Not enough privileges"},
}

app = FastAPI()

@app.get(
    "/items/{item_id}",
    response_model=Item,
    responses={**responses, 200: {"content": {"image/png": {}}}},
)
async def read_item(item_id: str, img: bool | None = None):
    if img:
        return FileResponse("image.png", media_type="image/png")
    else:
        return {"id": "foo", "value": "there goes my hero"}
```
## More Information About OpenAPI Responses { #more-information-about-openapi-responses }

To see what exactly can be included in a response, you can check the following parts of the OpenAPI specification:

* [OpenAPI Responses Object](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.1.0.md#responses-object), which contains the `Response Object`.
* [OpenAPI Response Object](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.1.0.md#response-object); you can include anything from here directly in each response in the `responses` parameter. Including `description`, `headers`, `content` (where different media types and JSON Schemas are declared), and `links`.
