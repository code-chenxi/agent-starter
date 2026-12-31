# Settings and Environment Variables ⭐

Learning index: [Advanced User Guide 27-settings](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/settings/ (MIT License)

## Objectives for This Section

- Be able to use pydantic-settings' BaseSettings to read environment variables
- Be able to write the full set: Settings plus get_settings plus Depends
- Know to use lru_cache to cache get_settings and avoid repeatedly reading settings
- Be able to provide settings with a .env file
- Be able to override get_settings in tests to swap in test settings

In many cases, your app may need some external settings or configurations, such as secret keys, database credentials, credentials for email services, etc.

Most of these settings are variable (they may change), such as the database URL. And many may be sensitive, such as secret keys.

Therefore, they are usually provided as environment variables read by the application.

An **environment variable** (also known as an **env var**) is a value that exists outside the Python code, in the operating system, and can be read by your app and other programs.

You can create environment variables for a command when running it. You will see platform-specific commands below.

> **Tip: Tip**
>
>
> Read the [environment variables guide](https://tiangolo.com/guides/environment-variables/) to learn in detail how environment variables work.

## Types and Validation { #types-and-validation }

These environment variables can only handle text strings, because they are outside Python and must be compatible with other programs and the rest of the system (even with different operating systems, such as Linux, Windows, and macOS).

This means that any value read from an environment variable in Python is of type `str`, and any conversion to a different type or any validation must be done in code.

## Pydantic's `Settings` { #pydantic-settings }

Fortunately, Pydantic provides a great tool to handle these settings from environment variables: [Pydantic: Settings Management](https://pydantic.dev/docs/validation/latest/concepts/pydantic_settings/).

### Install `pydantic-settings` { #install-pydantic-settings }

Add the `pydantic-settings` package to your project:

<div class="termy">

```console
$ uv add pydantic-settings
---> 100%
```

</div>

When you install the `all` extra in the following way, it will also be installed along with it:

<div class="termy">

```console
$ uv add "fastapi[all]"
---> 100%
```

</div>

### Create the `Settings` Object { #create-the-settings-object }

Import `BaseSettings` from Pydantic and create a subclass, which is very similar to creating a Pydantic model.

As with Pydantic models, declare class attributes with type annotations, and you can also specify default values.

You can use the same validation features and tools as with Pydantic models, such as different data types, and additional validation with `Field()`.

```python
from fastapi import FastAPI
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "Awesome API"
    admin_email: str
    items_per_user: int = 50

settings = Settings()
app = FastAPI()

@app.get("/info")
async def info():
    return {
        "app_name": settings.app_name,
        "admin_email": settings.admin_email,
        "items_per_user": settings.items_per_user,
    }
```

> **Tip: Tip**
>
>
> If you want an example you can quickly copy and paste, don't use this example; use the last example below.

When you create an instance of that `Settings` class (here the `settings` object), Pydantic reads environment variables in a case-insensitive way, so the uppercase variable `APP_NAME` will still be used for the attribute `app_name`.

Then it converts and validates the data. Therefore, when you use that `settings` object, you will get data of the types you declared (for example `items_per_user` will be an `int`).

### Use the `settings` { #use-the-settings }

Then you can use the new `settings` object in your app:

```python
from fastapi import FastAPI
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "Awesome API"
    admin_email: str
    items_per_user: int = 50

settings = Settings()
app = FastAPI()

@app.get("/info")
async def info():
    return {
        "app_name": settings.app_name,
        "admin_email": settings.admin_email,
        "items_per_user": settings.items_per_user,
    }
```
### Run the Server { #run-the-server }

Next, run the server, passing the settings as environment variables; for example, you can set `ADMIN_EMAIL` and `APP_NAME`:

//// tab | Linux, macOS, Windows Bash

<div class="termy">

```console
$ ADMIN_EMAIL="deadpool@example.com" APP_NAME="ChimichangApp" uv run fastapi run main.py

<span style="color: green;">INFO</span>:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

</div>

////

//// tab | Windows PowerShell

<div class="termy">

```console
$ $Env:ADMIN_EMAIL = "deadpool@example.com"
$ $Env:APP_NAME = "ChimichangApp"
$ uv run fastapi run main.py

<span style="color: green;">INFO</span>:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

</div>

////

> **Tip: Tip**
>
>
> In Bash, to set multiple environment variables for a single command, just separate them with spaces and put them all before the command.

Then, the `admin_email` setting will be `"deadpool@example.com"`.

`app_name` will be `"ChimichangApp"`.

And `items_per_user` will keep the default value `50`.

## Settings in Another Module { #settings-in-another-module }

You can put these settings in another module file, just as you saw in [Bigger Applications - Multiple Files](https://fastapi.tiangolo.com/tutorial/bigger-applications/).

For example, you can have a `config.py` file:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "Awesome API"
    admin_email: str
    items_per_user: int = 50

settings = Settings()
```
Then use it in the `main.py` file:

```python
from fastapi import FastAPI

from .config import settings

app = FastAPI()

@app.get("/info")
async def info():
    return {
        "app_name": settings.app_name,
        "admin_email": settings.admin_email,
        "items_per_user": settings.items_per_user,
    }
```

> **Tip: Tip**
>
>
> You will also need an `__init__.py` file, just as you saw in [Bigger Applications - Multiple Files](https://fastapi.tiangolo.com/tutorial/bigger-applications/).

## Settings in a Dependency { #settings-in-a-dependency }

In some cases, providing settings from a dependency may be more useful than using a global `settings` object everywhere.

This is especially useful during testing, because you can easily override the dependency with your own custom settings.

### The Config File { #the-config-file }

Continuing the previous example, your `config.py` file might look like this:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "Awesome API"
    admin_email: str
    items_per_user: int = 50
```
Note that now we no longer create a default instance `settings = Settings()`.

### The Main App File { #the-main-app-file }

Now we create a dependency that returns a new `config.Settings()`.

```python
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI

from .config import Settings

app = FastAPI()

@lru_cache
def get_settings():
    return Settings()

@app.get("/info")
async def info(settings: Annotated[Settings, Depends(get_settings)]):
    return {
        "app_name": settings.app_name,
        "admin_email": settings.admin_email,
        "items_per_user": settings.items_per_user,
    }
```

> **Tip: Tip**
>
>
> We will discuss `@lru_cache` later.
>
> For now you can treat `get_settings()` as a regular function.

Then we can bring it in as a dependency in the path operation function and use it wherever needed.

```python
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI

from .config import Settings

app = FastAPI()

@lru_cache
def get_settings():
    return Settings()

@app.get("/info")
async def info(settings: Annotated[Settings, Depends(get_settings)]):
    return {
        "app_name": settings.app_name,
        "admin_email": settings.admin_email,
        "items_per_user": settings.items_per_user,
    }
```
### Settings and Testing { #settings-and-testing }

Then, during testing, by creating a dependency override for `get_settings`, you can easily provide a different settings object:

```python
from fastapi.testclient import TestClient

from .config import Settings
from .main import app, get_settings

client = TestClient(app)

def get_settings_override():
    return Settings(admin_email="testing_admin@example.com")

app.dependency_overrides[get_settings] = get_settings_override

def test_app():
    response = client.get("/info")
    data = response.json()
    assert data == {
        "app_name": "Awesome API",
        "admin_email": "testing_admin@example.com",
        "items_per_user": 50,
    }
```
In the dependency override, we set a new value for `admin_email` when creating the new `Settings` object, then return that new object.

Then we can test whether it is used.

## Reading a `.env` File { #reading-a-env-file }

If you have many settings that may change often or differ between environments, putting them into a file and then reading from it like environment variables may be very useful.

This practice is very common: these environment variables are usually placed in a file named `.env`, which is called a "dotenv".

> **Tip: Tip**
>
>
> Files starting with a dot (`.`) are hidden files in Unix-like systems (such as Linux and macOS).
>
> But a dotenv file does not necessarily have to have exactly this filename.

Pydantic supports using an external library to read from such files. You can read more in [Pydantic Settings: Dotenv (.env) Support](https://pydantic.dev/docs/validation/latest/concepts/pydantic_settings/#dotenv-env-support).

> **Tip: Tip**
>
>
> To make it work, add `python-dotenv` to your project with `uv add python-dotenv`.

### The `.env` File { #the-env-file }

You can have a `.env` file with contents like this:

```bash
ADMIN_EMAIL="deadpool@example.com"
APP_NAME="ChimichangApp"
```

### Read Settings from `.env` { #read-settings-from-env }

Then update `config.py`:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Awesome API"
    admin_email: str
    items_per_user: int = 50

    model_config = SettingsConfigDict(env_file=".env")
```

> **Tip: Tip**
>
>
> The `model_config` attribute is only used for Pydantic configuration. You can read more in [Pydantic: Concepts: Configuration](https://pydantic.dev/docs/validation/latest/concepts/config/).

Here we define the configuration item `env_file` in your Pydantic `Settings` class and set it to the dotenv filename we want to use.

### Creating the `Settings` Only Once with `lru_cache` { #creating-the-settings-only-once-with-lru-cache }

Reading a file from disk is usually a costly (slow) operation, so you may want to read it only the first time and then reuse the same settings object, rather than re-reading it for every request.

However, every time we execute:

```Python
Settings()
```

a new `Settings` object is created, and the `.env` file is read again when it is created.

If the dependency function is like this:

```Python
def get_settings():
    return Settings()
```

we would create that object for every request and read the `.env` file for every request. ⚠️

But because we use the `@lru_cache` decorator at the top, the `Settings` object is created only once, on the first call. ✔️

```python
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI

from . import config

app = FastAPI()

@lru_cache
def get_settings():
    return config.Settings()

@app.get("/info")
async def info(settings: Annotated[config.Settings, Depends(get_settings)]):
    return {
        "app_name": settings.app_name,
        "admin_email": settings.admin_email,
        "items_per_user": settings.items_per_user,
    }
```
Then, for any call to `get_settings()` in the dependency in subsequent requests, it will not execute the internal code of `get_settings()` again and create a new `Settings` object, but will return the same object returned on the first call, over and over again.

#### `lru_cache` Technical Details { #lru-cache-technical-details }

`@lru_cache` modifies the function it decorates so that it returns the same value returned the first time, instead of recomputing and executing the function code every time.

Therefore, the function below is executed once for each combination of arguments. Then, when the function is called with exactly the same combination of arguments, the value previously returned for that combination is reused.

For example, if you have a function:

```Python
@lru_cache
def say_hi(name: str, salutation: str = "Ms."):
    return f"Hello {salutation} {name}"
```

Your program might execute like this:

```mermaid
sequenceDiagram

participant code as Code
participant function as say_hi()
participant execute as Execute function

    rect rgba(0, 255, 0, .1)
        code ->> function: say_hi(name="Camila")
        function ->> execute: Execute function code
        execute ->> code: Return result
    end

    rect rgba(0, 255, 255, .1)
        code ->> function: say_hi(name="Camila")
        function ->> code: Return stored result
    end

    rect rgba(0, 255, 0, .1)
        code ->> function: say_hi(name="Rick")
        function ->> execute: Execute function code
        execute ->> code: Return result
    end

    rect rgba(0, 255, 0, .1)
        code ->> function: say_hi(name="Rick", salutation="Mr.")
        function ->> execute: Execute function code
        execute ->> code: Return result
    end

    rect rgba(0, 255, 255, .1)
        code ->> function: say_hi(name="Rick")
        function ->> code: Return stored result
    end

    rect rgba(0, 255, 255, .1)
        code ->> function: say_hi(name="Camila")
        function ->> code: Return stored result
    end
```

In the case of our dependency `get_settings()`, the function doesn't even take any arguments, so it always returns the same value.

That way, it behaves almost like a global variable. But because it uses a dependency function, we can easily override it when testing.

`@lru_cache` is part of `functools`, which belongs to the Python standard library. You can read more in [the Python documentation section on `@lru_cache`](https://docs.python.org/3/library/functools.html#functools.lru_cache).

## Recap { #recap }

You can use Pydantic Settings to handle your app's settings or configuration, enjoying the full power of Pydantic models.

* By using dependencies, you can simplify testing.
* You can use a `.env` file with it.
* Using `@lru_cache` avoids repeatedly reading the dotenv file for every request, while allowing you to override it when testing.
