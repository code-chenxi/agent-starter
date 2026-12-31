# Testing: Locking Down Endpoint Behavior with TestClient ⭐

Learning index: [Tutorial - User Guide 49-testing](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/testing/ (MIT license)

## Goals for This Section

- Be able to create a test client with `TestClient` and send requests just like with `httpx`.
- Be able to use `assert` to check status codes and response JSON, writing test functions starting with `test_`.
- Be able to organize application code and test code in separate files.
- Be able to test success and error cases: normal, bad token, resource not found, duplicate creation, etc.

Thanks to [Starlette](https://starlette.dev/testclient/), testing **FastAPI** applications is easy and enjoyable.

It is based on [HTTPX](https://www.python-httpx.org), which in turn is designed based on Requests, so it's very familiar and intuitive.

With it, you can use [pytest](https://docs.pytest.org/) directly with **FastAPI**.

## Using `TestClient` { #using-testclient }

> **Note: Note**
>
>
> To use `TestClient`, first install [`httpx`](https://www.python-httpx.org).
>
> Add it to your project:
>
> ```console
> $ uv add httpx
> ```
>

Import `TestClient`.

Create a `TestClient` passing your **FastAPI** application to it.

Create functions with a name starting with `test_` (this is standard `pytest` convention).

Use the `TestClient` object the same way as you do with `httpx`.

Write simple `assert` statements with the standard Python expressions that you need to check (again, standard `pytest`).

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/")
async def read_main():
    return {"msg": "Hello World"}

client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"msg": "Hello World"}
```
> **Tip: Tip**
>
>
> Note that the test functions are normal `def`, not `async def`.
>
> And the calls to the client are also normal calls, not using `await`.
>
> This allows you to use `pytest` directly without complications.
>

> **Note: Technical Details**
>
>
> You can also use `from starlette.testclient import TestClient`.
>
> **FastAPI** provides the same `starlette.testclient` as `fastapi.testclient` just as a convenience for you, the developer. But it comes directly from Starlette.
>

> **Tip: Tip**
>
>
> If apart from sending requests you want to call `async` functions in your tests (e.g. an async database function), check the [Async Tests](https://fastapi.tiangolo.com/tutorial/.advanced/async-tests/) in the advanced tutorial.
>

## Separating Tests { #separating-tests }

In a real application, you might have your tests in a different file.

Your **FastAPI** application might also be composed of several files/modules, etc.

### **FastAPI** App File { #fastapi-app-file }

Let's say you have a file structure like the one described in [Bigger Applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/):

```
.
├── app
│   ├── __init__.py
│   └── main.py
```
In the file `main.py` you have a **FastAPI** app:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def read_main():
    return {"msg": "Hello World"}
```
### Testing File { #testing-file }

Then you would have a file `test_main.py` with your tests. It could be in the same Python package (a directory with a file `__init__.py`):

``` hl_lines="5"
.
├── app
│   ├── __init__.py
│   ├── main.py
│   └── test_main.py
```
As this file is in the same package, you can use a relative import to import the `app` object from the `main` module (`main.py`):

```python
from fastapi.testclient import TestClient

from .main import app

client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"msg": "Hello World"}
```
...and then the test code is the same as before.

## Testing: Extended Example { #testing-extended-example }

Now let's extend this example and add more details to see how to test different parts.

### Extended **FastAPI** App File { #extended-fastapi-app-file }

Let's continue with the previous file structure:

```
.
├── app
│   ├── __init__.py
│   ├── main.py
│   └── test_main.py
```
Let's say that now the file `main.py` with your **FastAPI** app has some other *path operations*.

There's a `GET` operation that might return an error.

There's a `POST` operation that might return multiple errors.

Both *path operations* require an `X-Token` header.

```python
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

fake_secret_token = "coneofsilence"

fake_db = {
    "foo": {"id": "foo", "title": "Foo", "description": "There goes my hero"},
    "bar": {"id": "bar", "title": "Bar", "description": "The bartenders"},
}

app = FastAPI()

class Item(BaseModel):
    id: str
    title: str
    description: str | None = None

@app.get("/items/{item_id}", response_model=Item)
async def read_main(item_id: str, x_token: Annotated[str, Header()]):
    if x_token != fake_secret_token:
        raise HTTPException(status_code=400, detail="Invalid X-Token header")
    if item_id not in fake_db:
        raise HTTPException(status_code=404, detail="Item not found")
    return fake_db[item_id]

@app.post("/items/")
async def create_item(item: Item, x_token: Annotated[str, Header()]) -> Item:
    if x_token != fake_secret_token:
        raise HTTPException(status_code=400, detail="Invalid X-Token header")
    if item.id in fake_db:
        raise HTTPException(status_code=409, detail="Item already exists")
    fake_db[item.id] = item.model_dump()
    return item
```
### Extended Testing File { #extended-testing-file }

Then you could update `test_main.py` with extended tests:

```python
from fastapi.testclient import TestClient

from .main import app

client = TestClient(app)

def test_read_item():
    response = client.get("/items/foo", headers={"X-Token": "coneofsilence"})
    assert response.status_code == 200
    assert response.json() == {
        "id": "foo",
        "title": "Foo",
        "description": "There goes my hero",
    }

def test_read_item_bad_token():
    response = client.get("/items/foo", headers={"X-Token": "hailhydra"})
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid X-Token header"}

def test_read_nonexistent_item():
    response = client.get("/items/baz", headers={"X-Token": "coneofsilence"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Item not found"}

def test_create_item():
    response = client.post(
        "/items/",
        headers={"X-Token": "coneofsilence"},
        json={"id": "foobar", "title": "Foo Bar", "description": "The Foo Barters"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "id": "foobar",
        "title": "Foo Bar",
        "description": "The Foo Barters",
    }

def test_create_item_bad_token():
    response = client.post(
        "/items/",
        headers={"X-Token": "hailhydra"},
        json={"id": "bazz", "title": "Bazz", "description": "Drop the bazz"},
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid X-Token header"}

def test_create_existing_item():
    response = client.post(
        "/items/",
        headers={"X-Token": "coneofsilence"},
        json={
            "id": "foo",
            "title": "The Foo ID Stealers",
            "description": "There goes my stealer",
        },
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "Item already exists"}
```
Whenever you need the client to pass information in a request, but you don't know how, you can search (Google) how to do it with `httpx`, or how to do it with `requests`, as HTTPX's design is based on Requests.

Then you can just do the same in your tests.

For example:

* To pass a *path* or *query* parameter, add it to the URL.
* To pass a JSON body, pass a Python object (e.g. a `dict`) to the parameter `json`.
* If you need to send *Form Data* instead of JSON, use the `data` parameter.
* To send *headers*, pass a `dict` to the `headers` parameter.
* For *cookies*, pass a `dict` to the `cookies` parameter.

For more information about how to pass data to the backend (using `httpx` or `TestClient`), check the [HTTPX documentation](https://www.python-httpx.org).

> **Note: Note**
>
>
> Note that the `TestClient` expects data that can be converted to JSON, not Pydantic models.
>
> If you have a Pydantic model in your tests and you want to send its data to the application when testing, you can use the `jsonable_encoder` described in [JSON Compatible Encoder](https://fastapi.tiangolo.com/tutorial/encoder/).
>

## Run It { #run-it }

After that, you just need to install `pytest`.

Add it to your project:

```console
$ uv add pytest

---> 100%
```
It will automatically detect the files and tests, execute them, and report the results to you.

Run your tests:

```console
$ uv run pytest

================ test session starts ================
platform linux -- Python 3.6.9, pytest-5.3.5, py-1.8.1, pluggy-0.13.1
rootdir: /home/user/code/superawesome-cli/app
plugins: forked-1.1.3, xdist-1.31.0, cov-2.8.1
collected 6 items

---> 100%

test_main.py ......                            [100%]

================= 1 passed in 0.03s =================
```
## Summary

In one sentence: **`TestClient` tests endpoints in-process and locks down behavior**. Cover all three kinds of cases, and isolate external dependencies with `dependency_overrides`.
