# FastAPI Features

Learning index: [Tutorial - User Guide 00-features](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/features/ (MIT license)

## Goals for this section

- Know FastAPI's key features: fast, fast to code, fewer bugs, intuitive, easy, short, robust, standards-based
- Know that it is based on the open standards OpenAPI and JSON Schema, and automatically generates interactive documentation
- Know that it uses only modern Python type hints for declarations, and one declaration takes effect in many places

FastAPI is a modern, fast (high-performance) web framework for building APIs with Python, based on standard Python type hints.

Key features:

- **Fast**: Very high performance, on par with **NodeJS** and **Go** (thanks to Starlette and Pydantic). One of the fastest Python frameworks available.
- **Fast to code**: Increase the speed to develop features by about 200% to 300%. *
- **Fewer bugs**: Reduce about 40% of human (developer) induced errors. *
- **Intuitive**: Great editor support. *Completion* everywhere. Less time debugging.
- **Easy**: Designed to be easy to use and learn. Less time reading docs.
- **Short**: Minimize code duplication. Multiple features from each parameter declaration. Fewer bugs.
- **Robust**: Get production-ready code. With automatic interactive documentation.
- **Standards-based**: Based on (and fully compatible with) the open standards for APIs: OpenAPI (previously known as Swagger) and JSON Schema.

* Based on estimates from tests in an internal development team building production applications.

## Based on open standards

- **OpenAPI**: The open standard for creating APIs, including declarations of path operations, parameters, request bodies, security, etc.
- **JSON Schema**: The standard for schema definitions of JSON data.
- **OAuth2**, **OpenID Connect**, and other security standards work out of the box.

Based on these standards, FastAPI automatically generates interactive API documentation (Swagger UI and ReDoc), and can also generate client code.

## Automatic docs

Once you have declared your path operations, `/docs` provides interactive API documentation, `/redoc` provides another documentation interface, and `/openapi.json` is the machine-readable OpenAPI specification.

## Just modern Python

It is all based on Python type hints (powered by Pydantic). Declare once, and it takes effect everywhere: editor completion, data validation, automatic documentation, and dependency injection all read the same declaration.

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/items/{item_id}")
async def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}
```

## Even more features

The features provided by Starlette, such as WebSocket, GraphQL, background tasks, startup/shutdown events, test client, CORS, GZip, static files, sessions and cookies, can all be used directly in FastAPI; the editor support, data validation and settings management provided by Pydantic likewise work out of the box.
