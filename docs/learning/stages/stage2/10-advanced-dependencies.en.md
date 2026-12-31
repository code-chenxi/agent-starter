# Advanced Dependencies

Learning index: [Advanced User Guide 10-advanced-dependencies](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/advanced-dependencies/ (MIT License)

## Goals for this section

- Be able to write a dependency with parameters using a callable class instance
- Know that `__init__` parameters are passed by you, while `__call__` parameters are resolved by FastAPI
- Be able to use `max_concurrency` to limit a dependency's concurrency
- Know that the concurrency limit is only shared when the same `Depends` object is reused
- Be able to distinguish the three exit timings of `yield` dependency `scope`s

## Parameterized Dependencies { #parameterized-dependencies }

All the dependencies we have seen so far are fixed functions or classes.

But sometimes you might want to set parameters for a dependency, without having to declare many different functions or classes.

Suppose we want a dependency that checks whether the query parameter `q` contains some fixed content.

But we want to be able to parameterize that fixed content.

## A "Callable" Instance { #a-callable-instance }

In Python, you can make an instance of a class a "callable" object.

This refers to an instance of a class (the class itself is already callable), not the class itself.

To do this, declare a `__call__` method:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

class FixedContentQueryChecker:
    def __init__(self, fixed_content: str):
        self.fixed_content = fixed_content

    def __call__(self, q: str = ""):
        if q:
            return self.fixed_content in q
        return False

checker = FixedContentQueryChecker("bar")

@app.get("/query-checker/")
async def read_query_check(fixed_content_included: Annotated[bool, Depends(checker)]):
    return {"fixed_content_in_query": fixed_content_included}
```
In this case, **FastAPI** will use that `__call__` to check for additional parameters and sub-dependencies, and will later call it, passing the return value to the parameter in your *path operation function*.

## Parameterize the Instance { #parameterize-the-instance }

Now, we can declare the instance's parameters with `__init__`, to "parameterize" the dependency:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

class FixedContentQueryChecker:
    def __init__(self, fixed_content: str):
        self.fixed_content = fixed_content

    def __call__(self, q: str = ""):
        if q:
            return self.fixed_content in q
        return False

checker = FixedContentQueryChecker("bar")

@app.get("/query-checker/")
async def read_query_check(fixed_content_included: Annotated[bool, Depends(checker)]):
    return {"fixed_content_in_query": fixed_content_included}
```
In this example, **FastAPI** won't touch or care about `__init__`; we will use it directly in our own code.

## Create an Instance { #create-an-instance }

We can create an instance of that class like this:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

class FixedContentQueryChecker:
    def __init__(self, fixed_content: str):
        self.fixed_content = fixed_content

    def __call__(self, q: str = ""):
        if q:
            return self.fixed_content in q
        return False

checker = FixedContentQueryChecker("bar")

@app.get("/query-checker/")
async def read_query_check(fixed_content_included: Annotated[bool, Depends(checker)]):
    return {"fixed_content_in_query": fixed_content_included}
```
This "parameterizes" the dependency, and now it internally has the attribute `checker.fixed_content` with the value `"bar"`.

## Use the Instance as a Dependency { #use-the-instance-as-a-dependency }

Then, we can use that `checker` in `Depends(checker)` instead of `Depends(FixedContentQueryChecker)`, because the dependency is the instance `checker`, not the class itself.

When resolving the dependency, **FastAPI** will call `checker` like this:

```Python
checker(q="somequery")
```

...and pass its return value as the dependency's value to the parameter `fixed_content_included` in our *path operation function*:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

class FixedContentQueryChecker:
    def __init__(self, fixed_content: str):
        self.fixed_content = fixed_content

    def __call__(self, q: str = ""):
        if q:
            return self.fixed_content in q
        return False

checker = FixedContentQueryChecker("bar")

@app.get("/query-checker/")
async def read_query_check(fixed_content_included: Annotated[bool, Depends(checker)]):
    return {"fixed_content_in_query": fixed_content_included}
```

> **Tip: Tip**
>
>
> This might seem a bit contrived, and its usefulness might not be obvious yet.
>
> These examples are intentionally kept simple, but they show how it works overall.
>
> In the security-related chapters, some of the utility functions are implemented in the same way.
>
> If you understand what's here, you already know how those security utilities work under the hood.

## Limit Dependency Concurrency { #limit-dependency-concurrency }

In some cases, you might want to limit the number of requests using a dependency at the same time.

For example, your database might have a limited number of available connections. You can make new requests wait before creating a session, until another request finishes using its session.

You can do this with `max_concurrency` in `Depends()`.

Let's update the `SessionDep` alias from the [SQL Databases tutorial](https://fastapi.tiangolo.com/tutorial/sql-databases/):

```Python
SessionDep = Annotated[Session, Depends(get_session, max_concurrency=5)]
```

Now, at most **five requests** can keep a database session open through this dependency at the same time.

If another request needs a session, it will wait until one of those sessions is closed.

While waiting, it **won't occupy a worker thread**, so those threads can run other code.

The value must be a positive integer. The default is `None`, meaning FastAPI does not limit how many times the dependency runs at the same time.

### Share the Limit Between Routes { #share-the-limit-between-routes }

All the routes in this example use the same `SessionDep` alias, so they share the limit of five sessions.

To share the limit, reuse **the same `Depends()` object**, for example by using it in an `Annotated` alias as here.

If you write a new `Depends(get_session, max_concurrency=5)` for each route, each route will have its own independent limit of five sessions. Even if they all use the same `get_session` function.

Reusing the same `SessionDep` in another app will also share the limit, as long as both apps run in the same event loop. This includes mounted apps.

For example, if two apps use this `SessionDep` for the same database connection pool, together they can keep at most five sessions open through this dependency.

If those apps use different connection pools and need independent limits, create a separate `Depends()` object for each app.

### Close the Session Before Allowing Another One { #close-the-session-before-allowing-another-one }

In this example, `get_session` uses `yield`. The session keeps occupying a concurrency slot until the exit code finishes closing the session.

The dependency's `scope` determines when the exit code runs:

* With the default `scope="request"`, it runs after the response is sent.
* With `scope="function"`, it runs after the *path operation function* finishes and before the response is sent.
* With `scope="lifespan"`, it runs when the app shuts down. Requests share the value created at startup. If you share a database connection pool this way and want to limit concurrent sessions, set `max_concurrency` on the dependency that provides a session for each request, not on the dependency using `scope="lifespan"`.

You can read more about [Early Exit and Scope](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/#early-exit-and-scope).

For dependencies without `yield`, the call only occupies a concurrency slot until the function finishes.

If you use a request-scoped dependency with `yield` in a WebSocket handler, it will keep occupying a concurrency slot until the handler exits and the dependency's exit code has finished running.

> **Note: Note**
>
>
> Reusing a [cached dependency value](https://fastapi.tiangolo.com/tutorial/dependencies/sub-dependencies/#using-the-same-dependency-multiple-times) does not occupy a concurrency slot again. If different declarations share that value, only the declaration that actually calls the dependency occupies its own concurrency slot.

### Choose a Limit for Your Application { #choose-a-limit-for-your-application }

Choose an appropriate limit based on the number of database connections available to these sessions.

If other parts of the app also use those connections, reserve space for them. FastAPI doesn't know the size of your database connection pool.

Each worker process has its own limit. For example, two worker processes using this dependency can together keep at most ten sessions open.

> **Note: Technical Details**
>
>
> The limit for each event loop is also independent. Apps running in different event loops won't share the limit, even if they reuse the same `Depends()` object.

### Dependencies That Need More Than One Resource { #dependencies-that-need-more-than-one-resource }

FastAPI runs a dependency's sub-dependencies first, and only then applies that dependency's limit.

So, to limit the number of database sessions, set `max_concurrency` on the `Depends(get_session, ...)` that creates the session.

If a request needs another session while still holding one, and the held session will only close when the request ends, that request could get stuck.

For example, suppose the same request uses a shared `Depends(get_session, max_concurrency=1, use_cache=False)` twice.

The first call creates a session. The second call waits for that session to close. But the first session must wait for the request to end before it can close, and the request is waiting for the second call.

Two requests can also get stuck: one holds a session and waits for another resource, while the other holds that resource and waits for a session.

If your requests need multiple resources, acquire them in the same order. FastAPI applies each limit separately and won't reserve all the resources a request needs in advance.

## Dependencies with `yield`, `HTTPException`, `except`, and Background Tasks { #dependencies-with-yield-httpexception-except-and-background-tasks }

> **Warning: Warning**
>
>
> You probably don't need to know these technical details.
>
> These details are mainly useful if your FastAPI app version is below 0.121.0 and you are having problems with dependencies with `yield`.

Dependencies with `yield` have evolved over time to cover different use cases and fix some problems; below is a summary of the changes.

### Dependencies with `yield` and `scope` { #dependencies-with-yield-and-scope }

In version 0.121.0, FastAPI added support for `Depends(scope="function")` for dependencies with `yield`.

When using `Depends(scope="function")`, the exit code after `yield` runs immediately after the *path operation function* finishes, before the response is sent to the client.

Whereas when using the default `Depends(scope="request")`, the exit code after `yield` runs after the response is sent.

You can learn more in the docs [Dependencies with `yield` - Early Exit and `scope`](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/#early-exit-and-scope).

### Dependencies with `yield` and `StreamingResponse` (Technical Details) { #dependencies-with-yield-and-streamingresponse-technical-details }

Before FastAPI 0.118.0, if you used a dependency with `yield`, it would run the exit code after `yield` after the *path operation function* returned, before sending the response.

The purpose was to avoid unnecessarily occupying resources while waiting for the response to be transmitted over the network.

This also meant that if you returned a `StreamingResponse`, the exit code of that dependency with `yield` would already have finished running before the response started being sent.

For example, if you held a database session in a dependency with `yield`, the `StreamingResponse` would not be able to use that session while streaming data, because the session would already have been closed in the exit code after `yield`.

In 0.118.0, this behavior was reverted to: letting the exit code after `yield` run after the response is sent.

> **Note: Note**
>
>
> As you will see below, this is very similar to the behavior before 0.106.0, but with improvements and fixes for several edge cases.

#### Use Cases with Early Exit Code { #use-cases-with-early-exit-code }

Under certain conditions, the old behavior (running the exit code of a dependency with `yield` before sending the response) would be more beneficial.

For example, imagine you only use a database session in a dependency with `yield` to validate the user, and don't use that session again in the *path operation function*; at the same time, the response takes a long time to send, such as a `StreamingResponse` slowly sending data, and for some reason it doesn't use the database.

In that case, the database session would be held until the response finished sending; but if it's no longer being used, there's no need to keep occupying it.

The code could look like this:

```python
import time
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from sqlmodel import Field, Session, SQLModel, create_engine

engine = create_engine("postgresql+psycopg://postgres:postgres@localhost/db")

class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str

app = FastAPI()

def get_session():
    with Session(engine) as session:
        yield session

def get_user(user_id: int, session: Annotated[Session, Depends(get_session)]):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=403, detail="Not authorized")

def generate_stream(query: str):
    for ch in query:
        yield ch
        time.sleep(0.1)

@app.get("/generate", dependencies=[Depends(get_user)])
def generate(query: str):
    return StreamingResponse(content=generate_stream(query))
```
The exit code (which automatically closes the `Session`) is at:

```python
def get_session():
    with Session(engine) as session:
        yield session
```
...and would run only after the response finished sending the slow data:

```python
def generate_stream(query: str):
    for ch in query:
        yield ch
        time.sleep(0.1)

@app.get("/generate", dependencies=[Depends(get_user)])
def generate(query: str):
    return StreamingResponse(content=generate_stream(query))
```
But since `generate_stream()` doesn't use the database session, keeping the session open while sending the response is not necessary.

If you are using SQLModel (or SQLAlchemy) and run into this specific use case, you can explicitly close the session when it's no longer needed:

```python
def get_user(user_id: int, session: Annotated[Session, Depends(get_session)]):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=403, detail="Not authorized")
    session.close()
```
This way the session releases the database connection, letting other requests use it.

If you have other use cases where you need to exit early in a `yield` dependency, please create a [GitHub discussion](https://github.com/fastapi/fastapi/discussions/new?category=questions), explaining your specific use case and why closing early would help you.

If there is indeed a strong use case for closing early, I will consider adding a way to opt in to early closing.

### Dependencies with `yield` and `except` (Technical Details) { #dependencies-with-yield-and-except-technical-details }

Before FastAPI 0.110.0, if you caught an exception with `except` in a dependency with `yield` and didn't raise it again, that exception would be automatically raised/forwarded to any exception handler or the internal server error handler.

In 0.110.0 this was changed, to fix the memory consumption problem caused by forwarding the exception as unhandled (internal server error), and to make it consistent with how regular Python code behaves.

### Background Tasks and Dependencies with `yield` (Technical Details) { #background-tasks-and-dependencies-with-yield-technical-details }

Before FastAPI 0.106.0, raising an exception after `yield` was not feasible, because the exit code in a dependency with `yield` would run only after the response was sent, by which time the [exception handlers](https://fastapi.tiangolo.com/tutorial/handling-errors/#install-custom-exception-handlers) had already finished running.

It was designed that way mainly to allow continuing to use the object "yielded" by the dependency in background tasks, because the exit code would run only after the background task finished.

In FastAPI 0.106.0, this behavior was changed, in order to avoid occupying resources while waiting for the response to be transmitted over the network.

> **Tip: Tip**
>
>
> Also, a background task is usually a separate piece of logic and should be handled separately, using its own resources (for example, its own database connection).
>
> So, doing it that way usually makes your code cleaner.

If you relied on the old behavior in the past, you should now create the resources you need inside the background task itself, and only use data inside that doesn't depend on resources from dependencies with `yield`.

For example, instead of reusing the same database session, create a new session inside the background task and use that new session to get the object from the database. Then, instead of passing the database object itself as a parameter to the background task function, pass that object's ID, and get that object again inside the background task function.
