# Sub-Applications - Mounts

Learning index: [Advanced User Guide 17-sub-applications](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/sub-applications/ (MIT License)

## Goals for this section

- Be able to mount an independent sub-application with `app.mount`
- Be able to access the main application's and the sub-application's own docs separately
- Know that a sub-application has its own independent OpenAPI and documentation UI
- Know that mounting relies on `root_path` to handle the path prefix and can be nested

If you need two independent FastAPI applications, with their own independent OpenAPI and documentation UIs, you need to set up a main application and **mount** one (or more) sub-applications.

## Mounting a **FastAPI** Application { #mounting-a-fastapi-application }

**Mounting** means adding a completely **independent** application in a specific path, and then having the sub-application, with its declared *path operations*, handle everything under that path.

### Top-Level Application { #top-level-application }

First, create the main (top-level) **FastAPI** application and its *path operations*:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/app")
def read_main():
    return {"message": "Hello World from main app"}

subapi = FastAPI()

@subapi.get("/sub")
def read_sub():
    return {"message": "Hello World from sub API"}

app.mount("/subapi", subapi)
```
### Sub-Application { #sub-application }

Next, create the sub-application and its *path operations*.

A sub-application is just another standard FastAPI application, but this is the application that will be **mounted**:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/app")
def read_main():
    return {"message": "Hello World from main app"}

subapi = FastAPI()

@subapi.get("/sub")
def read_sub():
    return {"message": "Hello World from sub API"}

app.mount("/subapi", subapi)
```
### Mount the Sub-Application { #mount-the-sub-application }

In the top-level application `app`, mount the sub-application `subapi`.

In this example, the sub-application is mounted under the path `/subapi`:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/app")
def read_main():
    return {"message": "Hello World from main app"}

subapi = FastAPI()

@subapi.get("/sub")
def read_sub():
    return {"message": "Hello World from sub API"}

app.mount("/subapi", subapi)
```
### Check the Automatic API Docs { #check-the-automatic-api-docs }

Now, run the `fastapi` command:

<div class="termy">

```console
$ uv run fastapi dev

<span style="color: green;">INFO</span>:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

</div>

Then open the docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

The image below shows the main application's API docs, including only its own *path operations*.

![The main application docs only include the main application's own path operations](assets/17-sub-applications-official-image01.png)

Then check the sub-application docs at [http://127.0.0.1:8000/subapi/docs](http://127.0.0.1:8000/subapi/docs).

The image below shows the sub-application's API docs, also including only its own *path operations*, all of them under the `/subapi` sub-path prefix.

![The sub-application docs only include the path operations under the /subapi prefix](assets/17-sub-applications-official-image02.png)

Both user interfaces work correctly, because the browser can communicate with each specified application or sub-application.

### Technical Details: `root_path` { #technical-details-root-path }

When mounting a sub-application as above, FastAPI uses the `root_path` mechanism in the ASGI specification to handle communication between the mounted sub-application paths.

This way, the sub-application can use the path prefix for the automatic docs.

And a sub-application can mount sub-applications of its own, everything will work correctly, and FastAPI can handle all the `root_path`s automatically.

For more about `root_path` and how to use `root_path` explicitly, see the chapter [Behind a Proxy](https://fastapi.tiangolo.com/advanced/behind-a-proxy/).
