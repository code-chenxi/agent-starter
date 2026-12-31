# Get Current User: From Token to User Object

Learning index: [Tutorial - User Guide 36-security-get-current-user](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/security/get-current-user/ (MIT license)

## Goals for This Section

- Be able to draw the dependency chain `oauth2_scheme` → `get_current_user` → endpoint.
- Be able to write a `get_current_user` dependency that turns a token into the current user object injected into an endpoint.
- Know that the injected user type can be a model, dict, string, or database instance of your choice, not limited to a Pydantic `User`.
- Know that security and dependency injection code is written only once, and many endpoints can reuse the same setup.

In the previous chapter, the security system (based on the dependency injection system) passed a `token` as a `str` to your *path operation function*:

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
But that's not very useful.

Now let's learn how to return the current user.

## Create a User Model { #create-a-user-model }

First, create a Pydantic user model.

The same way you would declare a request body with Pydantic, but you can use it anywhere you want:

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

def fake_decode_token(token):
    return User(
        username=token + "fakedecoded", email="john@example.com", full_name="John Doe"
    )

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    return user

@app.get("/users/me")
async def read_users_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user
```
## Create a `get_current_user` Dependency { #create-a-get-current-user-dependency }

Now create a `get_current_user` dependency.

Remember that dependencies can have sub-dependencies?

`get_current_user` will use `oauth2_scheme` as a dependency.

So, the same way we did in the *path operation* before, our new `get_current_user` dependency will receive a `token` as a `str` from the sub-dependency `oauth2_scheme`:

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

def fake_decode_token(token):
    return User(
        username=token + "fakedecoded", email="john@example.com", full_name="John Doe"
    )

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    return user

@app.get("/users/me")
async def read_users_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user
```
## Get the User { #get-the-user }

Then `get_current_user` uses a (fake) utility function that we created, that receives the token as a `str`, and returns the Pydantic `User` model:

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

def fake_decode_token(token):
    return User(
        username=token + "fakedecoded", email="john@example.com", full_name="John Doe"
    )

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    return user

@app.get("/users/me")
async def read_users_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user
```
## Inject the Current User { #inject-the-current-user }

And then in our *path operation* we can use `get_current_user` with `Depends`:

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

def fake_decode_token(token):
    return User(
        username=token + "fakedecoded", email="john@example.com", full_name="John Doe"
    )

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    return user

@app.get("/users/me")
async def read_users_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user
```
Notice that we declared the type of `current_user` as the Pydantic model `User`.

That helps with autocompletion and type checking inside the function.

> **Tip: Tip**
>
>
> Remember that we also declare request bodies with Pydantic models.
>
> But don't worry, as we are using `Depends`, **FastAPI** won't get confused.
>

> **Tip: Tip**
>
>
> The way the dependency system is designed, you could have different dependencies (different "dependables") returning the same `User` model.
>
> You are not restricted to having only one dependency returning that type of data.
>

## Other Models { #other-models }

Now you can get the current user directly in your *path operation function*, and handle the security mechanisms in the **Dependency Injection** system with `Depends`.

And you can use any model or data you need for your security requirements (in this example, a Pydantic `User` model).

But you are not limited to any specific data model, class or type.

You don't want to have a `username` in your model, but an `id` and `email`? No problem, those tools still work.

You just want a string? Or a dict? Or even a database class model instance? It works the same way.

Actually, maybe it's not a user logging into your application, but a robot, program, or other system that just has an access token? It works the same way.

You can use any model, class, or database you want for your app. **FastAPI** will handle it with the dependency injection system.

## Code Size { #code-size }

This example might seem verbose. After all, this file has the security, the data model utilities, and the *path operations* all together.

But the key is:

**The security and dependency injection code only needs to be written once.**

Even if you write it in a more complex way, you only write it once, in one place. So you can make it as complex as you want.

But then, even if you have thousands of endpoints (*path operations*), they can all use the same security system.

And all your endpoints (or any part of them) can take advantage of those dependencies or any other dependencies.

All your *path operations* can be just 3 lines:

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

def fake_decode_token(token):
    return User(
        username=token + "fakedecoded", email="john@example.com", full_name="John Doe"
    )

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    return user

@app.get("/users/me")
async def read_users_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user
```
## Recap { #recap }

Now you can get the current user directly in your *path operation function*.

With this, we are halfway there with the security.

We just need to add a *path operation* for the user/client to actually send the `username` and `password`.

See you in the next chapter.

## Summary

In one sentence: **a dependency chain turns the token into the current user object injected into the endpoint**. A 401 carries the `WWW-Authenticate` header, and the disabled-user check is a separate layer.
