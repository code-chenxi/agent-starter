# Extending OpenAPI

Learning index: [How-To 05-extending-openapi](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/how-to/extending-openapi/ (MIT license)

## Goals for This Section

- Understand when FastAPI generates OpenAPI and how it is cached: generated on first access and stored in `app.openapi_schema`;
- Be able to override `app.openapi()` to inject custom fields, such as `x-logo`;
- Know which needs should use the built-in parameters (title, description, openapi_tags), and which ones actually require extension.

In some cases, you may need to modify the generated OpenAPI schema.

This section will show how to do that.

## The Normal Flow { #the-normal-flow }

The normal (default) flow is as follows.

The `FastAPI` app (instance) has an `.openapi()` method, which is expected to return the OpenAPI schema.

When the app object is created, a path operation is registered for `/openapi.json` (or the path you set in `openapi_url`).

It simply returns a JSON response whose content is the result of the app's `.openapi()` method.

By default, the `.openapi()` method checks whether the `.openapi_schema` attribute already has content, and if so, returns it directly.

If not, it generates it using the `fastapi.openapi.utils.get_openapi` utility function.

That `get_openapi()` function takes the following parameters:

* `title`: The OpenAPI title, displayed in the documentation.
* `version`: The version of your API, for example `2.5.0`.
* `openapi_version`: The version of the OpenAPI specification used. The default is the latest `3.1.0`.
* `summary`: A short summary of the API.
* `description`: A description of the API, which can contain Markdown and will be shown in the documentation.
* `routes`: The app's routes, from `app.routes`. FastAPI uses them to collect the registered path operations, including those from included routers.

> **Note: Technical Details**
>
>
> `app.routes` is a lower-level route tree. It may contain candidate routes that FastAPI uses internally for included routers, not just the final `APIRoute` objects.
>
> You can still pass `app.routes` to `get_openapi()`. FastAPI will traverse this route tree to collect the path operations that actually take effect.

> **Note: Note**
>
>
> The `summary` parameter is only available in OpenAPI 3.1.0 and later, supported by FastAPI 0.99.0 and above.

## Override the Defaults { #override-the-defaults }

Based on the above, you can use the same utility function to generate the OpenAPI schema and override parts of it as needed.

For example, let's add [ReDoc's OpenAPI extension to include a custom logo](https://github.com/Redocly/redoc/blob/main/docs/redoc-vendor-extensions.md#x-logo).

### Normal **FastAPI** { #normal-fastapi }

First, write your **FastAPI** app as usual:

```python
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

app = FastAPI()


@app.get("/items/")
async def read_items():
    return [{"name": "Foo"}]


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Custom title",
        version="2.5.0",
        summary="This is a very custom OpenAPI schema",
        description="Here's a longer description of the custom **OpenAPI** schema",
        routes=app.routes,
    )
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
```

### Generate the OpenAPI Schema { #generate-the-openapi-schema }

Then, use the same utility function in a `custom_openapi()` function to generate the OpenAPI schema:

```python
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

app = FastAPI()


@app.get("/items/")
async def read_items():
    return [{"name": "Foo"}]


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Custom title",
        version="2.5.0",
        summary="This is a very custom OpenAPI schema",
        description="Here's a longer description of the custom **OpenAPI** schema",
        routes=app.routes,
    )
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
```

### Modify the OpenAPI Schema { #modify-the-openapi-schema }

Now you can add the ReDoc extension, putting a custom `x-logo` into the `info` "object" of the OpenAPI schema:

```python
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

app = FastAPI()


@app.get("/items/")
async def read_items():
    return [{"name": "Foo"}]


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Custom title",
        version="2.5.0",
        summary="This is a very custom OpenAPI schema",
        description="Here's a longer description of the custom **OpenAPI** schema",
        routes=app.routes,
    )
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
```

### Cache the OpenAPI Schema { #cache-the-openapi-schema }

You can treat the `.openapi_schema` attribute as a "cache" for storing the generated schema.

That way, the app doesn't have to regenerate the schema every time the API documentation is opened.

It is generated only once, and subsequent requests will all use the same cached schema.

```python
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

app = FastAPI()


@app.get("/items/")
async def read_items():
    return [{"name": "Foo"}]


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Custom title",
        version="2.5.0",
        summary="This is a very custom OpenAPI schema",
        description="Here's a longer description of the custom **OpenAPI** schema",
        routes=app.routes,
    )
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
```

### Override the Method { #override-the-method }

Now you can replace the `.openapi()` method with your new function.

```python
from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

app = FastAPI()


@app.get("/items/")
async def read_items():
    return [{"name": "Foo"}]


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Custom title",
        version="2.5.0",
        summary="This is a very custom OpenAPI schema",
        description="Here's a longer description of the custom **OpenAPI** schema",
        routes=app.routes,
    )
    openapi_schema["info"]["x-logo"] = {
        "url": "https://fastapi.tiangolo.com/img/logo-margin/logo-teal.png"
    }
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi
```

### Check It { #check-it }

When you visit [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc), you will see that your custom logo is used (in this example, the **FastAPI** logo):

![ReDoc documentation page showing the custom logo](https://fastapi.tiangolo.com/img/tutorial/extending-openapi/image01.png)
