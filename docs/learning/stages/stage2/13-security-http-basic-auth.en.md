# HTTP Basic Auth

Learning index: [Advanced User Guide 13-security-http-basic-auth](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/security/http-basic-auth/ (MIT License)

## Goals for this section

- Be able to get `HTTPBasicCredentials` using an `HTTPBasic` dependency
- Know that when there are no credentials or the credentials are wrong, it returns 401 with `WWW-Authenticate: Basic`
- Know how to use `secrets.compare_digest` to check the username and password and prevent timing attacks
- Know that non-ASCII credentials must first be UTF-8 encoded to `bytes` before comparing

The simplest use case is using HTTP Basic Auth.

In HTTP Basic Auth, the application expects a header containing a username and password.

If it doesn't receive HTTP Basic Auth, it returns an HTTP 401 "Unauthorized" error.

And it returns the response header `WWW-Authenticate`, with the value `Basic`, and an optional `realm` parameter.

HTTP Basic Auth makes the browser show the built-in username and password prompt.

After you enter the username and password, the browser automatically sends them in the request header.

## Simple HTTP Basic Auth { #simple-http-basic-auth }

* Import `HTTPBasic` and `HTTPBasicCredentials`
* Use `HTTPBasic` to create a "`security` scheme"
* Use `security` in a *path operation*'s dependency
* Return an object of type `HTTPBasicCredentials`:
    * Containing the `username` and `password` sent

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI()

security = HTTPBasic()

@app.get("/users/me")
def read_current_user(credentials: Annotated[HTTPBasicCredentials, Depends(security)]):
    return {"username": credentials.username, "password": credentials.password}
```
The first time you open the URL (or click the **Execute** button in the API docs), the browser asks for a username and password:

![The browser shows an HTTP Basic login prompt asking for a username and password](assets/13-security-http-basic-auth-official-image12.png)

## Check the Username { #check-the-username }

Here is a more complete example.

Use a dependency to check whether the username and password are correct.

For this, use the Python standard module [`secrets`](https://docs.python.org/3/library/secrets.html) to check the username and password.

`secrets.compare_digest()` requires `bytes` or `str` containing only ASCII characters (English characters), which means it doesn't work with characters like `á`, as in `Sebastián`.

To solve this, we first convert `username` and `password` to `bytes` encoded with UTF-8.

Then we can use `secrets.compare_digest()` to make sure `credentials.username` is `"stanleyjobson"` and `credentials.password` is `"swordfish"`.

```python
import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI()

security = HTTPBasic()

def get_current_username(
    credentials: Annotated[HTTPBasicCredentials, Depends(security)],
):
    current_username_bytes = credentials.username.encode("utf8")
    correct_username_bytes = b"stanleyjobson"
    is_correct_username = secrets.compare_digest(
        current_username_bytes, correct_username_bytes
    )
    current_password_bytes = credentials.password.encode("utf8")
    correct_password_bytes = b"swordfish"
    is_correct_password = secrets.compare_digest(
        current_password_bytes, correct_password_bytes
    )
    if not (is_correct_username and is_correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

@app.get("/users/me")
def read_current_user(username: Annotated[str, Depends(get_current_username)]):
    return {"username": username}
```
This is similar to:

```Python
if not (credentials.username == "stanleyjobson") or not (
    credentials.password == "swordfish"
):
    # Return some error
    ...
```

But using `secrets.compare_digest()` protects against **timing attacks** and is more secure.

### Timing Attacks { #timing-attacks }

What is a **timing attack**?

Suppose an attacker tries to guess the username and password.

They send a request with the username `johndoe` and the password `love123`.

Then, the Python code does the following:

```Python
if "johndoe" == "stanleyjobson" and "love123" == "swordfish":
    ...
```

But as soon as Python compares the first letter `j` of `johndoe` with the `s` of `stanleyjobson`, it returns `False`, because Python already knows the two strings are not the same, and it thinks, **there's no need to waste more time computing the comparison of the remaining letters**. The application then returns **incorrect username or password**.

But next, the attacker keeps trying with the username `stanleyjobsox` and the password `love123`.

The application code does something like the following:

```Python
if "stanleyjobsox" == "stanleyjobson" and "love123" == "swordfish":
    ...
```

At this point, Python has to compare `stanleyjobso` in `stanleyjobsox` and `stanleyjobson` before it can know the two strings are different. So it takes a few more microseconds to return **incorrect username or password**.

#### The Time to Answer Helps the Attackers { #the-time-to-answer-helps-the-attackers }

From the server taking more microseconds to send the **incorrect username or password** response, the attacker knows they guessed something right, at least that the first few letters are correct.

Then they can try again, because they know the correct username is probably closer to `stanleyjobsox` than to `johndoe`.

#### A **Professional** Attack { #a-professional-attack }

Of course, the attacker wouldn't do it manually, but would write an attack program that might run thousands or even millions of tests per second, each time finding just one more correct character.

But, with the **help** of your application, the attacker, using the time difference, can guess the correct username and password this way in a few minutes or hours.

#### Fix It with `secrets.compare_digest()` { #fix-it-with-secrets-compare-digest }

Here, the code uses `secrets.compare_digest()`.

Simply put, it takes the same amount of time to compare `stanleyjobsox` and `stanleyjobson` as to compare `johndoe` and `stanleyjobson`. The same goes for comparing passwords.

Using `secrets.compare_digest()` in your code safely protects against this whole class of security attacks.

### Return the Error { #return-the-error }

After detecting that the credentials are incorrect, return an `HTTPException` with status code 401 (the same as what is returned when there are no credentials), and add the response header `WWW-Authenticate` so the browser shows the login prompt again:

```python
import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

app = FastAPI()

security = HTTPBasic()

def get_current_username(
    credentials: Annotated[HTTPBasicCredentials, Depends(security)],
):
    current_username_bytes = credentials.username.encode("utf8")
    correct_username_bytes = b"stanleyjobson"
    is_correct_username = secrets.compare_digest(
        current_username_bytes, correct_username_bytes
    )
    current_password_bytes = credentials.password.encode("utf8")
    correct_password_bytes = b"swordfish"
    is_correct_password = secrets.compare_digest(
        current_password_bytes, correct_password_bytes
    )
    if not (is_correct_username and is_correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username

@app.get("/users/me")
def read_current_user(username: Annotated[str, Depends(get_current_username)]):
    return {"username": username}
```
