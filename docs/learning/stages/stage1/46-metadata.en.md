# Metadata and Docs URLs: Making the API Docs Professional

Learning index: [Tutorial - User Guide 46-metadata](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/metadata/ (MIT license)

## Goals for This Section

- Be able to configure the `FastAPI` constructor parameters (`title`/`description`/`version`)
- Know the three URLs `/docs`, `/redoc`, and `/openapi.json`
- Be able to use `openapi_tags` to write descriptions for groups

You can customize several metadata configurations in your **FastAPI** application.

## Metadata for API { #metadata-for-api }

You can set the following fields that are used in the OpenAPI specification and in the automatic API docs UIs:

| Parameter | Type | Description |
|------------|------|-------------|
| `title` | `str` | The title of the API. |
| `summary` | `str` | A short summary of the API. <small>Available since OpenAPI 3.1.0 and FastAPI 0.99.0.</small> |
| `description` | `str` | A short description of the API. It can use Markdown. |
| `version` | `str` | The version of the API. This is the version of your own application, not of OpenAPI. For example `2.5.0`. |
| `terms_of_service` | `str` | A URL to the Terms of Service for the API. If provided, this must be a URL. |
| `contact` | `dict` | The contact information for the exposed API. It can contain several fields.<details><summary><code>contact</code> fields</summary><table><thead><tr><th>Parameter</th><th>Type</th><th>Description</th></tr></thead><tbody><tr><td><code>name</code></td><td><code>str</code></td><td>The identifying name of the contact person/organization.</td></tr><tr><td><code>url</code></td><td><code>str</code></td><td>The URL pointing to the contact information. This must be in the format of a URL.</td></tr><tr><td><code>email</code></td><td><code>str</code></td><td>The email address of the contact person/organization. This must be in the format of an email address.</td></tr></tbody></table></details> |
| `license_info` | `dict` | The license information for the exposed API. It can contain several fields.<details><summary><code>license_info</code> fields</summary><table><thead><tr><th>Parameter</th><th>Type</th><th>Description</th></tr></thead><tbody><tr><td><code>name</code></td><td><code>str</code></td><td><strong>Required</strong> (if <code>license_info</code> is set). The license name used for the API.</td></tr><tr><td><code>identifier</code></td><td><code>str</code></td><td>An [SPDX](https://spdx.org/licenses/) license expression for the API. The <code>identifier</code> field is mutually exclusive with the <code>url</code> field.<small>Available since OpenAPI 3.1.0 and FastAPI 0.99.0.</small></td></tr><tr><td><code>url</code></td><td><code>str</code></td><td>A URL to the license used for the API. This must be in the format of a URL.</td></tr></tbody></table></details> |

You can set them like this:

```python
from fastapi import FastAPI

description = """
ChimichangApp API helps you do awesome stuff. 🚀

### Items

You can **read items**.

### Users

You will be able to:

* **Create users** (_not implemented_).
* **Read users** (_not implemented_).
"""

app = FastAPI(
    title="ChimichangApp",
    description=description,
    summary="Deadpool's favorite app. Nuff said.",
    version="0.0.1",
    terms_of_service="http://example.com/terms/",
    contact={
        "name": "Deadpoolio the Amazing",
        "url": "http://x-force.example.com/contact/",
        "email": "dp@x-force.example.com",
    },
    license_info={
        "name": "Apache 2.0",
        "url": "https://www.apache.org/licenses/LICENSE-2.0.html",
    },
)

@app.get("/items/")
async def read_items():
    return [{"name": "Katana"}]
```
> **Tip: Tip**
>
>
> You can write Markdown in the `description` field, and it will be rendered in the output.
>

With this, the automatic API docs would look like:

![Swagger UI: application metadata display](assets/46-metadata-official-image01.png)

## License Identifier { #license-identifier }

Since OpenAPI 3.1.0 and FastAPI 0.99.0, you can also use `identifier` instead of `url` in `license_info`.

For example:

```python
from fastapi import FastAPI

description = """
ChimichangApp API helps you do awesome stuff. 🚀

### Items

You can **read items**.

### Users

You will be able to:

* **Create users** (_not implemented_).
* **Read users** (_not implemented_).
"""

app = FastAPI(
    title="ChimichangApp",
    description=description,
    summary="Deadpool's favorite app. Nuff said.",
    version="0.0.1",
    terms_of_service="http://example.com/terms/",
    contact={
        "name": "Deadpoolio the Amazing",
        "url": "http://x-force.example.com/contact/",
        "email": "dp@x-force.example.com",
    },
    license_info={
        "name": "Apache 2.0",
        "identifier": "Apache-2.0",
    },
)

@app.get("/items/")
async def read_items():
    return [{"name": "Katana"}]
```
## Metadata for Tags { #metadata-for-tags }

You can also add additional metadata for the different tags used to group your *path operations* with the parameter `openapi_tags`.

It takes a list containing one dictionary for each tag.

Each dictionary can contain:

* `name` (**required**): a `str` with the same tag name you used in the `tags` parameter in your *path operations* and `APIRouter`s.
* `description`: a `str` with a short description for the tag. It can use Markdown and will be shown in the docs UI.
* `externalDocs`: a `dict` describing external documentation, including:
    * `description`: a `str` with a short description for the external documentation.
    * `url` (**required**): a `str` with the URL for the external documentation.

### Create Metadata for Tags { #create-metadata-for-tags }

Let's try it with `users` and `items` in an example with tags.

Create the tag metadata and pass it to the `openapi_tags` parameter:

```python
from fastapi import FastAPI

tags_metadata = [
    {
        "name": "users",
        "description": "Operations with users. The **login** logic is also here.",
    },
    {
        "name": "items",
        "description": "Manage items. So _fancy_ they have their own docs.",
        "externalDocs": {
            "description": "Items external docs",
            "url": "https://fastapi.tiangolo.com/",
        },
    },
]

app = FastAPI(openapi_tags=tags_metadata)

@app.get("/users/", tags=["users"])
async def get_users():
    return [{"name": "Harry"}, {"name": "Ron"}]

@app.get("/items/", tags=["items"])
async def get_items():
    return [{"name": "wand"}, {"name": "flying broom"}]
```
Note that you can use Markdown inside of the descriptions, for example, "login" will be shown in bold (**login**) and "fancy" will be shown in italics (_fancy_).

> **Tip: Tip**
>
>
> You don't have to add metadata for all the tags you use.
>

### Use Your Tags { #use-your-tags }

Use the `tags` parameter with your *path operations* (and `APIRouter`s) to assign them to different tags:

```python
from fastapi import FastAPI

tags_metadata = [
    {
        "name": "users",
        "description": "Operations with users. The **login** logic is also here.",
    },
    {
        "name": "items",
        "description": "Manage items. So _fancy_ they have their own docs.",
        "externalDocs": {
            "description": "Items external docs",
            "url": "https://fastapi.tiangolo.com/",
        },
    },
]

app = FastAPI(openapi_tags=tags_metadata)

@app.get("/users/", tags=["users"])
async def get_users():
    return [{"name": "Harry"}, {"name": "Ron"}]

@app.get("/items/", tags=["items"])
async def get_items():
    return [{"name": "wand"}, {"name": "flying broom"}]
```
> **Note: Note**
>
>
> Read more about tags in [Path Operation Configuration](https://fastapi.tiangolo.com/tutorial/path-operation-configuration/#tags).
>

### Check the Docs { #check-the-docs }

If you check the docs now, they will show all the additional metadata:

![Swagger UI: tag metadata and order](assets/46-metadata-official-image02.png)

### Order of Tags { #order-of-tags }

The order of each tag metadata dictionary also defines the order shown in the documentation UI.

For example, even though alphabetically `users` comes after `items`, it will be shown first, because we added its metadata as the first dictionary in the list.

## OpenAPI URL { #openapi-url }

By default, the OpenAPI schema is served at `/openapi.json`.

But you can configure it with the parameter `openapi_url`.

For example, to set it to be served at `/api/v1/openapi.json`:

```python
from fastapi import FastAPI

app = FastAPI(openapi_url="/api/v1/openapi.json")

@app.get("/items/")
async def read_items():
    return [{"name": "Foo"}]
```
If you want to disable the OpenAPI schema completely, you can set `openapi_url=None`, and that will also disable the documentation user interfaces that use it.

## Docs URLs { #docs-urls }

You can configure the two documentation user interfaces, including:

* **Swagger UI**: served at `/docs`.
    * You can set its URL with the parameter `docs_url`.
    * You can disable it by setting `docs_url=None`.
* **ReDoc**: served at `/redoc`.
    * You can set its URL with the parameter `redoc_url`.
    * You can disable it by setting `redoc_url=None`.

For example, to set Swagger UI to be served at `/documentation` and disable ReDoc:

```python
from fastapi import FastAPI

app = FastAPI(docs_url="/documentation", redoc_url=None)

@app.get("/items/")
async def read_items():
    return [{"name": "Foo"}]
```
## Summary

In one sentence: **metadata goes in the `FastAPI()` constructor, and the docs become professional automatically**. The three URLs are `/docs`, `/redoc`, and `/openapi.json`, and they can be turned off in production.
