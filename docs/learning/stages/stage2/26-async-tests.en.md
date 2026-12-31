# Async Tests ⭐

Learning index: [Advanced User Guide 26-async-tests](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/async-tests/ (MIT License)

## Objectives for This Section

- Be able to write from memory the async test skeleton with AsyncClient plus ASGITransport
- Be able to mark async test functions with @pytest.mark.anyio
- Know that in async tests you can no longer use TestClient and must await requests
- Know to wrap with LifespanManager on the outside when startup/shutdown logic is needed

You already know how to test **FastAPI** applications using `TestClient`. But so far, you have only learned how to write synchronous tests, without using `async` functions.

Being able to use async functions in tests can be useful, for example when you need to query a database asynchronously. Imagine you want to test sending a request to a FastAPI application and then verify that your backend successfully wrote the correct data to the database, while using an async database library.

Let's see how to achieve this.

## pytest.mark.anyio { #pytest-mark-anyio }

If we want to call async functions in tests, our test functions must be async. AnyIO provides a neat plugin for this, which allows us to specify that some test functions should be called asynchronously.

## HTTPX { #httpx }

Even if your **FastAPI** application uses regular `def` functions instead of `async def`, it is still essentially an `async` application.

`TestClient` does some "magic" internally that lets you call the async FastAPI application in regular `def` test functions and use standard pytest. But when we use it in async functions, that "magic" no longer works. Since the tests run asynchronously, we cannot continue using `TestClient` in test functions.

`TestClient` is based on [HTTPX](https://www.python-httpx.org). Fortunately, we can use it directly to test the API.

## Example { #example }

As a simple example, let's look at a file structure similar to the one described in [Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/) and [Testing](https://fastapi.tiangolo.com/tutorial/testing/):

```
.
├── app
│   ├── __init__.py
│   ├── main.py
│   └── test_main.py
```

The file `main.py` will contain:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Tomato"}
```
The file `test_main.py` will contain tests for `main.py`, and might now look like this:

```python
import pytest
from httpx import ASGITransport, AsyncClient

from .main import app

@pytest.mark.anyio
async def test_root():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        response = await ac.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Tomato"}
```
## Run It { #run-it }

You can run the tests as usual in the following way:

<div class="termy">

```console
$ uv run pytest

---> 100%
```

</div>

## In Detail { #in-detail }

This marker `@pytest.mark.anyio` tells pytest that the test function should be called asynchronously:

```python
import pytest
from httpx import ASGITransport, AsyncClient

from .main import app

@pytest.mark.anyio
async def test_root():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        response = await ac.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Tomato"}
```

> **Tip: Tip**
>
>
> Note that the test function now uses `async def`, rather than just `def` as before when using `TestClient`.

We can now create an `AsyncClient` with the application and use `await` to send async requests to it.

```python
import pytest
from httpx import ASGITransport, AsyncClient

from .main import app

@pytest.mark.anyio
async def test_root():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        response = await ac.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Tomato"}
```
This is equivalent to:

```Python
response = client.get("/")
```

...through which we used to make requests to `TestClient`.

> **Tip: Tip**
>
>
> Note that we are using async/await with the new `AsyncClient` — the requests are async.

> **Warning: Warning**
>
>
> If your application needs to run startup and shutdown logic, use `async with LifespanManager(app) as manager` outside the `AsyncClient` block. Pass `ASGITransport(app=manager.app)` to the client so requests can use resources created at startup. See the [asgi-lifespan testing example](https://github.com/florimondmanca/asgi-lifespan#sending-lifespan-events-for-testing).

## Other Asynchronous Function Calls { #other-asynchronous-function-calls }

Since test functions are now async, in addition to sending requests to the FastAPI application in tests, you can now also call (and `await`) other `async` functions, just as you call them anywhere else in your code.

> **Tip: Tip**
>
>
> If you run into a `RuntimeError: Task attached to a different loop` error when integrating async function calls in your test program (for example, when using [MongoDB's MotorClient](https://stackoverflow.com/questions/41584243/runtimeerror-task-attached-to-a-different-loop)), remember to instantiate objects that need an event loop inside async functions. For resources shared across requests, create them in an async [lifespan dependency](https://fastapi.tiangolo.com/advanced/lifespan/#share-an-http-client-across-requests).
