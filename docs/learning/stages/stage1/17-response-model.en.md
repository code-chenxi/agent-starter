# Response Model - Return Type ⭐

Learning index: [Tutorial - User Guide 17-response-model](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/response-model/ (MIT license)

## Goals for this section

- Be able to declare a response model with `response_model` or a return type and filter out extra fields
- Know that invalid response data returns a server error
- Be able to declare a `list` response model
- Be able to use `response_model_exclude_unset`/`include`/`exclude` to control the returned fields
- Know that you can return a `Response` directly or disable the response model

You can declare the type used for the response by annotating the *path operation function* **return type**.

You can use Pydantic models, `list`, `dict`, scalar values like int, bool, etc. The same way as for input data in function **parameters**.

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list[str] = []

@app.post("/items/")
async def create_item(item: Item) -> Item:
    return item

@app.get("/items/")
async def read_items() -> list[Item]:
    return [
        Item(name="Portal Gun", price=42.0),
        Item(name="Plumbus", price=32.0),
    ]
```

FastAPI will use this return type to:

* **Validate** the returned data.
    * If the data is invalid (for example, if you are missing a field), it means that your app code is broken, not returning what it should, and FastAPI will return a server error instead of returning incorrect data. This way you and your clients can be certain that they will receive the data expected and its structure.
* Add a **JSON Schema** for the response, in the OpenAPI *path operation*.
    * It will be used by the **automatic docs**.
    * It will also be used by the automatic client code generation tools.
* **Serialize** the returned data to JSON using Pydantic. Pydantic is written in **Rust**, so it will be **much faster**.

But more importantly:

* It will **limit and filter** the output data to what is defined in the return type.
    * This is particularly important for **security**, as described below.

## `response_model` parameter { #response-model-parameter }

In some cases you need or want to return data that is not exactly what you declared in the type.

For example, you might want to **return a dict** or a database object, but **declare it as a Pydantic model**. So that the Pydantic model would do the data documentation, validation, etc. for the object you returned (for example a dict or database object).

If you add a return type annotation, tools and editors will (correctly) complain that your function returns a different type (for example a `dict`) than the one declared (for example a Pydantic model).

In those cases, you can use the *path operation decorator* parameter `response_model` instead of the return type.

You can use the `response_model` parameter in any of the *path operations*:

* `@app.get()`
* `@app.post()`
* `@app.put()`
* `@app.delete()`
* etc.

```python
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list[str] = []

@app.post("/items/", response_model=Item)
async def create_item(item: Item) -> Any:
    return item

@app.get("/items/", response_model=list[Item])
async def read_items() -> Any:
    return [
        {"name": "Portal Gun", "price": 42.0},
        {"name": "Plumbus", "price": 32.0},
    ]
```

> **Note**
>
>
> Remember that `response_model` is a parameter of the "decorator" method (`get`, `post`, etc). Not of your *path operation function*, as all the parameters and body.
>

The `response_model` receives the same type you would declare for a Pydantic model field, so, it can be a Pydantic model, or it could be a `list` of Pydantic models, like `List[Item]`.

FastAPI will use this `response_model` to do all the data documentation, validation, etc., and also to **convert and filter** the output data to its type declaration.

> **Tip**
>
>
> If you are doing strict type checks in your editor, mypy, etc., you can declare the function return type as `Any`.
>
> That way you tell the editor that you intentionally return any type. But FastAPI will still do the data documentation, validation, filtering, etc. using the `response_model`.
>

### `response_model` priority { #response-model-priority }

If you declare both a return type and a `response_model`, the `response_model` will take priority and be used by FastAPI.

This way you can have the correct type annotations for your function for the editor and tools like mypy, even if you return a type different from the response model. And you can still have FastAPI use the `response_model` for data validation, documentation, etc.

You can also disable generating response models for that *path operation* by setting `response_model=None`, you might need that when you are annotating something that is not a valid Pydantic field, there are examples below.

## Return the same input data { #return-the-same-input-data }

Here we declare a `UserIn` model, it will contain a plaintext password:

```python
from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()

class UserIn(BaseModel):
    username: str
    password: str
    email: EmailStr
    full_name: str | None = None

# Don't do this in production!
@app.post("/user/")
async def create_user(user: UserIn) -> UserIn:
    return user
```

> **Note**
>
>
> To use `EmailStr`, first install [`email-validator`](https://github.com/JoshData/python-email-validator).
>
> Add it to your project:
>
> ```console
> $ uv add email-validator
> ```
>
> Or use:
>
> ```console
> $ uv add "pydantic[email]"
> ```
>

We use this model to declare the input, and also use the same model to declare the output:

```python
from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()

class UserIn(BaseModel):
    username: str
    password: str
    email: EmailStr
    full_name: str | None = None

# Don't do this in production!
@app.post("/user/")
async def create_user(user: UserIn) -> UserIn:
    return user
```

Now, whenever a browser creates a user with a password, the API will return the same password in the response.

In this case, it might not be a problem, because the same user sent the password.

But if we used the same model in other *path operations*, we could end up sending the user's password to each client.

> **Danger**
>
>
> Never store a user's plaintext password, or send it in a response like this, unless you are fully aware of all the implications and know exactly what you are doing.
>

## Add an output model { #add-an-output-model }

Instead, we can create an input model with the plaintext password and an output model without it:

```python
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()

class UserIn(BaseModel):
    username: str
    password: str
    email: EmailStr
    full_name: str | None = None

class UserOut(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None

@app.post("/user/", response_model=UserOut)
async def create_user(user: UserIn) -> Any:
    return user
```

Here, even though our *path operation function* will return the same input user containing the password:

```python
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()

class UserIn(BaseModel):
    username: str
    password: str
    email: EmailStr
    full_name: str | None = None

class UserOut(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None

@app.post("/user/", response_model=UserOut)
async def create_user(user: UserIn) -> Any:
    return user
```

...we declare the `response_model` as `UserOut`, the model without the password:

```python
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()

class UserIn(BaseModel):
    username: str
    password: str
    email: EmailStr
    full_name: str | None = None

class UserOut(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None

@app.post("/user/", response_model=UserOut)
async def create_user(user: UserIn) -> Any:
    return user
```

So, **FastAPI** will take care of filtering out all the data that is not declared in the output model (using Pydantic).

### `response_model` or return type { #response-model-or-return-type }

In this example, because the two models are different, if we annotated the function return type as `UserOut`, the editor and tools would complain that we are returning an invalid type, because they are different classes.

That's why in this example we had to declare it in the `response_model` parameter.

...but keep reading to see how to handle this better.

## Return type and data filtering { #return-type-and-data-filtering }

Continuing with the previous example. We want to **annotate the function with a type**, but we want what is returned from the function to actually **contain more data**.

We want FastAPI to keep using the response model to **filter** the data. So that even if the function returns more data, the response will only contain the fields declared in the response model.

In the previous example, because the classes were different, we had to use the `response_model` parameter. But that also means we couldn't get editor and tool support for checking the function's return type.

But in most scenarios where you need to do this, we just want the model to **filter/remove** some of the data, like in this example.

In those scenarios, we can use classes and inheritance, both to take advantage of the function's **type annotation** for better editor and tool support, and to get FastAPI's **data filtering**.

```python
from fastapi import FastAPI
from pydantic import BaseModel, EmailStr

app = FastAPI()

class BaseUser(BaseModel):
    username: str
    email: EmailStr
    full_name: str | None = None

class UserIn(BaseUser):
    password: str

@app.post("/user/")
async def create_user(user: UserIn) -> BaseUser:
    return user
```

This way, we get both tool support from the editor and mypy (this code is correct in terms of types), and data filtering from FastAPI.

How does this work? Let's see. 🤓

### Type annotations and tooling { #type-annotations-and-tooling }

First, let's see how the editor, mypy, and other tools see it.

`BaseUser` has the base fields. Then `UserIn` inherits from `BaseUser` and adds a `password` field, so it contains all the fields of both models.

We annotate the function return type as `BaseUser`, but actually return a `UserIn` instance.

The editor, mypy, and other tools won't complain about this, because in the type system, `UserIn` is a subclass of `BaseUser`, which means returning a `UserIn` when a `BaseUser` is expected is *valid*.

### FastAPI data filtering { #fastapi-data-filtering }

For FastAPI, it will look at the return type and make sure that what you return **only** contains the fields declared in that type.

FastAPI does several things internally with Pydantic to ensure that these class inheritance rules are not used for filtering the returned data, otherwise you might return much more data than expected.

This way, you get the best of both worlds: type annotations with **tool support** and **data filtering**.

## See it in the docs { #see-it-in-the-docs }

When you check the automatic docs, you will see that the input model and output model will each have their own JSON Schema:

![Swagger UI Schemas: input and output models](assets/17-response-model-official-image01.png)

And both models will be used in the interactive API docs:

![Swagger UI: request with password, response without password](assets/17-response-model-official-image02.png)

## Other return type annotations { #other-return-type-annotations }

There are some cases where you return something that is not a valid Pydantic field and you annotate it in the function just to get tooling support (editor, mypy, etc.).

### Return a Response directly { #return-a-response-directly }

The most common case is [returning a Response directly, see the advanced docs](https://fastapi.tiangolo.com/tutorial/.advanced/response-directly/).

```python
from fastapi import FastAPI, Response
from fastapi.responses import JSONResponse, RedirectResponse

app = FastAPI()

@app.get("/portal")
async def get_portal(teleport: bool = False) -> Response:
    if teleport:
        return RedirectResponse(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    return JSONResponse(content={"message": "Here's your interdimensional portal."})
```

FastAPI handles this simple case automatically, because the return type annotation is `Response` (or a subclass of it).

The tools will also be happy, because `RedirectResponse` and `JSONResponse` are both subclasses of `Response`, so the type annotation is correct.

### Annotate a Response subclass { #annotate-a-response-subclass }

You can also use a subclass of `Response` in the type annotation:

```python
from fastapi import FastAPI
from fastapi.responses import RedirectResponse

app = FastAPI()

@app.get("/teleport")
async def get_teleport() -> RedirectResponse:
    return RedirectResponse(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
```

This also works, because `RedirectResponse` is a subclass of `Response`, and FastAPI handles this simple case automatically.

### Invalid return type annotations { #invalid-return-type-annotations }

But when you return some other arbitrary object (like a database object) that is not a valid Pydantic type and you annotate it as such in the function, FastAPI will try to create a Pydantic response model based on that type annotation and will fail.

The same happens if you have a <dfn title="a union of multiple types means 'any of these types'.">union type</dfn> between multiple types, one or more of which are not valid Pydantic types, like this would fail 💥:

```python
from fastapi import FastAPI, Response
from fastapi.responses import RedirectResponse

app = FastAPI()

@app.get("/portal")
async def get_portal(teleport: bool = False) -> Response | dict:
    if teleport:
        return RedirectResponse(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    return {"message": "Here's your interdimensional portal."}
```

...it fails because that type annotation is not a Pydantic type, and it's not just a single `Response` class or subclass, but a union type of `Response` and `dict` (either one).

### Disable response model { #disable-response-model }

Continuing with the example above, you might not want FastAPI to perform the default data validation, documentation, filtering, etc.

But you might still want to keep the return type annotation on the function to get editor and type checker (like mypy) support.

In that case, you can disable response model generation by setting `response_model=None`:

```python
from fastapi import FastAPI, Response
from fastapi.responses import RedirectResponse

app = FastAPI()

@app.get("/portal", response_model=None)
async def get_portal(teleport: bool = False) -> Response | dict:
    if teleport:
        return RedirectResponse(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
    return {"message": "Here's your interdimensional portal."}
```

This will make FastAPI skip response model generation, so you can use any return type annotation you need without affecting your FastAPI app. 🤓

## Response model encoding parameters { #response-model-encoding-parameters }

Your response model could have default values, like:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float = 10.5
    tags: list[str] = []

items = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The bartenders", "price": 62, "tax": 20.2},
    "baz": {"name": "Baz", "description": None, "price": 50.2, "tax": 10.5, "tags": []},
}

@app.get("/items/{item_id}", response_model=Item, response_model_exclude_unset=True)
async def read_item(item_id: str):
    return items[item_id]
```

* `description: Union[str, None] = None` (or `str | None = None` in Python 3.10) has a default of `None`.
* `tax: float = 10.5` has a default of `10.5`.
* `tags: List[str] = []` has a default of an empty list: `[]`.

But you might want to omit those default values from the result if they were not actually stored.

For example, if you have a model with many optional attributes saved in a NoSQL database, but you don't want to send a very long JSON response full of default values.

### Use the `response_model_exclude_unset` parameter { #use-the-response-model-exclude-unset-parameter }

You can set the *path operation decorator* parameter `response_model_exclude_unset=True`:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float = 10.5
    tags: list[str] = []

items = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The bartenders", "price": 62, "tax": 20.2},
    "baz": {"name": "Baz", "description": None, "price": 50.2, "tax": 10.5, "tags": []},
}

@app.get("/items/{item_id}", response_model=Item, response_model_exclude_unset=True)
async def read_item(item_id: str):
    return items[item_id]
```

Then the response will not include those default values, only the values actually set.

So, if you request the item with ID `foo` from that *path operation*, the response (excluding default values) will be:

```JSON
{
    "name": "Foo",
    "price": 50.2
}
```

> **Note**
>
>
> You can also use:
>
> * `response_model_exclude_defaults=True`
> * `response_model_exclude_none=True`
>
> See the explanation of `exclude_defaults` and `exclude_none` in the [Pydantic docs](https://pydantic.dev/docs/validation/latest/concepts/serialization/#excluding-and-including-fields-based-on-their-value).
>

#### Data with values for fields with defaults { #data-with-values-for-fields-with-defaults }

But, if your data has actual values in model fields that have default values, for example the item with ID `bar`:

<!-- fmt:off -->
```Python hl_lines="3  5"
{
    "name": "Bar",
    "description": "The bartenders",
    "price": 62,
    "tax": 20.2
}
```
<!-- fmt:on -->

those values will be included in the response.

#### Data with the same values as the defaults { #data-with-the-same-values-as-the-defaults }

If the data has values that are the same as the default values, for example the item with ID `baz`:

<!-- fmt:off -->
```Python hl_lines="3  5-6"
{
    "name": "Baz",
    "description": None,
    "price": 50.2,
    "tax": 10.5,
    "tags": []
}
```
<!-- fmt:on -->

FastAPI is smart enough (actually, Pydantic is smart enough) to realize that even though `description`, `tax` and `tags` have the same values as the defaults, they were explicitly set (not taken from the defaults).

So, they will be included in the JSON response.

> **Tip**
>
>
> Notice that the default values can be any value, not just `None`.
>
> They could be a list (`[]`), a `float` with a value of `10.5`, etc.
>

### `response_model_include` and `response_model_exclude` { #response-model-include-and-response-model-exclude }

You can also use the *path operation decorator*'s `response_model_include` and `response_model_exclude` parameters.

They receive a `set` of attribute names as `str`s, to include (ignoring the rest) or exclude (including the rest) those attributes.

This can be a shortcut when you have a single Pydantic model and you want to remove some data from the output.

> **Tip**
>
>
> But it's still recommended to use the ideas above, with multiple classes, instead of these parameters.
>
> Because even if you omit some attributes using `response_model_include` or `response_model_exclude`, the JSON Schema generated for your app in OpenAPI (and the docs) will still be the complete model.
>
> The same applies to the similar `response_model_by_alias`.
>

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float = 10.5

items = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The Bar fighters", "price": 62, "tax": 20.2},
    "baz": {
        "name": "Baz",
        "description": "There goes my baz",
        "price": 50.2,
        "tax": 10.5,
    },
}

@app.get(
    "/items/{item_id}/name",
    response_model=Item,
    response_model_include={"name", "description"},
)
async def read_item_name(item_id: str):
    return items[item_id]

@app.get("/items/{item_id}/public", response_model=Item, response_model_exclude={"tax"})
async def read_item_public_data(item_id: str):
    return items[item_id]
```

> **Tip**
>
>
> The `{"name", "description"}` syntax creates a `set` with those two values.
>
> It's equivalent to `set(["name", "description"])`.
>

#### Using lists instead of sets { #using-lists-instead-of-sets }

If you forget to use a `set` and use a `list` or `tuple` instead, FastAPI will still convert it to a `set` and it will work:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float = 10.5

items = {
    "foo": {"name": "Foo", "price": 50.2},
    "bar": {"name": "Bar", "description": "The Bar fighters", "price": 62, "tax": 20.2},
    "baz": {
        "name": "Baz",
        "description": "There goes my baz",
        "price": 50.2,
        "tax": 10.5,
    },
}

@app.get(
    "/items/{item_id}/name",
    response_model=Item,
    response_model_include=["name", "description"],
)
async def read_item_name(item_id: str):
    return items[item_id]

@app.get("/items/{item_id}/public", response_model=Item, response_model_exclude=["tax"])
async def read_item_public_data(item_id: str):
    return items[item_id]
```

## Recap { #recap }

Use the *path operation decorator* parameter `response_model` to define response models and especially to make sure private data is filtered out.

Use `response_model_exclude_unset` to return only the explicitly set values.

## Summary

In one sentence: **response_model decides what can go out**. Use separate models for input and output, and fields like passwords are kept out by the type declaration, not by manual deletion.
