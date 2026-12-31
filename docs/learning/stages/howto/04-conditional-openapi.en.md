# Configure OpenAPI Conditionally

Learning index: [How-To 04-conditional-openapi](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/how-to/conditional-openapi/ (MIT license)

## Goals for This Section

- Know what each of the three switches `openapi_url`, `docs_url`, and `redoc_url` controls;
- Be able to use environment variables / configuration to decide whether to expose the documentation in production;
- Understand that turning off the documentation is not the same as turning off the API, and security cannot rely only on hiding the documentation.

If needed, you can use settings and environment variables to configure OpenAPI conditionally per environment, or even disable it completely.

## About Security, APIs, and Docs { #about-security-apis-and-docs }

Hiding the documentation interface in production should not be the way to protect your API.

It doesn't add any extra security to your API; the *path operations* will still be available in their original locations.

If there is a security vulnerability in your code, it still exists.

Hiding the documentation only makes it harder to understand how to interact with the API, and may make debugging in production harder for you. This can largely be seen as a form of [security through obscurity](https://en.wikipedia.org/wiki/Security_through_obscurity).

If you want to protect your API, there are many better measures, for example:

* Make sure to define well-formed Pydantic models for request bodies and responses.
* Use dependencies to configure the required permissions and roles.
* Never store plaintext passwords, only password hashes.
* Implement and use mature cryptography tools, such as pwdlib and JWT tokens, etc.
* Use OAuth2 scopes where needed to add more fine-grained permission control.
* ...etc.

Nevertheless, you may indeed have very specific use cases where you need to disable the API documentation in some environments (for example, production), or decide based on environment variable configuration.

## Conditional OpenAPI from Settings and Env Vars { #conditional-openapi-from-settings-and-env-vars }

You can easily use the same Pydantic settings to configure the generated OpenAPI and documentation UI.

For example:

```python
from fastapi import FastAPI
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openapi_url: str = "/openapi.json"


settings = Settings()

app = FastAPI(openapi_url=settings.openapi_url)


@app.get("/")
def root():
    return {"message": "Hello World"}
```

Here we declare a settings item `openapi_url`, whose default value is likewise `"/openapi.json"`.

Then we use it when creating the `FastAPI` app.

Next, you can disable OpenAPI (including the documentation UI) by setting the environment variable `OPENAPI_URL` to an empty string, for example:

```console
$ OPENAPI_URL= uvicorn main:app

<span style="color: green;">INFO</span>:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

Then if you visit `/openapi.json`, `/docs`, or `/redoc`, you will get a `404 Not Found` error, for example:

```JSON
{
    "detail": "Not Found"
}
```
