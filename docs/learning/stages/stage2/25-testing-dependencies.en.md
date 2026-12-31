# Testing Dependency Overrides ⭐

Learning index: [Advanced User Guide 25-testing-dependencies](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/testing-dependencies/ (MIT License)

## Objectives for This Section

- Be able to use app.dependency_overrides to override dependencies for testing
- Know that the override key must be the original dependency function object
- Be able to write a fake dependency replacing the real one and assert the response
- Know to clean up overrides after tests to restore the original dependency

## Overriding Dependencies During Testing { #overriding-dependencies-during-testing }

In some scenarios, you might need to override a dependency during testing.

That is, you don't want to run the original dependency (and its sub-dependencies).

Instead, provide a dependency only for testing during tests (or just for some specific tests), and use this dependency's value to replace the original dependency's value.

### Use Cases: External Service { #use-cases-external-service }

A common example is calling an external third-party authentication application.

You send a token to the third-party application, and it returns the authenticated user.

But the third-party provider might charge for each request, and it usually takes longer than calling a hard-coded mock test user.

Generally, testing the external authentication application once is enough; you don't need to call it in every test.

In that case, it is best to override the dependency that calls the external authentication application, using a custom dependency that returns a mock test user.

### Use the `app.dependency_overrides` Attribute { #use-the-app-dependency-overrides-attribute }

For these use cases, the **FastAPI** app supports the `app.dependency_overrides` attribute, which is a **dictionary**.

To override the original dependency during testing, the key of this dictionary should be the original dependency (function), and the value is the overriding dependency (another function).

That way, **FastAPI** will call the overriding dependency instead of the original one.

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return {"message": "Hello Items!", "params": commons}

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return {"message": "Hello Users!", "params": commons}

client = TestClient(app)

async def override_dependency(q: str | None = None):
    return {"q": q, "skip": 5, "limit": 10}

app.dependency_overrides[common_parameters] = override_dependency

def test_override_in_items():
    response = client.get("/items/")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Items!",
        "params": {"q": None, "skip": 5, "limit": 10},
    }

def test_override_in_items_with_q():
    response = client.get("/items/?q=foo")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Items!",
        "params": {"q": "foo", "skip": 5, "limit": 10},
    }

def test_override_in_items_with_params():
    response = client.get("/items/?q=foo&skip=100&limit=200")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Items!",
        "params": {"q": "foo", "skip": 5, "limit": 10},
    }
```

> **Tip: Tip**
>
>
> Overriding dependencies can be done anywhere in a **FastAPI** app.
>
> The original dependency can be used in a *path operation function*, a *path operation decorator* (when no return value is needed), an `.include_router()` call, etc.
>
> FastAPI can override dependencies in these places.

Then, use `app.dependency_overrides` to reset the overriding dependencies to an empty **dictionary**:

```Python
app.dependency_overrides = {}
```

> **Tip: Tip**
>
>
> If you only override dependencies in some tests, you can set the override at the start of the test (inside the test function) and reset it at the end (at the end of the test function).
