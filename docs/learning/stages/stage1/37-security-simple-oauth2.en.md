# Simple OAuth2: Making the Login Check Real

Learning index: [Tutorial - User Guide 37-security-simple-oauth2](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/security/simple-oauth2/ (MIT license)

## Goals for This Section

- Be able to use `OAuth2PasswordRequestForm` to receive the login form, and write a `/token` endpoint that looks up the user, checks the password, and issues a token.
- Know that a non-existent username and a mismatched password return the same error message.
- Know that passwords must not be stored in plain text but as hashes, and that this section's `fake_hash` is only a demo.
- Be able to explain that this section's token is just the username and decoding it provides no security at all, and that the disabled-user check is a separate dependency layer.

In this chapter we'll add the missing parts to the example from the previous chapter to have a complete security flow.

## Get the `username` and `password` { #get-the-username-and-password }

First, let's get the `username` and `password` using **FastAPI** security utilities.

OAuth2 specifies that when using the "password flow" (which is what we're using) the client/user must send `username` and `password` fields as form data.

And the spec says that the fields must be exactly named `username` and `password`, so you can't use a different name like `user-name` or `email`.

But don't worry, you can still show the name you want in the frontend to the final user.

And you can still use whatever name you need in your database model.

But for the login *path operation* you need to use those names `username` and `password` to be compatible with the spec (and e.g. to get the integration with the API docs).

The spec also requires them to be sent as form data, not JSON.

### `scope` { #scope }

OAuth2 also has a way for the client to send another form field "**`scope`**".

The form field name is `scope` (in singular), but it's actually a long string with scopes separated by spaces.

Each **scope** is just a string without spaces.

They are normally used to declare specific security permissions, for example:

* A common use case is `users:read` or `users:write`.
* Facebook / Instagram use `instagram_basic`.
* Google uses `https://www.googleapis.com/auth/drive`.

> **Note: Note**
>
>
> In OAuth2 a "**scope**" is just a string that declares a specific permission required.
>
> It doesn't matter if it has colons (`:`) or is a URL.
>
> Those details are implementation specific.
>
> For OAuth2, they are just strings.
>

## Code to Get the `username` and `password` { #code-to-get-the-username-and-password }

Now, use the **FastAPI** tools to get the username and password.

### `OAuth2PasswordRequestForm` { #oauth2passwordrequestform }

First import `OAuth2PasswordRequestForm`, and then use it as a dependency in the `/token` *path operation* with `Depends`.

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": "fakehashedsecret",
        "disabled": False,
    },
    "alice": {
        "username": "alice",
        "full_name": "Alice Wonderson",
        "email": "alice@example.com",
        "hashed_password": "fakehashedsecret2",
        "disabled": True,
    },
}

app = FastAPI()

def fake_hash_password(password: str):
    return "fakehashed" + password

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

class UserInDB(User):
    hashed_password: str

def get_user(db, username: str):
    if username in db:
        user_dict = db[username]
        return UserInDB(**user_dict)

def fake_decode_token(token):
    # This doesn't provide any security at all
    # Check the next version
    user = get_user(fake_users_db, token)
    return user

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    return {"access_token": user.username, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user
```
`OAuth2PasswordRequestForm` is a class dependency that declares a form body with:

* `username`
* `password`
* An optional `scope` field as a big string, composed of strings separated by spaces.
* An optional `grant_type`.

> **Tip: Tip**
>
>
> The OAuth2 spec actually *requires* a field `grant_type` with a fixed value of `password`, but `OAuth2PasswordRequestForm` doesn't enforce it.
>
> If you want to enforce it, use `OAuth2PasswordRequestFormStrict` instead of `OAuth2PasswordRequestForm`.
>

* An optional `client_id` (we won't use it in this example).
* An optional `client_secret` (we won't use it in this example).

> **Note: Note**
>
>
> `OAuth2PasswordRequestForm` is not a special class in **FastAPI** like `OAuth2PasswordBearer`.
>
> **FastAPI** recognizes `OAuth2PasswordBearer` as a security scheme. And that is how it can add it to OpenAPI.
>
> But `OAuth2PasswordRequestForm` is just a class dependency that you could have written yourself, or you could have declared `Form` parameters directly.
>
> But as this is such a common use case, **FastAPI** provides it directly for you to simplify it.
>

### Use the Form Data { #use-the-form-data }

> **Tip: Tip**
>
>
> The instance of the class dependency `OAuth2PasswordRequestForm` doesn't have an attribute `scope` with the big string with spaces, but it has a `scopes` attribute with a list of each scope string that was sent.
>
> In this example we won't use `scopes`, but you could use it if you needed to.
>

Now you can use the `username` form field to get the user from our (fake) database.

If the user doesn't exist, we return an error saying **incorrect username or password**.

We use the `HTTPException` to show that error:

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": "fakehashedsecret",
        "disabled": False,
    },
    "alice": {
        "username": "alice",
        "full_name": "Alice Wonderson",
        "email": "alice@example.com",
        "hashed_password": "fakehashedsecret2",
        "disabled": True,
    },
}

app = FastAPI()

def fake_hash_password(password: str):
    return "fakehashed" + password

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

class UserInDB(User):
    hashed_password: str

def get_user(db, username: str):
    if username in db:
        user_dict = db[username]
        return UserInDB(**user_dict)

def fake_decode_token(token):
    # This doesn't provide any security at all
    # Check the next version
    user = get_user(fake_users_db, token)
    return user

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    return {"access_token": user.username, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user
```
### Check the Password { #check-the-password }

We got the user from the database, but we still have to check the password.

First, we put that data in the Pydantic `UserInDB` model.

Remember that we never save the plain password, we have a (fake) hashed password system.

And if the password doesn't match, we return the same error.

#### Password Hashing { #password-hashing }

**Hashing** means converting some content (a password in this case) into a sequence of bytes (just a string) that looks like gibberish.

Whenever you pass exactly the same content (exactly the same password) you get exactly the same gibberish.

But you can't convert the gibberish back to get the password.

#### Why Use Password Hashing { #why-use-password-hashing }

If your database is stolen, the thief won't get your users' plain text passwords, only the hashes.

And then the thief won't be able to try to use that password in another application (as many users use the same password everywhere, that's dangerous).

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": "fakehashedsecret",
        "disabled": False,
    },
    "alice": {
        "username": "alice",
        "full_name": "Alice Wonderson",
        "email": "alice@example.com",
        "hashed_password": "fakehashedsecret2",
        "disabled": True,
    },
}

app = FastAPI()

def fake_hash_password(password: str):
    return "fakehashed" + password

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

class UserInDB(User):
    hashed_password: str

def get_user(db, username: str):
    if username in db:
        user_dict = db[username]
        return UserInDB(**user_dict)

def fake_decode_token(token):
    # This doesn't provide any security at all
    # Check the next version
    user = get_user(fake_users_db, token)
    return user

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    return {"access_token": user.username, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user
```
#### About `**user_dict` { #about-user-dict }

`UserInDB(**user_dict)` means:

*Pass the keys and values of the `user_dict` directly as keyword arguments, equivalent to:*

```Python
UserInDB(
    username=user_dict["username"],
    email=user_dict["email"],
    full_name=user_dict["full_name"],
    disabled=user_dict["disabled"],
    hashed_password=user_dict["hashed_password"],
)
```
> **Note: Note**
>
>
> For a more complete description of `**user_dict`, check the docs for [**Extra Models**](https://fastapi.tiangolo.com/tutorial/.extra-models/#about-user-in-model-dump).
>

## Return the Token { #return-the-token }

The response of the `token` endpoint must be a JSON object.

It should have a `token_type`. In our case, as we are using **Bearer** tokens, the token type should be "**`bearer`**".

And it should have an `access_token` field, with a string containing our access token.

For this simple example, we will return as the token just the `username`, but that's very insecure.

> **Tip: Tip**
>
>
> In the next chapter you will see a real security mechanism, with hashed passwords and <abbr title="JSON Web Tokens">JWT</abbr> tokens.
>
> But for now, let's just focus on the specific details needed.
>

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": "fakehashedsecret",
        "disabled": False,
    },
    "alice": {
        "username": "alice",
        "full_name": "Alice Wonderson",
        "email": "alice@example.com",
        "hashed_password": "fakehashedsecret2",
        "disabled": True,
    },
}

app = FastAPI()

def fake_hash_password(password: str):
    return "fakehashed" + password

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

class UserInDB(User):
    hashed_password: str

def get_user(db, username: str):
    if username in db:
        user_dict = db[username]
        return UserInDB(**user_dict)

def fake_decode_token(token):
    # This doesn't provide any security at all
    # Check the next version
    user = get_user(fake_users_db, token)
    return user

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    return {"access_token": user.username, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user
```
> **Tip: Tip**
>
>
> According to the specification, you should return a JSON with the `access_token` and the `token_type`, as in this example.
>
> That's the only thing you have to do in your code, making sure to use those JSON keys.
>
> That's almost the only thing you have to keep in mind and do correctly according to the specification.
>
> **FastAPI** takes care of the rest.
>

## Update the Dependencies { #update-the-dependencies }

Now let's update the dependencies.

We want to get the `current_user` only if the user is active.

For that, we create an additional dependency `get_current_active_user` that in turn uses `get_current_user` as a dependency.

Both dependencies will raise HTTP errors if the user doesn't exist or is inactive.

So, in our endpoint, we can get the user only if the user exists, is authenticated, and is active:

```python
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

fake_users_db = {
    "johndoe": {
        "username": "johndoe",
        "full_name": "John Doe",
        "email": "johndoe@example.com",
        "hashed_password": "fakehashedsecret",
        "disabled": False,
    },
    "alice": {
        "username": "alice",
        "full_name": "Alice Wonderson",
        "email": "alice@example.com",
        "hashed_password": "fakehashedsecret2",
        "disabled": True,
    },
}

app = FastAPI()

def fake_hash_password(password: str):
    return "fakehashed" + password

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class User(BaseModel):
    username: str
    email: str | None = None
    full_name: str | None = None
    disabled: bool | None = None

class UserInDB(User):
    hashed_password: str

def get_user(db, username: str):
    if username in db:
        user_dict = db[username]
        return UserInDB(**user_dict)

def fake_decode_token(token):
    # This doesn't provide any security at all
    # Check the next version
    user = get_user(fake_users_db, token)
    return user

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    user = fake_decode_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user_dict = fake_users_db.get(form_data.username)
    if not user_dict:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    user = UserInDB(**user_dict)
    hashed_password = fake_hash_password(form_data.password)
    if not hashed_password == user.hashed_password:
        raise HTTPException(status_code=400, detail="Incorrect username or password")

    return {"access_token": user.username, "token_type": "bearer"}

@app.get("/users/me")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return current_user
```
> **Note: Note**
>
>
> The `WWW-Authenticate` header with the value `Bearer` is also part of the spec.
>
> Any 401 "UNAUTHORIZED" HTTP (error) status code should return a `WWW-Authenticate` header.
>
> In this case, the value of that header should be `Bearer`, as we are using Bearer tokens.
>
> Actually, ignoring this extra header wouldn't break anything.
>
> It's provided here to be compliant with the specification.
>
> And there might be tools that expect and use it, and it might be useful for you or your users now or in the future.
>
> That's the benefit of following standards...
>

## See It in Action { #see-it-in-action }

Open the interactive docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### Authenticate { #authenticate }

Click the "Authorize" button.

Use the credentials:

Username: `johndoe`

Password: `secret`

![Swagger UI: entering username and password to authorize](assets/37-security-simple-oauth2-official-image04.png)

After authenticating, you will see something like:

![Swagger UI: authorized state](assets/37-security-simple-oauth2-official-image05.png)

### Get Your Own User Data { #get-your-own-user-data }

Use the `GET` operation at the path `/users/me`.

You will be able to get your own user data as:

```JSON
{
  "username": "johndoe",
  "email": "johndoe@example.com",
  "full_name": "John Doe",
  "disabled": false,
  "hashed_password": "fakehashedsecret"
}
```
![Swagger UI: calling /users/me with the Bearer token](assets/37-security-simple-oauth2-official-image06.png)

If you log out by clicking on the lock icon and then try the same operation, you'll get an HTTP 401 error:

```JSON
{
  "detail": "Not authenticated"
}
```
### Inactive User { #inactive-user }

Now test with the inactive user, authenticate with:

Username: `alice`

Password: `secret2`

And then try the `GET` operation at the path `/users/me`.

You will see the error of **Inactive user**:

```JSON
{
  "detail": "Inactive user"
}
```
## Recap { #recap }

With the tools from this chapter you now have a complete API security system based on `username` and `password`.

And it is compatible with any database, any user or data model.

The only missing thing is that it's still not really **secure**.

In the next chapter you will see how to use a secure password hashing library and <abbr title="JSON Web Tokens">JWT</abbr> tokens.

## Summary

In one sentence: **make the login check real: look up the user, compare the hash, issue a token**. The error message doesn't distinguish a wrong username from a wrong password, and the forgeable token is this section's known flaw.
