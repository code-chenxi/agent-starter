# Migrate from Pydantic v1 to Pydantic v2

Learning index: [How-To 01-pydantic-v2-migration](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/how-to/migrate-from-pydantic-v1-to-pydantic-v2/ (MIT license)

## Goals for This Section

- Be able to list the main v1 → v2 renames and write the migrated models by hand;
- Know the migration order: tests first, then run the automated tool, and finally handle semantic differences manually;
- Understand the places where validation became stricter: `Optional` no longer implies a default value, and numeric conversion is more restrained.

If you have an older FastAPI app, you might be using Pydantic v1.

FastAPI 0.100.0 supported both Pydantic v1 and v2, and would use whichever version you had installed.

FastAPI 0.119.0 introduced partial support for Pydantic v1 inside Pydantic v2 in the form of `pydantic.v1`, to ease migration to v2.

FastAPI 0.126.0 removed support for Pydantic v1, but still supported `pydantic.v1` for a while.

FastAPI 0.128.0 also removed support for `pydantic.v1`, so the latest version of FastAPI requires Pydantic v2.

> **Warning: Warning**
>
>
> Starting with **Python 3.14**, the Pydantic team no longer provides Pydantic v1 support for the latest Python versions.
>
> This also includes `pydantic.v1`, which is no longer supported in Python 3.14 and later.
>
> If you want to use the latest Python features, you need to make sure you use Pydantic v2.

If your old FastAPI app uses Pydantic v1, this will show you how to migrate to Pydantic v2, and the **features in FastAPI 0.119.0** that can help you migrate gradually.

## Official Guide { #official-guide }

Pydantic has an official [migration guide](https://pydantic.dev/docs/validation/latest/get-started/migration/) for migrating from v1 to v2.

It includes what changed, how validation is more accurate and stricter, possible things to watch out for, etc.

You can read it to better understand the changes.

## Tests { #tests }

Make sure your app has [tests](https://fastapi.tiangolo.com/tutorial/testing/) and runs them in continuous integration (CI).

That way you can upgrade and make sure everything still works as expected.

## `bump-pydantic` { #bump-pydantic }

In many cases, if you are using regular Pydantic models without customization, most of the process of migrating from Pydantic v1 to v2 can be automated.

You can use [`bump-pydantic`](https://github.com/pydantic/bump-pydantic), provided by the same Pydantic team.

The tool will help you automatically modify most of the code that needs to change.

Afterwards, run the tests to check whether everything is fine. If it is, you're done. 😎

## Pydantic v1 in v2 { #pydantic-v1-in-v2 }

Pydantic v2 includes all of Pydantic v1 as the submodule `pydantic.v1`. But it is no longer supported in versions above Python 3.13.

This means you can install the latest Pydantic v2 and import and use the old Pydantic v1 components from that submodule, just as if you had installed the old Pydantic v1.

```python
from pydantic.v1 import BaseModel


class Item(BaseModel):
    name: str
    description: str | None = None
    size: float
```

### FastAPI Support for Pydantic v1 in v2 { #fastapi-support-for-pydantic-v1-in-v2 }

> **Warning: Warning**
>
>
> This FastAPI support for `pydantic.v1` models was added in **FastAPI 0.119.0** and removed in **FastAPI 0.128.0**. It was originally a temporary aid provided for migrating to Pydantic v2.
>
> In the current version of FastAPI, using `pydantic.v1` models in your app will raise an error.
>
> The temporary support described in the rest of this section is only available in those older versions.

Since FastAPI 0.119.0, FastAPI has also provided partial support for Pydantic v1 inside Pydantic v2, to ease migration to v2.

So you can upgrade Pydantic to the latest v2 and change your imports to use the `pydantic.v1` submodule, and in many cases it will just work.

```python
from fastapi import FastAPI
from pydantic.v1 import BaseModel


class Item(BaseModel):
    name: str
    description: str | None = None
    size: float


app = FastAPI()


@app.post("/items/")
async def create_item(item: Item) -> Item:
    return item
```

> **Warning: Warning**
>
>
> Note that, because the Pydantic team no longer supports Pydantic v1 in newer Python versions starting with Python 3.14, using `pydantic.v1` is also not supported in Python 3.14 and later.

### Using Pydantic v1 and v2 in the Same App { #pydantic-v1-and-v2-in-the-same-app }

Pydantic **does not support** defining a Pydantic v1 model in a field of a Pydantic v2 model, or vice versa.

```mermaid
graph TB
    subgraph "❌ Not Supported"
        direction TB
        subgraph V2["Pydantic v2 Model"]
            V1Field["Pydantic v1 Model"]
        end
        subgraph V1["Pydantic v1 Model"]
            V2Field["Pydantic v2 Model"]
        end
    end
    style V2 fill:#f9fff3
    style V1 fill:#fff6f0
    style V1Field fill:#fff6f0
    style V2Field fill:#f9fff3
```

...but you can use independent Pydantic v1 and v2 models separately in the same app.

```mermaid
graph TB
    subgraph "✅ Supported"
        direction TB
        subgraph V2["Pydantic v2 Model"]
            V2Field["Pydantic v2 Model"]
        end
        subgraph V1["Pydantic v1 Model"]
            V1Field["Pydantic v1 Model"]
        end
    end
    style V2 fill:#f9fff3
    style V1 fill:#fff6f0
    style V1Field fill:#fff6f0
    style V2Field fill:#f9fff3
```

In some cases, you can even use Pydantic v1 and v2 models in the same **path operation** of a FastAPI app:

```python
from fastapi import FastAPI
from pydantic import BaseModel as BaseModelV2
from pydantic.v1 import BaseModel


class Item(BaseModel):
    name: str
    description: str | None = None
    size: float


class ItemV2(BaseModelV2):
    name: str
    description: str | None = None
    size: float


app = FastAPI()


@app.post("/items/", response_model=ItemV2)
async def create_item(item: Item):
    return item
```

In the example above, the input model is a Pydantic v1 model, and the output model (defined in `response_model=ItemV2`) is a Pydantic v2 model.

### Pydantic v1 Parameters { #pydantic-v1-parameters }

If you need to use FastAPI-specific parameter tools such as `Body`, `Query`, `Form`, etc. in a Pydantic v1 model, before completing the migration to Pydantic v2, you can import them from `fastapi.temp_pydantic_v1_params`:

```python
from typing import Annotated

from fastapi import FastAPI
from fastapi.temp_pydantic_v1_params import Body
from pydantic.v1 import BaseModel


class Item(BaseModel):
    name: str
    description: str | None = None
    size: float


app = FastAPI()


@app.post("/items/")
async def create_item(item: Annotated[Item, Body(embed=True)]) -> Item:
    return item
```

### Migrate Step by Step { #migrate-step-by-step }

> **Warning: Warning**
>
>
> The gradual migration described below, using Pydantic v1 and v2 models in the same app, only applies to **FastAPI 0.119.0 to 0.127.x**. It was removed in **FastAPI 0.128.0**, and the latest version requires **Pydantic v2** models.

> **Tip: Tip**
>
>
> Try `bump-pydantic` first; if the tests pass and it works, then you're done with a single command. ✨

If `bump-pydantic` doesn't work for your scenario, you can support both Pydantic v1 and v2 models in the same app and gradually migrate to Pydantic v2.

You can first upgrade Pydantic to the latest v2 and change the imports of all models to use `pydantic.v1`.

Then, module by module or group by group, gradually migrate the models from Pydantic v1 to v2. 🚶
