# Lifespan Events ⭐

Learning index: [Advanced User Guide 21-lifespan](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/lifespan/ (MIT License)

## Objectives for This Section

- Be able to use Depends(scope="lifespan") to create a shared resource at startup
- Know that before yield is startup and after yield is shutdown cleanup
- Be able to inject the resource into path operations via dependencies and share it across requests
- Be able to pass a lifespan context manager with FastAPI(lifespan=...)
- Know that on_event startup/shutdown events are deprecated

Using `Depends(your_dependency, scope="lifespan")` lets you create a resource once at startup and share it across requests. This is a **lifespan dependency**. Its value is available throughout the app's entire **lifespan**, from startup until shutdown.

You can write the dependency with `def` or `async def`. If the resource needs no cleanup, return it with `return`. Otherwise, return it with `yield` and put the cleanup code after the `yield`. FastAPI will run that cleanup code at shutdown.

Some use cases include:

* Database connection pools.
* HTTP clients.
* Machine learning models.

## Share an HTTP Client Across Requests { #share-an-http-client-across-requests }

Suppose you want an update checker to be able to read the latest FastAPI version, and also want users to see what's new. You can provide version information in JSON format at `/version` and release notes in text format at `/release-notes`. Both need to fetch the latest release from GitHub. Sharing an HTTP client lets them reuse an established GitHub connection.

Install the HTTP client with `uv add httpx2`. Save this example as `main.py`, then run `uv run fastapi dev`.

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import PlainTextResponse
from httpx2 import AsyncClient

app = FastAPI()

def github_api_url() -> str:
    return "https://api.github.com"

async def github_client(
    base_url: Annotated[str, Depends(github_api_url, scope="lifespan")],
):
    async with AsyncClient(base_url=base_url) as client:
        yield client

GitHubDep = Annotated[AsyncClient, Depends(github_client, scope="lifespan")]

async def get_latest_release(github: GitHubDep) -> dict:
    response = await github.get("/repos/fastapi/fastapi/releases/latest")
    response.raise_for_status()
    return response.json()

ReleaseDep = Annotated[dict, Depends(get_latest_release)]

@app.get("/version")
async def read_version(release: ReleaseDep):
    return {"version": release["tag_name"]}

@app.get("/release-notes", response_class=PlainTextResponse)
async def read_release_notes(release: ReleaseDep):
    return release["body"] or ""
```
Open [`/version`](http://127.0.0.1:8000/version) to see the latest version, then open [`/release-notes`](http://127.0.0.1:8000/release-notes) to read that version's release notes.

### Choose What Runs at Startup { #choose-what-runs-at-startup }

`Depends(github_client, scope="lifespan")` tells FastAPI to call `github_client()` once at startup. The `async with` block opens the client, and `yield` makes it available to requests. At shutdown, the block exits and closes the client. If you run [multiple workers](https://fastapi.tiangolo.com/deployment/server-workers/), each worker will have its own client.

A lifespan dependency can itself depend on other lifespan dependencies. Here, `github_client()` needs the GitHub API URL, so it also declares `github_api_url` with `scope="lifespan"`. FastAPI obtains the URL first, then passes it to `github_client()`.

Both *path operations* declare `get_latest_release()` via `ReleaseDep`. This regular dependency uses the shared client to fetch the release on each request, so newly published versions can be seen without restarting the app.

To test these two routes with a known release, see [Testing Lifespan Dependencies](https://fastapi.tiangolo.com/advanced/testing-lifespan/).

### Run a Dependency for the Whole Application { #run-a-dependency-for-the-whole-application }

Sometimes, even if no endpoint needs a task's return value, you want to run it at startup. For example, the [SQL tutorial](https://fastapi.tiangolo.com/tutorial/sql-databases/#create-database-tables-on-startup) registers the table-creation function as an app-level dependency.

```Python
app = FastAPI(dependencies=[Depends(create_db_and_tables, scope="lifespan")])
```

FastAPI will create the tables before handling requests. If that task also needs cleanup, it can use `yield` like `github_client()`.

When accessing a database, you can share an engine or connection pool across requests. Provide each request with its own [database session](https://fastapi.tiangolo.com/tutorial/sql-databases/#create-a-session-dependency) so it can commit or roll back its own transaction.

## Included Routers and Mounted Applications { #included-routers-and-mounted-applications }

Routes added via `app.include_router()` belong to the main app. Even if only one of those routes uses a lifespan dependency, FastAPI will initialize it at app startup.

[Mounted sub-applications](https://fastapi.tiangolo.com/advanced/sub-applications/) have their own lifespan. Starting the main app only runs the main app's lifespan.

## Use a Lifespan Context Manager { #use-a-lifespan-context-manager }

For startup and shutdown logic in FastAPI, the [lifespan dependencies](#share-an-http-client-across-requests) introduced above are recommended. They let your *path operations* and other dependencies use resources created at startup via `Depends()`.

FastAPI also supports Starlette's lower-level lifespan interface. If you already have a lifespan handler, or a library provides one, you can pass that function directly to `FastAPI(lifespan=...)`. In the example below, `@asynccontextmanager` lets you write the handler as an async function with `yield`.

```python
from contextlib import asynccontextmanager

from fastapi import FastAPI

def fake_answer_to_everything_ml_model(x: float):
    return x * 42

ml_models = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the ML model
    ml_models["answer_to_everything"] = fake_answer_to_everything_ml_model
    yield
    # Clean up the ML models and release the resources
    ml_models.clear()

app = FastAPI(lifespan=lifespan)

@app.get("/predict")
async def predict(x: float):
    result = ml_models["answer_to_everything"](x)
    return {"result": result}
```
In this example, the code before `yield` makes the model available to `/predict`. The code after `yield` cleans up the model when the app shuts down.

To convert this example to a lifespan dependency, remove `@asynccontextmanager` and the unused `app` parameter. Then register that function as an [app-level dependency](#run-a-dependency-for-the-whole-application).

## Alternative Events (Deprecated) { #alternative-events-deprecated }

The `@app.on_event("startup")` and `@app.on_event("shutdown")` decorators are deprecated. To migrate the initialization and cleanup logic from the two event handlers into one lifespan dependency, put the initialization code before `yield` and the cleanup code after it. If you pass a `lifespan` handler to `FastAPI()`, FastAPI will skip the deprecated event handlers.

## Technical Details { #technical-details }

App startup and shutdown are part of the [ASGI lifespan protocol](https://asgi.readthedocs.io/en/latest/specs/lifespan.html). You can also learn more about [lifespan handlers in Starlette](https://starlette.dev/lifespan/).
