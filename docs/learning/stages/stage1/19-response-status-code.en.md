# Response Status Code ⭐

Learning index: [Tutorial - User Guide 19-response-status-code](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/response-status-code/ (MIT license)

## Goals for this section

- Be able to declare the response status code with `status_code` in the decorator
- Know the meanings of common status codes such as 200/201/204
- Be able to use the `fastapi.status` shortcut variables instead of numeric status codes
- Know that the status code is recorded in the OpenAPI documentation

The same way you can specify a response model, you can also declare the HTTP status code used for the response with the parameter `status_code` in any of the *path operations*:

* `@app.get()`
* `@app.post()`
* `@app.put()`
* `@app.delete()`
* etc.

```python
from fastapi import FastAPI

app = FastAPI()

@app.post("/items/", status_code=201)
async def create_item(name: str):
    return {"name": name}
```

> **Note**
>
>
> Remember that `status_code` is a parameter of the **decorator** method (`get`, `post`, etc). Not of your *path operation function*, as all the parameters and body.
>

The `status_code` parameter receives the number with the HTTP status code.

> **Note**
>
>
> `status_code` can also receive an `IntEnum`, such as Python's [`http.HTTPStatus`](https://docs.python.org/3/library/http.html#http.HTTPStatus).
>

It will:

* Return that status code in the response.
* Document it as such in the OpenAPI schema (and so, in the user interfaces):

![Swagger UI: response status code 201](assets/19-response-status-code-official-image01.png)

> **Note**
>
>
> Some response status codes indicate that the response has no body (see the next section).
>
> FastAPI will know that, and will generate OpenAPI docs that state there is no response body.
>

## About HTTP status codes { #about-http-status-codes }

> **Note**
>
>
> If you already know about HTTP status codes, skip to the next section.
>

In HTTP, you send a numeric status code of 3 digits as part of the response.

These status codes have an associated name to recognize them, but the important part is the number.

In short:

* `100 - 199` are for "Information". You rarely use them directly. Responses with these status codes can't have a body.
* **`200 - 299`** are for "Successful" responses. These are the ones you would use the most.
    * `200` is the default status code, it means everything was "OK".
    * `201` means "Created", commonly used after creating a new record in the database.
    * `204` means "No Content", this is a special case, this response is used when there's no content to return to the client, and so, the response must not have a body.
* **`300 - 399`** are for "Redirection". Responses with these status codes may or may not have a body, except `304`, "Not Modified", that one must not have a body.
* **`400 - 499`** are for "Client error" responses. This is probably the second most common type you would use.
    * `404`, for a "Not Found" response.
    * For a generic error from the client, you can just use `400`.
* `500 - 599` are for server errors. You almost never use them directly. When something goes wrong in some part of your application code, or server, it will automatically return one of these status codes.

> **Tip**
>
>
> To learn more about each status code and which one is for what, check the [<abbr title="Mozilla Developer Network">MDN</abbr> documentation about HTTP status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status).
>

## Shortcut to remember the names { #shortcut-to-remember-the-names }

Back to the previous example:

```python
from fastapi import FastAPI

app = FastAPI()

@app.post("/items/", status_code=201)
async def create_item(name: str):
    return {"name": name}
```

the status code `201` means "Created".

But you don't have to memorize what each code means.

You can use the shortcut variables from `fastapi.status`.

```python
from fastapi import FastAPI, status

app = FastAPI()

@app.post("/items/", status_code=status.HTTP_201_CREATED)
async def create_item(name: str):
    return {"name": name}
```

They are just a convenience, they hold the same number code, but so that you can use the editor autocompletion:

![Editor: completion for status.HTTP_201_CREATED](assets/19-response-status-code-official-image02.png)

> **Note: Technical details**
>
>
> You could also use `from starlette import status`.
>
> **FastAPI** provides the same `starlette.status` as `fastapi.status` just as a convenience for you, the developer. But it comes directly from Starlette.
>

## Changing the default { #changing-the-default }

Later in the [Advanced User Guide](https://fastapi.tiangolo.com/tutorial/.advanced/response-change-status-code/) you will see how to return a different status code than the default you declare here.

## Summary

In one sentence: **put a fixed success code in the decorator's status_code, and inject Response to change the code dynamically**. 201 for creation, 204 for deletion with no content, 200 by default.
