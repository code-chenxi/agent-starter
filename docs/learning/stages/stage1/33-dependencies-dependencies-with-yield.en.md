# Dependencies with `yield` ⭐

Learning index: [Tutorial - User Guide 33-dependencies-dependencies-with-yield](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/ (MIT license)

## Goals for This Section

- Be able to use a `yield` dependency to manage resources that need releasing, such as a database session, with cleanup code after the `yield`.
- Understand that code before `yield` runs before the response and injects the yielded value, and code after `yield` runs after the response.
- Be able to use `try`/`finally` to guarantee the exit code runs even on exceptions, and to catch exceptions received in the dependency.
- Know that sub-dependencies' exit code runs in the correct order, and that `scope` can control early exit and lifespan dependencies.
- Be able to use a context manager function as a `yield` dependency.

FastAPI supports dependencies that do some <dfn title="also called: &quot;exit code&quot;, &quot;cleanup code&quot;, &quot;teardown code&quot;, &quot;closing code&quot;, &quot;context manager exit code&quot;, etc.">extra steps</dfn> after finishing.

To do this, use `yield` instead of `return`, and write the extra steps after.

> **Tip: Tip**
>
>
> Make sure you use `yield` only once per dependency.
>

> **Note: Technical Details**
>
>
> Any function that can be used with the decorators:
>
> * [`@contextlib.contextmanager`](https://docs.python.org/3/library/contextlib.html#contextlib.contextmanager) or
> * [`@contextlib.asynccontextmanager`](https://docs.python.org/3/library/contextlib.html#contextlib.asynccontextmanager)
>
> will be able to be used as a **FastAPI** dependency.
>
> Actually, FastAPI uses these two decorators internally.
>

## A Database Dependency with `yield` { #a-database-dependency-with-yield }

For example, you could use this to create a database session and close it after finishing.

Only the code prior to and including the `yield` statement is executed before creating a response:

```python
async def get_db():
    db = DBSession()
    try:
        yield db
    finally:
        db.close()
```
The yielded value is what is injected into *path operations* and other dependencies:

```python
async def get_db():
    db = DBSession()
    try:
        yield db
    finally:
        db.close()
```
The code following the `yield` statement is executed after the response has been delivered:

```python
async def get_db():
    db = DBSession()
    try:
        yield db
    finally:
        db.close()
```
> **Tip: Tip**
>
>
> You can use `async` or normal functions.
>
> **FastAPI** will do the right thing with them, as with normal dependencies.
>

## Lifespan Dependencies { #lifespan-dependencies }

The database session above belongs to a single request. Some resources need to stay open for the app's whole **lifespan**, from startup until shutdown.

For example, suppose `get_http_client()` opens an HTTP client and yields it. With `Depends(get_http_client, scope="lifespan")`, FastAPI calls the dependency once at startup, shares the client between requests, and runs the cleanup code after the `yield` at shutdown.

You can learn more in the advanced tutorial's [Lifespan Dependencies](https://fastapi.tiangolo.com/tutorial/..advanced/lifespan/).

## A Dependency with `yield` and `try` { #a-dependency-with-yield-and-try }

If you use a `try` block in a dependency with `yield`, you'll receive any exception that was thrown when using the dependency.

For example, if somewhere in the middle of the code (in another dependency or in a *path operation*) there was a database transaction "rollback" or another exception, you'll receive that exception in your dependency.

So you can look for that specific exception with `except SomeException` in the dependency.

Similarly, you can use `finally` to make sure the exit steps are executed, no matter if there was an exception or not.

```python
async def get_db():
    db = DBSession()
    try:
        yield db
    finally:
        db.close()
```
## Sub-dependencies with `yield` { #sub-dependencies-with-yield }

You can have sub-dependencies and "trees" of dependencies of any size and shape, and any or all of them can use `yield`.

**FastAPI** will make sure that the "exit code" in each dependency with `yield` is run in the correct order.

For example, `dependency_c` could depend on `dependency_b`, and `dependency_b` could depend on `dependency_a`:

```python
from typing import Annotated

from fastapi import Depends

async def dependency_a():
    dep_a = generate_dep_a()
    try:
        yield dep_a
    finally:
        dep_a.close()

async def dependency_b(dep_a: Annotated[DepA, Depends(dependency_a)]):
    dep_b = generate_dep_b()
    try:
        yield dep_b
    finally:
        dep_b.close(dep_a)

async def dependency_c(dep_b: Annotated[DepB, Depends(dependency_b)]):
    dep_c = generate_dep_c()
    try:
        yield dep_c
    finally:
        dep_c.close(dep_b)
```
And all of them could use `yield`.

In this case, `dependency_c` will need the value from `dependency_b` (named `dep_b` here) to still be available while running its exit code.

And `dependency_b` will need the value from `dependency_a` (named `dep_a` here) to be available in its exit code.

```python
from typing import Annotated

from fastapi import Depends

async def dependency_a():
    dep_a = generate_dep_a()
    try:
        yield dep_a
    finally:
        dep_a.close()

async def dependency_b(dep_a: Annotated[DepA, Depends(dependency_a)]):
    dep_b = generate_dep_b()
    try:
        yield dep_b
    finally:
        dep_b.close(dep_a)

async def dependency_c(dep_b: Annotated[DepB, Depends(dependency_b)]):
    dep_c = generate_dep_c()
    try:
        yield dep_c
    finally:
        dep_c.close(dep_b)
```
Similarly, you can have some dependencies with `yield` and some with `return`, and some depending on others.

You can also have a dependency that needs several dependencies with `yield`, etc.

**FastAPI** will make sure everything runs in the correct order.

> **Note: Technical Details**
>
>
> This is thanks to Python's [Context Managers](https://docs.python.org/3/library/contextlib.html).
>
> **FastAPI** uses them internally to achieve this.
>

## Dependencies with `yield` and `HTTPException` { #dependencies-with-yield-and-httpexception }

You have seen how you can use a `try` block in dependencies with `yield` to try to execute some code and then run some exit code after `finally`.

You can also use `except` to catch a raised exception and handle it.

For example, you could raise a different exception, like an `HTTPException`.

> **Tip: Tip**
>
>
> This is a relatively advanced technique, and in most cases you won't need it, as you can raise exceptions (including `HTTPException`) in other parts of your app's code, e.g. in your *path operation function*.
>
> But if you need it, it's there. 🤓
>

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

app = FastAPI()

data = {
    "plumbus": {"description": "Freshly pickled plumbus", "owner": "Morty"},
    "portal-gun": {"description": "Gun to create portals", "owner": "Rick"},
}

class OwnerError(Exception):
    pass

def get_username():
    try:
        yield "Rick"
    except OwnerError as e:
        raise HTTPException(status_code=400, detail=f"Owner error: {e}")

@app.get("/items/{item_id}")
def get_item(item_id: str, username: Annotated[str, Depends(get_username)]):
    if item_id not in data:
        raise HTTPException(status_code=404, detail="Item not found")
    item = data[item_id]
    if item["owner"] != username:
        raise OwnerError(username)
    return item
```
If you want to catch an exception and create a custom response based on it, create a [custom exception handler](https://fastapi.tiangolo.com/tutorial/.handling-errors/#install-custom-exception-handlers).

## Dependencies with `yield` and `except` { #dependencies-with-yield-and-except }

If you use `except` in a dependency with `yield` to catch an exception, and you don't raise it again (or raise a new exception), FastAPI will not notice there was an exception, just like with normal Python code:

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

app = FastAPI()

class InternalError(Exception):
    pass

def get_username():
    try:
        yield "Rick"
    except InternalError:
        print("Oops, we didn't raise again, Britney 😱")

@app.get("/items/{item_id}")
def get_item(item_id: str, username: Annotated[str, Depends(get_username)]):
    if item_id == "portal-gun":
        raise InternalError(
            f"The portal gun is too dangerous to be owned by {username}"
        )
    if item_id != "plumbus":
        raise HTTPException(
            status_code=404, detail="Item not found, there's only a plumbus here"
        )
    return item_id
```
In this case, the client will see an *HTTP 500 Internal Server Error* response, as expected, because we didn't raise an `HTTPException` or similar, but the server will have **no logs** or other indication of what the error was. 😱

### Always `raise` in Dependencies with `yield` and `except` { #always-raise-in-dependencies-with-yield-and-except }

If you catch an exception in a dependency with `yield`, **you should re-raise the original exception** unless you raise another `HTTPException` or similar.

You can re-raise the same exception with `raise`:

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

app = FastAPI()

class InternalError(Exception):
    pass

def get_username():
    try:
        yield "Rick"
    except InternalError:
        print("We don't swallow the internal error here, we raise again 😎")
        raise

@app.get("/items/{item_id}")
def get_item(item_id: str, username: Annotated[str, Depends(get_username)]):
    if item_id == "portal-gun":
        raise InternalError(
            f"The portal gun is too dangerous to be owned by {username}"
        )
    if item_id != "plumbus":
        raise HTTPException(
            status_code=404, detail="Item not found, there's only a plumbus here"
        )
    return item_id
```
Now the client will still get the same *HTTP 500 Internal Server Error* response, but the server logs will have our custom `InternalError`. 😎

## Execution of Dependencies with `yield` { #execution-of-dependencies-with-yield }

The diagram below shows, top to bottom, the execution of a request. The request dependency yields a database session. Each session gets a connection from a pool, and that pool is created at startup by a lifespan dependency.

```mermaid
sequenceDiagram

participant client as Client
participant handler as Exception handler
participant dep as Dependency with yield
participant operation as Path Operation
participant tasks as Background tasks

    Note over client,tasks: At startup, a lifespan dependency creates and yields the shared connection pool
    Note over client,operation: Can raise exceptions, including HTTPException
    client ->> dep: Start request
    Note over dep: Get a connection from the pool
    opt raise Exception
        dep -->> handler: Raise Exception
        handler -->> client: HTTP error response
    end
    dep ->> operation: Yield the session
    opt raise
        operation -->> dep: Raise Exception (e.g. HTTPException)
        opt handle
            dep -->> dep: Can catch exception, raise a new HTTPException, raise other exception
        end
        handler -->> client: HTTP error response
    end

    operation ->> client: Return response to client
    Note over client,operation: Response is already sent, can't change it anymore
    opt Tasks
        operation -->> tasks: Send background tasks
    end
    opt Raise other exception
        tasks -->> tasks: Handle exceptions in the background task code
    end
    Note over dep: Return the connection to the pool
    Note over client,tasks: At shutdown, the lifespan dependency closes the pool
```
> **Note: Note**
>
>
> Only **one response** is sent to the client. It could be an error response, or the response from the *path operation*.
>
> After one of those responses is sent, no other response can be sent.
>

> **Tip: Tip**
>
>
> If the *path operation function* raises an exception (including `HTTPException`), FastAPI passes it back to the dependencies with `yield` that the request entered. In most cases, you will want to re-raise the same exception or a new one in the dependency with `yield` to make sure it is handled correctly.
>

## Early Exit and `scope` { #early-exit-and-scope }

Normally, the exit code of a dependency with `yield` runs **after** the response is sent to the client.

But if you know you won't need to use the dependency after returning from the *path operation function*, you can use `Depends(scope="function")` to tell FastAPI that the dependency should be closed after the *path operation function* returns, but **before the response is sent**.

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

def get_username():
    try:
        yield "Rick"
    finally:
        print("Cleanup up before response is sent")

@app.get("/users/me")
def get_user_me(username: Annotated[str, Depends(get_username, scope="function")]):
    return username
```
`Depends()` takes a `scope` parameter, which can be:

* `"function"`: start the dependency before the *path operation function* that handles the request, and end the dependency after the *path operation function* ends, but **before** the response is sent to the client. So the dependency function will run around the *path operation function*.
* `"request"`: start the dependency before the *path operation function* that handles the request (similar to when using `"function"`), but end it **after** the response is sent to the client. So the dependency function will run around the **request** and response cycle.
* `"lifespan"` lets requests share one value from startup to shutdown, as described in the [Lifespan Dependencies](#lifespan-dependencies) section.

If not specified and the dependency contains `yield`, the default `scope` is `"request"`.

### `scope` for Sub-dependencies { #scope-for-sub-dependencies }

A dependency with `yield` needs its sub-dependencies to stay available until its own cleanup is done.

* A `"lifespan"` dependency can only use other `"lifespan"` dependencies. FastAPI runs their cleanup code in reverse order at shutdown.
* A `"request"` dependency with `yield` can use `"request"` or `"lifespan"` dependencies.
* A `"function"` dependency can use all three scopes.

For example, a request-scoped dependency can create a session using a shared database connection pool. Then, a function-scoped dependency can use the value yielded by the request-scoped dependency.

```mermaid
sequenceDiagram

participant client as Client
participant app as FastAPI
participant life as scope="lifespan"
participant dep_req as scope="request"
participant dep_func as scope="function"

    app ->> life: Create connection pool at startup
    life -->> app: Yield connection pool
    loop Each request
        client ->> app: Send request
        app ->> dep_req: Pass shared connection pool
        dep_req -->> app: Yield request-scoped value
        app ->> dep_func: Pass request-scoped value
        dep_func -->> app: Yield function-scoped value
        app ->> app: Run path operation
        app ->> dep_func: Run cleanup after yield
        app -->> client: Send response
        app ->> dep_req: Run cleanup after yield
    end
    app ->> life: Close connection pool at shutdown
```
## Dependencies with `yield`, `HTTPException`, `except` and Background Tasks { #dependencies-with-yield-httpexception-except-and-background-tasks }

Dependencies with `yield` evolved over time to cover different use cases and fix some issues.

If you want to know what changed in different FastAPI versions, you can read more in the advanced guide: [Advanced Dependencies - Dependencies with `yield`, `HTTPException`, `except` and Background Tasks](https://fastapi.tiangolo.com/tutorial/..advanced/advanced-dependencies/#dependencies-with-yield-httpexception-except-and-background-tasks).

## Context Managers { #context-managers }

### What are "Context Managers" { #what-are-context-managers }

"Context Managers" are any Python objects that you can use in a `with` statement.

For example, [you can read a file with `with`](https://docs.python.org/3/tutorial/inputoutput.html#reading-and-writing-files):

```Python
with open("./somefile.txt") as f:
    contents = f.read()
    print(contents)
```
Under the hood, `open("./somefile.txt")` creates an object that is a "context manager".

When the `with` block ends, it makes sure to close the file, even if there were exceptions.

When you create a dependency with `yield`, **FastAPI** will internally create a context manager for it, and combine it with other related tools.

### Use a Decorated Function as a Dependency { #use-a-decorated-function-as-a-dependency }

If your dependency uses `yield` and is decorated with `@contextlib.contextmanager` or `@contextlib.asynccontextmanager`, you can pass the function itself to `Depends()`. FastAPI will enter the context manager, inject the value the function yields, and run the cleanup code when the dependency's scope ends.

For example, you can share an HTTP client between requests through a lifespan dependency.

```python
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from httpx2 import AsyncClient

app = FastAPI()

@asynccontextmanager
async def github_client():
    async with AsyncClient(base_url="https://api.github.com") as client:
        yield client

GitHubClient = Annotated[AsyncClient, Depends(github_client, scope="lifespan")]

@app.get("/release")
async def read_release(github: GitHubClient):
    response = await github.get("/repos/fastapi/fastapi/releases/latest")
    response.raise_for_status()
    return response.json()["tag_name"]
```
Here, FastAPI opens one client at startup and closes it at shutdown. With the default request scope, each request that uses the dependency gets a new client.

If the dependency you write is only for FastAPI, you can omit the decorator. If you also want to call the same function in a `with` or `async with` block, use the decorator.

### Using Context Managers in Dependencies with `yield` { #using-context-managers-in-dependencies-with-yield }

> **Warning: Warning**
>
>
> This is an "advanced" concept.
>
> If you are just starting with **FastAPI**, you can skip it for now.
>

In Python, you can create a context manager by [creating a class with `__enter__()` and `__exit__()` methods](https://docs.python.org/3/reference/datamodel.html#context-managers).

You could also use them in a **FastAPI** dependency with `yield`, by using a `with` or `async with` statement inside the dependency function:

```python
class MySuperContextManager:
    def __init__(self):
        self.db = DBSession()

    def __enter__(self):
        return self.db

    def __exit__(self, exc_type, exc_value, traceback):
        self.db.close()

async def get_db():
    with MySuperContextManager() as db:
        yield db
```
## Summary

In one sentence: **a `yield` dependency manages a resource's lifecycle: prepare → inject → clean up after the response**. Database sessions and transactions both use it; write cleanup in `finally`.
