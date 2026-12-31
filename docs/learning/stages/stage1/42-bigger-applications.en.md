# Bigger Applications: Splitting by Module with APIRouter ⭐

Learning index: [Tutorial - User Guide 42-bigger-applications](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/bigger-applications/ (MIT license)

## Goals for This Section

- Be able to split a multi-file application into an `app` package, a `routers` subpackage, `internal`, and similar structure.
- Be able to declare path operations in a module with `APIRouter`, configuring `prefix`, `tags`, `dependencies`, and `responses`.
- Be able to mount a router back into the main application with `include_router`, and include the same router multiple times with different prefixes.
- Know how relative and absolute imports are written, and import submodules to avoid name collisions between multiple `router`s.

If you are building an application or a web API, it's rarely the case that you can put everything in a single file.

**FastAPI** provides a convenient tool to structure your application while keeping all the flexibility.

> **Note: Note**
>
>
> If you come from Flask, this would be the equivalent of Flask's Blueprints.
>

## An Example File Structure { #an-example-file-structure }

Let's say you have a file structure like this:

```
.
├── app
│   ├── __init__.py
│   ├── main.py
│   ├── dependencies.py
│   └── routers
│   │   ├── __init__.py
│   │   ├── items.py
│   │   └── users.py
│   └── internal
│       ├── __init__.py
│       └── admin.py
```
> **Tip: Tip**
>
>
> There are several `__init__.py` files: one in each directory or subdirectory.
>
> This is what allows importing code from one file to another.
>
> For example, in `app/main.py` you could have a line like:
>
> ```
> from app.routers import items
> ```
>

* The `app` directory contains everything. And it has an empty file `app/__init__.py`, so it is a "Python package" (a collection of "Python modules"): `app`.
* It contains a file `app/main.py`. As it is inside a Python package (a directory with a file `__init__.py`), it is a "module" of that package: `app.main`.
* There's also a file `app/dependencies.py`, like `app/main.py`, it is a "module": `app.dependencies`.
* There's a subdirectory `app/routers/` with another `__init__.py` file, so it is a "Python subpackage": `app.routers`.
* The file `app/routers/items.py` is inside the package `app/routers/`, so it is a submodule: `app.routers.items`.
* The same for `app/routers/users.py`, it's another submodule: `app.routers.users`.
* There's also a subdirectory `app/internal/` with another `__init__.py` file, so it's another "Python subpackage": `app.internal`.
* `app/internal/admin.py` is another submodule: `app.internal.admin`.

![Python package structure: the app package with subpackages and modules](assets/42-bigger-applications-official-package.png)

The same file structure with comments:

```bash
.
├── app                  # "app" is a Python package
│   ├── __init__.py      # this file makes "app" a Python package
│   ├── main.py          # "main" module, e.g. import app.main
│   ├── dependencies.py  # "dependencies" module, e.g. import app.dependencies
│   └── routers          # "routers" is a "Python subpackage"
│   │   ├── __init__.py  # makes "routers" a "Python subpackage"
│   │   ├── items.py     # "items" submodule, e.g. import app.routers.items
│   │   └── users.py     # "users" submodule, e.g. import app.routers.users
│   └── internal         # "internal" is a "Python subpackage"
│       ├── __init__.py  # makes "internal" a "Python subpackage"
│       └── admin.py     # "admin" submodule, e.g. import app.internal.admin
```
## `APIRouter` { #apirouter }

Let's say the file dedicated only to handling users is the submodule at `/app/routers/users.py`.

You want to have the *path operations* related to users separate from the rest of the code, to keep it organized.

But it's still part of the same **FastAPI** application / web API (it's part of the same "Python package").

You can create the *path operations* for that module using `APIRouter`.

### Import `APIRouter` { #import-apirouter }

You import it and create an "instance" the same way you would with the `FastAPI` class:

```python
from fastapi import APIRouter

router = APIRouter()

@router.get("/users/", tags=["users"])
async def read_users():
    return [{"username": "Rick"}, {"username": "Morty"}]

@router.get("/users/me", tags=["users"])
async def read_user_me():
    return {"username": "fakecurrentuser"}

@router.get("/users/{username}", tags=["users"])
async def read_user(username: str):
    return {"username": username}
```
### *Path Operations* with `APIRouter` { #path-operations-with-apirouter }

Then you use it to declare your *path operations*.

The same way as with the `FastAPI` class:

```python
from fastapi import APIRouter

router = APIRouter()

@router.get("/users/", tags=["users"])
async def read_users():
    return [{"username": "Rick"}, {"username": "Morty"}]

@router.get("/users/me", tags=["users"])
async def read_user_me():
    return {"username": "fakecurrentuser"}

@router.get("/users/{username}", tags=["users"])
async def read_user(username: str):
    return {"username": username}
```
You can think of `APIRouter` as a "mini `FastAPI`" class.

All the same options are supported.

All the same `parameters`, `responses`, `dependencies`, `tags`, etc.

> **Tip: Tip**
>
>
> In this example, the variable is called `router`, but you can name it however you want.
>

We will include this `APIRouter` in the main `FastAPI` app, but first, let's check dependencies and another `APIRouter`.

## Dependencies { #dependencies }

We will see that we will need some dependencies used in several places of the application.

So we put them in their own `dependencies` module (`app/dependencies.py`).

We will use a simple dependency to read a custom `X-Token` header:

```python
from typing import Annotated

from fastapi import Header, HTTPException

async def get_token_header(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")

async def get_query_token(token: str):
    if token != "jessica":
        raise HTTPException(status_code=400, detail="No Jessica token provided")
```
> **Tip: Tip**
>
>
> We are using a fake header to simplify the example.
>
> But in real cases, you would get more benefits using the integrated [security utilities](https://fastapi.tiangolo.com/tutorial/security/index/).
>

## Another Module with `APIRouter` { #another-module-with-apirouter }

Let's say you have the endpoints dedicated to handling "items" in your application in the module at `app/routers/items.py`.

You would have the *path operations*:

* `/items/`
* `/items/{item_id}`

It's the same structure as `app/routers/users.py`.

But we want to be smarter and simplify the code a bit.

We know that all the *path operations* in this module would have the same:

* Path `prefix`: `/items`.
* `tags`: (a single tag `items`).
* Additional `responses`.
* `dependencies`: they all require the `X-Token` dependency we created.

So we can add all that to the `APIRouter` instead of adding it to each *path operation*.

```python
from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import get_token_header

router = APIRouter(
    prefix="/items",
    tags=["items"],
    dependencies=[Depends(get_token_header)],
    responses={404: {"description": "Not found"}},
)

fake_items_db = {"plumbus": {"name": "Plumbus"}, "gun": {"name": "Portal Gun"}}

@router.get("/")
async def read_items():
    return fake_items_db

@router.get("/{item_id}")
async def read_item(item_id: str):
    if item_id not in fake_items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"name": fake_items_db[item_id]["name"], "item_id": item_id}

@router.put(
    "/{item_id}",
    tags=["custom"],
    responses={403: {"description": "Operation forbidden"}},
)
async def update_item(item_id: str):
    if item_id != "plumbus":
        raise HTTPException(
            status_code=403, detail="You can only update the item: plumbus"
        )
    return {"item_id": item_id, "name": "The great Plumbus"}
```
As each *path operation* path has to start with a `/`, like:

```Python hl_lines="1"
@router.get("/{item_id}")
async def read_item(item_id: str): ...
```
...the prefix must not include a trailing `/`.

So in this case, the prefix is `/items`.

We can also add a list of `tags` and additional `responses` that will be applied to all the *path operations* included in this router.

And we can add a list of `dependencies` that will be added to all the *path operations* in the router and will be executed/solved for each request to them.

> **Tip: Tip**
>
>
> Note that, similar to [dependencies in *path operation decorators*](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-in-path-operation-decorators/), no value will be passed to your *path operation functions*.
>

The final result is that the item-related paths are now:

* `/items/`
* `/items/{item_id}`

...as we intended.

* They will be tagged with a list of tags containing a single string `"items"`.
    * These "tags" are especially useful for the automatic interactive documentation systems (using OpenAPI).
* All the *path operations* will include the predefined `responses`.
* All these *path operations* will compute/execute the list of `dependencies` before themselves.
    * If you declare dependencies also in a specific *path operation*, **they will also be executed**.
    * The router dependencies are executed first, then the [`dependencies` in the decorator](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-in-path-operation-decorators/), then the normal parameter dependencies.
    * You can also add [`Security` dependencies with `scopes`](https://fastapi.tiangolo.com/tutorial/.advanced/security/oauth2-scopes/).

> **Tip: Tip**
>
>
> Having `dependencies` in the `APIRouter` can be used, for example, to require authentication for a whole group of *path operations*. Even if they are not added to each one individually.
>

> **Tip: Tip**
>
>
> The `prefix`, `tags`, `responses`, and `dependencies` parameters are just (as in many other cases) a **FastAPI** feature to help you avoid code duplication.
>

### Import the Dependencies { #import-the-dependencies }

This code is in the module `app.routers.items`, file `app/routers/items.py`.

We need to get the dependency function from the module `app.dependencies`, file `app/dependencies.py`.

So, we use a relative import for the dependencies with `..`:

```python
from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import get_token_header

router = APIRouter(
    prefix="/items",
    tags=["items"],
    dependencies=[Depends(get_token_header)],
    responses={404: {"description": "Not found"}},
)

fake_items_db = {"plumbus": {"name": "Plumbus"}, "gun": {"name": "Portal Gun"}}

@router.get("/")
async def read_items():
    return fake_items_db

@router.get("/{item_id}")
async def read_item(item_id: str):
    if item_id not in fake_items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"name": fake_items_db[item_id]["name"], "item_id": item_id}

@router.put(
    "/{item_id}",
    tags=["custom"],
    responses={403: {"description": "Operation forbidden"}},
)
async def update_item(item_id: str):
    if item_id != "plumbus":
        raise HTTPException(
            status_code=403, detail="You can only update the item: plumbus"
        )
    return {"item_id": item_id, "name": "The great Plumbus"}
```
#### How Relative Imports Work { #how-relative-imports-work }

> **Tip: Tip**
>
>
> If you know perfectly how imports work, continue with the next section below.
>

A single dot `.`, like:

```Python
from .dependencies import get_token_header
```
means:

* Start from the same package that this module is in (the directory `app/routers/`, for the file `app/routers/items.py`)...
* Find the module `dependencies` (an imaginary file at `app/routers/dependencies.py`)...
* And from it, import the function `get_token_header`.

But that file doesn't exist, our dependencies are in the file `app/dependencies.py`.

Remember how our program/file structure looks:

![Python package structure: the app package with subpackages and modules](assets/42-bigger-applications-official-package.png)

---

Two dots `..`, like:

```Python
from ..dependencies import get_token_header
```
mean:

* Start from the same package that this module is in (the directory `app/routers/`, for the file `app/routers/items.py`)...
* Go to the parent package (the directory `app/`)...
* In that parent package, find the module `dependencies` (the file at `app/dependencies.py`)...
* And from it, import the function `get_token_header`.

That works! 🎉

---

Similarly, if we used three dots `...`, like:

```Python
from ...dependencies import get_token_header
```
that would mean:

* Start from the same package that this module is in (the directory `app/routers/`, for the file `app/routers/items.py`)...
* Go to the parent package (the directory `app/`)...
* Then go to the parent of that package (that parent doesn't exist, `app` is already the top package 😱)...
* In that parent package, find the module `dependencies` (the file at `app/dependencies.py`)...
* And from it, import the function `get_token_header`.

That would refer to a package one level up from `app/`, with its own `__init__.py` file, etc. But we don't have that package. So, that would raise an error in our example. 🚨

But now you know how it works, so you can use relative imports in your own applications, no matter how complex they are. 🤓

### Add Some Custom `tags`, `responses`, and `dependencies` { #add-some-custom-tags-responses-and-dependencies }

We are not going to add the prefix `/items` or `tags=["items"]` to each *path operation* because we added them to the `APIRouter`.

But we can still add *more* `tags` that will be applied to a specific *path operation*, and some additional `responses` specific to that *path operation*:

```python
from fastapi import APIRouter, Depends, HTTPException

from ..dependencies import get_token_header

router = APIRouter(
    prefix="/items",
    tags=["items"],
    dependencies=[Depends(get_token_header)],
    responses={404: {"description": "Not found"}},
)

fake_items_db = {"plumbus": {"name": "Plumbus"}, "gun": {"name": "Portal Gun"}}

@router.get("/")
async def read_items():
    return fake_items_db

@router.get("/{item_id}")
async def read_item(item_id: str):
    if item_id not in fake_items_db:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"name": fake_items_db[item_id]["name"], "item_id": item_id}

@router.put(
    "/{item_id}",
    tags=["custom"],
    responses={403: {"description": "Operation forbidden"}},
)
async def update_item(item_id: str):
    if item_id != "plumbus":
        raise HTTPException(
            status_code=403, detail="You can only update the item: plumbus"
        )
    return {"item_id": item_id, "name": "The great Plumbus"}
```
> **Tip: Tip**
>
>
> The last *path operation* will include the combination of tags: `["items", "custom"]`.
>
> And in the docs it will have two responses, one for `404` and one for `403`.
>

## The Main `FastAPI` { #the-main-fastapi }

Now, let's see the module at `app/main.py`.

Here you import and use the `FastAPI` class.

This will be the main file in your application that ties everything together.

And as most of your logic now lives in its own specific modules, the main file will be very simple.

### Import `FastAPI` { #import-fastapi }

You import and create a `FastAPI` class as normal.

We can even declare [global dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/global-dependencies/), that will be combined with the dependencies of each `APIRouter`:

```python
from fastapi import Depends, FastAPI

from .dependencies import get_query_token, get_token_header
from .internal import admin
from .routers import items, users

app = FastAPI(dependencies=[Depends(get_query_token)])

app.include_router(users.router)
app.include_router(items.router)
app.include_router(
    admin.router,
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_token_header)],
    responses={418: {"description": "I'm a teapot"}},
)

@app.get("/")
async def root():
    return {"message": "Hello Bigger Applications!"}
```
### Import the `APIRouter`s { #import-the-apirouter }

Now we import the other submodules with the `APIRouter`s:

```python
from fastapi import Depends, FastAPI

from .dependencies import get_query_token, get_token_header
from .internal import admin
from .routers import items, users

app = FastAPI(dependencies=[Depends(get_query_token)])

app.include_router(users.router)
app.include_router(items.router)
app.include_router(
    admin.router,
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_token_header)],
    responses={418: {"description": "I'm a teapot"}},
)

@app.get("/")
async def root():
    return {"message": "Hello Bigger Applications!"}
```
As the files `app/routers/users.py` and `app/routers/items.py` are submodules of the same Python package `app`, we can use a single dot `.` to import them with "relative imports".

### How the Importing Works { #how-the-importing-works }

This code:

```Python
from .routers import items, users
```
means:

* Start from the same package that this module is in (the directory `app/`, for the file `app/main.py`)...
* Look for the subpackage `routers` (the directory at `app/routers/`)...
* From that package, import the submodules `items` (the file at `app/routers/items.py`) and `users` (the file at `app/routers/users.py`)...

The `items` module will have a variable `router` (`items.router`). This is the same variable we created in the file `app/routers/items.py`, it is an `APIRouter` object.

And then we do the same with the `users` module.

We could also import them like this:

```Python
from app.routers import items, users
```
> **Note: Note**
>
>
> The first version is a "relative import":
>
> ```Python
> from .routers import items, users
> ```
>
> The second version is an "absolute import":
>
> ```Python
> from app.routers import items, users
> ```
>
> To learn more about Python packages and modules, check the [official Python docs about Modules](https://docs.python.org/3/tutorial/modules.html).
>

### Avoid Name Collisions { #avoid-name-collisions }

We import the `items` submodule directly, instead of just importing its `router` variable.

This is because we also have another variable called `router` in the `users` submodule.

If we imported them one after the other, like:

```Python
from .routers.items import router
from .routers.users import router
```
the `router` from `users` would override the one from `items`, and we wouldn't be able to use both at the same time.

So, to be able to use them in the same file, we import the submodules directly:

```python
from fastapi import Depends, FastAPI

from .dependencies import get_query_token, get_token_header
from .internal import admin
from .routers import items, users

app = FastAPI(dependencies=[Depends(get_query_token)])

app.include_router(users.router)
app.include_router(items.router)
app.include_router(
    admin.router,
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_token_header)],
    responses={418: {"description": "I'm a teapot"}},
)

@app.get("/")
async def root():
    return {"message": "Hello Bigger Applications!"}
```
### Include the `APIRouter`s for `users` and `items` { #include-the-apirouters-for-users-and-items }

Now, let's include the `router`s from the `users` and `items` submodules.

```python
from fastapi import Depends, FastAPI

from .dependencies import get_query_token, get_token_header
from .internal import admin
from .routers import items, users

app = FastAPI(dependencies=[Depends(get_query_token)])

app.include_router(users.router)
app.include_router(items.router)
app.include_router(
    admin.router,
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_token_header)],
    responses={418: {"description": "I'm a teapot"}},
)

@app.get("/")
async def root():
    return {"message": "Hello Bigger Applications!"}
```
> **Note: Note**
>
>
> `users.router` contains the `APIRouter` in the file `app/routers/users.py`.
>
> `items.router` contains the `APIRouter` in the file `app/routers/items.py`.
>

With `app.include_router()` we can add each `APIRouter` to the main `FastAPI` application.

It will include all the routes from that router as part of it.

> **Note: Technical Details**
>
>
> When including a router in the main app, FastAPI keeps the original `APIRouter` and its `APIRoute`s active.
>
> This means custom `APIRouter` and `APIRoute` subclasses can still participate after being included.
>

> **Tip: Tip**
>
>
> You don't have to worry about performance when including routers.
>
> This is designed to be lightweight and to avoid adding overhead to each request.
>
> So, it won't affect performance. ⚡
>

### Include an `APIRouter` with a Custom `prefix`, `tags`, `responses`, and `dependencies` { #include-an-apirouter-with-a-custom-prefix-tags-responses-and-dependencies }

Now, let's say your organization gave you the file `app/internal/admin.py`.

It contains an `APIRouter` with some admin *path operations* that your organization shares between multiple projects.

For this example, it will be very simple. But let's say that, as it is shared with other projects in the organization, we cannot modify it to add the `prefix`, `dependencies`, `tags`, etc. directly to the `APIRouter`:

```python
from fastapi import APIRouter

router = APIRouter()

@router.post("/")
async def update_admin():
    return {"message": "Admin getting schwifty"}
```
But we still want to set a custom `prefix` when including the `APIRouter`, so all its *path operations* start with `/admin`, we want to protect it with the `dependencies` we already have in this project, and we want it to include `tags` and `responses`.

We can declare all that by passing those parameters to `app.include_router()`, without having to modify the original `APIRouter`:

```python
from fastapi import Depends, FastAPI

from .dependencies import get_query_token, get_token_header
from .internal import admin
from .routers import items, users

app = FastAPI(dependencies=[Depends(get_query_token)])

app.include_router(users.router)
app.include_router(items.router)
app.include_router(
    admin.router,
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_token_header)],
    responses={418: {"description": "I'm a teapot"}},
)

@app.get("/")
async def root():
    return {"message": "Hello Bigger Applications!"}
```
This way, the original `APIRouter` will remain untouched, so we can still share the same file `app/internal/admin.py` with other projects in the organization.

The result is that, in our application, each *path operation* from the `admin` module will have:

* The `/admin` prefix.
* The `admin` tag.
* The `get_token_header` dependency.
* A `418` response. 🍵

But this will only affect the `APIRouter` in our app, not any other code using it.

So, for example, other projects could use the same `APIRouter` with a different authentication method.

### Include a *Path Operation* { #include-a-path-operation }

We can also add *path operations* directly to the `FastAPI` app.

We do it here... just to show that we can 🤷:

```python
from fastapi import Depends, FastAPI

from .dependencies import get_query_token, get_token_header
from .internal import admin
from .routers import items, users

app = FastAPI(dependencies=[Depends(get_query_token)])

app.include_router(users.router)
app.include_router(items.router)
app.include_router(
    admin.router,
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(get_token_header)],
    responses={418: {"description": "I'm a teapot"}},
)

@app.get("/")
async def root():
    return {"message": "Hello Bigger Applications!"}
```
It will work normally together with all the other *path operations* added with `app.include_router()`.

> **Note: Very Technical Details**
>
>
> **Note**: This is a very technical detail, you might **skip it** entirely.
>
> ---
>
> `APIRouter`s are not "mounted", they are not isolated from the rest of the application.
>
> This is because we want to include their *path operations* in the OpenAPI schema and UI.
>
> FastAPI keeps the original routers and path operations active, and combines the router's prefix, dependencies, tags, responses, and other metadata when handling requests and generating OpenAPI.
>

## Configure the `entrypoint` in `pyproject.toml` { #configure-the-entrypoint-in-pyproject-toml }

As your FastAPI `app` object is in `app/main.py`, you can configure the `entrypoint` in `pyproject.toml` like this:

```toml
[tool.fastapi]
entrypoint = "app.main:app"
```
Equivalent to importing it like this:

```python
from app.main import app
```
This way the `fastapi` command knows where to find your app.

> **Note: Note**
>
>
> You could also pass the path to the command, like:
>
> ```console
> $ uv run fastapi dev app/main.py
> ```
>
> But you would have to remember to pass the correct path every time you call the `fastapi` command.
>
> Also, other tools might not find it, like the [VS Code extension](https://fastapi.tiangolo.com/tutorial/.editor-support/) or [FastAPI Cloud](https://fastapicloud.com), so using the `entrypoint` in `pyproject.toml` is recommended.
>

## Check the Automatic API Docs { #check-the-automatic-api-docs }

Now, run your app:

```console
$ uv run fastapi dev

INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```
And open the docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

You will see the automatic API docs with the correct paths (and prefixes) and correct tags, including the paths from all the submodules:

![Swagger UI: endpoints and tags from all submodules](assets/42-bigger-applications-official-image01.png)

## Include the Same Router Multiple Times with Different `prefix` { #include-the-same-router-multiple-times-with-different-prefix }

You could also use `.include_router()` multiple times on the *same* router with different prefixes.

This could be useful in some scenarios, for example, exposing the same API under different prefixes, say `/api/v1` and `/api/latest`.

This is an advanced usage that you might not really need, but it's there in case you do.

## Include an `APIRouter` in Another { #include-an-apirouter-in-another }

The same way you include an `APIRouter` in a `FastAPI` application, you can include an `APIRouter` in another `APIRouter`, with:

```Python
router.include_router(other_router)
```
You can do this before or after including `router` in the `FastAPI` app. FastAPI will still include the *path operations* from `other_router` in routing and OpenAPI.

The same applies to *path operations* added to these routers afterwards. They will also be visible through the previous inclusion.

> **Warning: Technical Details**
>
>
> After including a router, avoid modifying `router.routes` directly. FastAPI treats router inclusion as "live", so the original router and its routes continue to participate in routing and OpenAPI generation.
>
> Use the documented APIs (such as path operation decorators and `.include_router()`) to add routes and routers.
>
> Treat `router.routes` as a lower-level route tree that can contain route definitions and included routers; avoid relying on it as a flat list of final path operations.
>

## Summary

In one sentence: **`APIRouter` splits files by module, and `include_router` mounts them back into the main app**. `prefix`/`tags`/`dependencies` are configured uniformly at the router level.
