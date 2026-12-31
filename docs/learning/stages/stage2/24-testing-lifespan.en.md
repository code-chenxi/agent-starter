# Testing Lifespan

Learning index: [Advanced User Guide 24-testing-lifespan](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/testing-lifespan/ (MIT License)

## Objectives for This Section

- Know to use with TestClient(app) to trigger startup and cleanup logic
- Be able to override the shared lifespan dependency for offline testing
- Know that the override must be set before entering the with block and removed in finally
- Know that apps with FastAPI(lifespan=...) also use the same with pattern

To test *path operations* that use lifespan dependencies, send requests inside a `with TestClient(app) as client` block. Entering the block runs the startup logic, and leaving it runs the cleanup logic.

For example, both `/version` and `/release-notes` in [Lifespan Dependencies](https://fastapi.tiangolo.com/advanced/lifespan/#share-an-http-client-across-requests) use GitHub. Override the shared HTTP client once to test both routes offline with a known release.

## Test with a Fixed GitHub Response { #test-with-a-fixed-github-response }

Configure a `MockTransport` for the app's HTTP client so it calls `github_response()` on every outgoing request. That function returns a release with a known version number and release notes.

Place an empty `__init__.py` and the `test_main.py` below next to `main.py`, so the tests import the app from `.main`.

```python
from fastapi.testclient import TestClient
from httpx2 import AsyncClient, MockTransport, Request, Response

from .main import app, github_client

def github_response(request: Request):
    assert request.url.path == "/repos/fastapi/fastapi/releases/latest"
    return Response(200, json={"tag_name": "1.2.3", "body": "Added CSV export."})

async def override_github_client():
    async with AsyncClient(
        base_url="https://api.github.com", transport=MockTransport(github_response)
    ) as client:
        yield client

def test_release():
    app.dependency_overrides[github_client] = override_github_client
    try:
        with TestClient(app) as client:
            response = client.get("/version")
            assert response.status_code == 200
            assert response.json() == {"version": "1.2.3"}

            notes = client.get("/release-notes")
            assert notes.status_code == 200
            assert notes.text == "Added CSV export."
    finally:
        del app.dependency_overrides[github_client]
```
Run `uv run pytest`. FastAPI looks up lifespan dependencies at startup, so the test sets `app.dependency_overrides[github_client]` **before entering** `with TestClient(app)`. Inside the block, the two requests read the test release's version number and release notes. Leaving the block closes the shared HTTP client. Removing the [dependency override](https://fastapi.tiangolo.com/advanced/testing-dependencies/) in `finally` restores the original dependency for subsequent tests.

Apps that pass a lifespan handler via `FastAPI(lifespan=...)` also use the same `with TestClient(app)` pattern.
