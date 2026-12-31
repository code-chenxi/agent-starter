# Security - First Steps: The Skeleton of the OAuth2 Password Flow

Learning index: [Tutorial - User Guide 35-security-first-steps](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/security/first-steps/ (MIT license)

## Goals for This Section

- Be able to explain the OAuth2 `password` flow: the frontend sends the username and password to `tokenUrl`, gets a token back, then accesses endpoints with a Bearer header.
- Be able to use `OAuth2PasswordBearer(tokenUrl=...)` to declare a security scheme and inject it as a dependency to get the token string.
- Know that without an `Authorization` Bearer header, the framework directly returns 401.
- Know that this section hasn't implemented the token-issuing endpoint yet, so the authorization form in the docs can't really work yet.

Let's say your **backend** API is in some domain.

And your **frontend** is in another domain or in the same domain but a different path (or in a mobile app).

And you want your frontend to authenticate with the backend using a **username** and **password**.

We can use **OAuth2** to build that with **FastAPI**.

But to save you time and effort reading a long specification just to get a couple of details, let's just use the security utilities provided by **FastAPI**.

## How It Looks { #how-it-looks }

Let's just run the code first to see how it looks, and then come back to understand how it works.

## Create `main.py` { #create-main-py }

Copy the example code below to `main.py`:

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

@app.get("/items/")
async def read_items(token: Annotated[str, Depends(oauth2_scheme)]):
    return {"token": token}
```
## Run It { #run-it }

> **Note: Note**
>
>
> When you run the command `uv add "fastapi[standard]"`, the [`python-multipart`](https://github.com/Kludex/python-multipart) package is automatically installed with **FastAPI**.
>
> But if you use the command `uv add fastapi`, the `python-multipart` package is not included by default.
>
> If you need to install it manually, add it to your project:
>
> ```console
> $ uv add python-multipart
> ```
>
> This is because **OAuth2** uses "form data" for sending the `username` and `password`.
>

Run the example with the following command:

```console
$ uv run fastapi dev

INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```
## Check It { #check-it }

Open the interactive docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

You will see something like:

![Swagger UI: Authorize button and lock icon](assets/35-security-first-steps-official-image01.png)

> **Tip: The Authorize button!**
>
>
> There's a brand new "Authorize" button at the top right.
>
> And a little lock icon at the top right of your *path operation* that you can click.
>

If you click on it, you'll get an authorization form where you can type a `username` and `password` (and other optional fields):

![Swagger UI: OAuth2 authorization popup](assets/35-security-first-steps-official-image02.png)

> **Note: Note**
>
>
> For now, typing anything in the form won't work, we'll implement that later.
>

That's of course not a frontend for final users, but it's a great automatic tool to document the whole API interactively.

It can be used by the frontend team (that might be you too).

It can also be used by third party applications and systems.

And you can also use it to debug, inspect, and test the same application.

## The `password` Flow { #the-password-flow }

Now let's come back to understanding those things.

The `password` "flow" is one of the ways defined in OAuth2 to handle security and authentication.

OAuth2 was designed so that the backend or API could be independent of the server that authenticates the user.

But in this case, the same **FastAPI** application will handle the API and the authentication.

So, let's review it from that simplified point of view:

* The user types the `username` and `password` in the frontend, and hits `Enter`.
* The frontend (running in the user's browser) sends that `username` and `password` to a specific URL in our API (declared with `tokenUrl="token"`).
* The API checks that `username` and `password`, and responds with a "token" (we haven't implemented any of this yet).
    * A "token" is just a string with some content that we can use later to verify this user.
    * Normally, a token is set to expire after some time.
        * So, the user will need to log in again at some point later.
        * And if the token is stolen, the risk is less. It's not like a key that will work forever (in most cases).
* The frontend stores that token temporarily somewhere.
* The user clicks in the frontend to go to another section of the frontend app.
* The frontend needs to fetch some more data from the API.
    * But that endpoint requires authentication.
    * So, to authenticate with our API, it sends an `Authorization` header with a value of `Bearer ` plus the token.
    * If the token contains `foobar`, the content of the `Authorization` header would be: `Bearer ...`.

## **FastAPI**'s `OAuth2PasswordBearer` { #fastapis-oauth2passwordbearer }

**FastAPI** provides several tools, at different levels of abstraction, to implement these security features.

This example will use the **OAuth2** **Password** flow, using **Bearer** tokens, with the class `OAuth2PasswordBearer`.

> **Note: Note**
>
>
> A "Bearer" token is not the only option.
>
> But it fits our use case well.
>
> And it is probably the best option for most use cases, unless you are an OAuth2 expert and know exactly why another option fits your needs better.
>
> In that case, **FastAPI** also provides you with the building blocks to do it.
>

When creating an instance of the `OAuth2PasswordBearer` class you pass in the `tokenUrl` parameter. This parameter contains the URL that the client (the frontend running in the user's browser) will use to send the `username` and `password` in order to get a token.

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

@app.get("/items/")
async def read_items(token: Annotated[str, Depends(oauth2_scheme)]):
    return {"token": token}
```
> **Tip: Tip**
>
>
> Here `tokenUrl="token"` refers to a relative URL `token` that we haven't created yet. As it's a relative URL, it's equivalent to `./token`.
>
> As we are using a relative URL, if your API was located at `https://example.com/`, then it would refer to `https://example.com/token`. But if your API was located at `https://example.com/api/v1/`, then it would refer to `https://example.com/api/v1/token`.
>
> Using a relative URL is important to make sure your application keeps working even in advanced use cases like [Behind a Proxy](https://fastapi.tiangolo.com/tutorial/..advanced/behind-a-proxy/).
>

That parameter doesn't create that endpoint / *path operation*, but declares that the client should use the URL `/token` to get the token. That information is used in OpenAPI, and then in the interactive API documentation systems.

We will also create that actual path operation very soon.

> **Note: Note**
>
>
> If you are a very strict "Pythonista", you might not like that the parameter is named `tokenUrl` instead of `token_url`.
>
> That's because it's the same name as in the OpenAPI specification. That way, when you need to dig deeper in these security schemes, you can copy-paste and search for more information.
>

The variable `oauth2_scheme` is an instance of `OAuth2PasswordBearer`, but it is also a "callable".

It could be called like:

```Python
oauth2_scheme(some, parameters)
```
So, it can be used with `Depends`.

### Use It { #use-it }

Now you can use that `oauth2_scheme` as a dependency with `Depends`.

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

@app.get("/items/")
async def read_items(token: Annotated[str, Depends(oauth2_scheme)]):
    return {"token": token}
```
That dependency will provide a `str` that is assigned to the parameter `token` of our *path operation function*.

**FastAPI** will use this to define a "security scheme" in the OpenAPI schema (and then in the automatic API docs).

> **Note: Technical Details**
>
>
> **FastAPI** knows that it can use the `OAuth2PasswordBearer` (that we declared as a dependency) to define a security scheme in OpenAPI because it inherits from `fastapi.security.oauth2.OAuth2`, and that one inherits from `fastapi.security.base.SecurityBase`.
>
> All the security tools that integrate with OpenAPI (and the automatic API docs) inherit from `SecurityBase`, that's how **FastAPI** knows how to integrate them in OpenAPI.
>

## What It Does { #what-it-does }

It will look in the request for the `Authorization` header, check if the value is `Bearer ` plus some token, and will return the token as a `str`.

If it doesn't see an `Authorization` header, or the value doesn't have a `Bearer ` token, it will respond with a 401 status code error (`UNAUTHORIZED`) directly.

You don't even have to check if the token exists to return an error. You can be sure that if your function is executed, it will have a `str` token.

You can already try it in the interactive docs:

![Swagger UI: unauthenticated returns 401](assets/35-security-first-steps-official-image03.png)

We are not validating the token yet, but it's a start.

## Recap { #recap }

With just 3 or 4 more lines you already have a first security mechanism in place.

## Summary

In one sentence: **first build the shape of the OAuth2 password flow: `/token` issues a token, business endpoints carry `Bearer ...`**. The token in this section is fake; later sections make it real step by step.
