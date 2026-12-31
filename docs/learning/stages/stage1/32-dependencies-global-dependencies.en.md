# Global Dependencies

Learning index: [Tutorial - User Guide 32-dependencies-global-dependencies](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/dependencies/global-dependencies/ (MIT license)

## Goals for This Section

- Be able to write `dependencies` into `FastAPI(...)` to declare application-level global dependencies.
- Understand that global dependencies apply to all path operations.
- Know that global dependencies are written the same way as decorator `dependencies`, and can do uniform validation and raise exceptions.

For some cases, you might want to add a dependency to the whole application.

In the same way that you can add `dependencies` to a *path operation decorator*, you can add dependencies to the whole `FastAPI` app.

But in this case, they will be applied to all the *path operations* in the application:

```python
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")

async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(status_code=400, detail="X-Key header invalid")
    return x_key

app = FastAPI(dependencies=[Depends(verify_token), Depends(verify_key)])

@app.get("/items/")
async def read_items():
    return [{"item": "Portal Gun"}, {"item": "Plumbus"}]

@app.get("/users/")
async def read_users():
    return [{"username": "Rick"}, {"username": "Morty"}]
```
The same ideas from the chapter about [adding `dependencies` to the *path operation decorator*](https://fastapi.tiangolo.com/tutorial/dependencies-in-path-operation-decorators/) apply here too. In this example, the dependencies are applied to all the *path operations* in the app.

## Dependencies for Groups of Path Operations { #dependencies-for-groups-of-path-operations }

Later, in the chapter about [Bigger Applications - Multiple Files](https://fastapi.tiangolo.com/tutorial/..tutorial/bigger-applications/), you will learn how to create bigger applications with multiple files, and how to declare a single `dependencies` parameter for a group of *path operations*.

## Summary

In one sentence: **global dependencies go in `FastAPI(dependencies=[...])` and apply site-wide**. Good for uniform authentication, but plan public endpoints (health checks/login) in separate domains.
