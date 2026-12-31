# Dependencies in Path Operation Decorators

Learning index: [Tutorial - User Guide 31-dependencies-dependencies-in-path-operation-decorators](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-in-path-operation-decorators/ (MIT license)

## Goals for This Section

- Be able to put pure-validation dependencies that don't need a return value into the decorator's `dependencies` list.
- Know that decorator dependencies are executed the same way as normal dependencies, but their return values are not passed to the path operation function.
- Know that decorator dependencies can declare requirements such as headers and sub-dependencies, and can raise exceptions to intercept a request.
- Be able to reuse an existing `Annotated` dependency alias in the `dependencies` list.

In some cases you don't really need the return value of a dependency inside your *path operation function*.

Or the dependency doesn't return a value.

But you still need it to be executed/solved.

For those cases, instead of declaring a *path operation function* parameter with `Depends`, you can add a `list` of `dependencies` to the *path operation decorator*.

## Add `dependencies` to the *Path Operation Decorator* { #add-dependencies-to-the-path-operation-decorator }

The *path operation decorator* receives an optional argument `dependencies`.

It should be a `list` of `Depends()` in this case.

```python
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()

async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")

async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(status_code=400, detail="X-Key header invalid")
    return x_key

@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
async def read_items():
    return [{"item": "Foo"}, {"item": "Bar"}]
```
These dependencies will be executed/solved the same way as normal dependencies, but their value (if they return any) won't be passed to your *path operation function*.

If you already use `VerifiedKey = Annotated[str, Depends(verify_key)]` as a function parameter type, you can pass `dependencies=[Depends(verify_token), VerifiedKey]` to the decorator. You can reuse the same alias anywhere FastAPI accepts `dependencies=`.

> **Tip: Tip**
>
>
> Some editors check for unused function parameters in your code and show them as errors.
>
> Using `dependencies` in the *path operation decorator* will make sure they are executed while avoiding those editor/tool errors.
>
> It will also avoid confusing future developers that might think that you have unused parameters in your code.
>

> **Note: Note**
>
>
> In this example we are using custom headers `X-Key` and `X-Token`.
>
> But in real cases, when implementing security, you would get more benefits by using the integrated [security utilities (next chapter)](https://fastapi.tiangolo.com/tutorial/.security/index/).
>

## Dependencies Errors and Return Values { #dependencies-errors-and-return-values }

You can use the same normal dependency *functions* with path decorator dependencies.

### Dependency Requirements { #dependency-requirements }

They can declare request requirements (like headers) or sub-dependencies:

```python
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()

async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")

async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(status_code=400, detail="X-Key header invalid")
    return x_key

@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
async def read_items():
    return [{"item": "Foo"}, {"item": "Bar"}]
```
### Raise Exceptions { #raise-exceptions }

They can `raise` exceptions, same as normal dependencies:

```python
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()

async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")

async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(status_code=400, detail="X-Key header invalid")
    return x_key

@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
async def read_items():
    return [{"item": "Foo"}, {"item": "Bar"}]
```
### Return Values { #return-values }

And if they return some values or not, doesn't matter, they won't be used.

So you can reuse a normal dependency (that you use somewhere else) that returns a value, and even though that value won't be used, the dependency will be executed:

```python
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI()

async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")

async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(status_code=400, detail="X-Key header invalid")
    return x_key

@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
async def read_items():
    return [{"item": "Foo"}, {"item": "Bar"}]
```
## Dependencies for a Group of Path Operations { #dependencies-for-a-group-of-path-operations }

Later, in the chapter about [Bigger Applications - Multiple Files](https://fastapi.tiangolo.com/tutorial/..tutorial/bigger-applications/), you will learn how to create bigger applications with multiple files, and how to declare a single `dependencies` parameter for a group of *path operations*.

## Global Dependencies { #global-dependencies }

Next, we will see how to add global dependencies to the whole `FastAPI` app, so that they apply to every *path operation*.

## Summary

In one sentence: **when you don't need a dependency's return value, put `Depends` in the decorator's `dependencies` list**. Router-level `dependencies` can share validation across a whole group of endpoints.
