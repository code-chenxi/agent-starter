# Background Tasks: The Response Goes First, the Chores Follow

Learning index: [Tutorial - User Guide 45-background-tasks](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/background-tasks/ (MIT license)

## Goals for This Section

- Be able to use a `BackgroundTasks` parameter and `add_task` to register tasks that run after the response.
- Know that a task function can be `async def` or plain `def`, and the framework handles both correctly.
- Know that `BackgroundTasks` can be declared at multiple levels — path operation, dependency, sub-dependency — and the tasks are merged and then run.
- Be able to judge when heavy computation or multiple processes/servers call for a queue tool like Celery instead.

You can define background tasks to be run after returning a response.

This is useful for operations that need to happen after a request, but that the client doesn't really have to be waiting for the operation to complete before receiving the response.

These include examples like:

* Email notifications sent after performing an operation:
    * As connecting to an email server and sending an email is often "slow" (several seconds), you can return the response right away and send the email notification in the background.
* Processing data:
    * For example, let's say you receive a file that must go through a slow process, you can return an "Accepted" (HTTP 202) response and process it in the background.

## Using `BackgroundTasks` { #using-backgroundtasks }

First import `BackgroundTasks` and define a parameter in your *path operation function* with a type declaration of `BackgroundTasks`:

```python
from fastapi import BackgroundTasks, FastAPI

app = FastAPI()

def write_notification(email: str, message=""):
    with open("log.txt", mode="w") as email_file:
        content = f"notification for {email}: {message}"
        email_file.write(content)

@app.post("/send-notification/{email}")
async def send_notification(email: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(write_notification, email, message="some notification")
    return {"message": "Notification sent in the background"}
```
**FastAPI** will create an object of type `BackgroundTasks` and pass it as that parameter.

## Create a Task Function { #create-a-task-function }

Create a function to be run as the background task.

It's just a standard function that can receive parameters.

It can be an `async def` or normal `def` function, **FastAPI** will know how to handle it correctly.

In this case, the task function will write to a file (simulating sending an email).

As the writing doesn't use `async` and `await`, we define the function with normal `def`:

```python
from fastapi import BackgroundTasks, FastAPI

app = FastAPI()

def write_notification(email: str, message=""):
    with open("log.txt", mode="w") as email_file:
        content = f"notification for {email}: {message}"
        email_file.write(content)

@app.post("/send-notification/{email}")
async def send_notification(email: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(write_notification, email, message="some notification")
    return {"message": "Notification sent in the background"}
```
## Add the Background Task { #add-the-background-task }

Inside your *path operation function*, pass your task function to the *background tasks* object with the method `.add_task()`:

```python
from fastapi import BackgroundTasks, FastAPI

app = FastAPI()

def write_notification(email: str, message=""):
    with open("log.txt", mode="w") as email_file:
        content = f"notification for {email}: {message}"
        email_file.write(content)

@app.post("/send-notification/{email}")
async def send_notification(email: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(write_notification, email, message="some notification")
    return {"message": "Notification sent in the background"}
```
`.add_task()` receives as arguments:

* The task function to run in the background (`write_notification`).
* Any sequence of arguments that should be passed to the task function in order (`email`).
* Any keyword arguments that should be passed to the task function (`message="some notification"`).

## Dependency Injection { #dependency-injection }

Using `BackgroundTasks` also works with the dependency injection system, you can declare a parameter of type `BackgroundTasks` at multiple levels: in a *path operation function*, in a dependency (dependable), in a sub-dependency, etc.

**FastAPI** knows what to do in each case and how to reuse the same object, so that all the background tasks are merged together and run afterwards in the background:

```python
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI

app = FastAPI()

def write_log(message: str):
    with open("log.txt", mode="a") as log:
        log.write(message)

def get_query(background_tasks: BackgroundTasks, q: str | None = None):
    if q:
        message = f"found query: {q}\n"
        background_tasks.add_task(write_log, message)
    return q

@app.post("/send-notification/{email}")
async def send_notification(
    email: str, background_tasks: BackgroundTasks, q: Annotated[str, Depends(get_query)]
):
    message = f"message to {email}\n"
    background_tasks.add_task(write_log, message)
    return {"message": "Message sent"}
```
In that example, the messages will be written to the file `log.txt` *after* the response is sent.

If there was a query in the request, it will be written to the log in a background task.

And then another background task generated in the *path operation function* will write a message with the path parameter `email`.

## Technical Details { #technical-details }

The `BackgroundTasks` class comes directly from [`starlette.background`](https://starlette.dev/background/).

It is imported/included in FastAPI directly so that you can import it from `fastapi` and avoid importing the alternative `BackgroundTask` (without the `s` at the end) from `starlette.background` by mistake.

By using only `BackgroundTasks` (instead of `BackgroundTask`), it is possible to have it as a parameter in the *path operation functions* and let **FastAPI** handle the rest for you, the same way as using the `Request` object directly.

It is still possible to use `BackgroundTask` alone in FastAPI, but you have to create the object in your code and return a Starlette `Response` containing it.

Check more details in the [official Starlette background tasks documentation](https://starlette.dev/background/).

## Caveat { #caveat }

If you need to perform heavy background computation and you don't necessarily need it to be run by the same process (e.g. you don't need to share memory, variables, etc), you might be better off using other bigger tools like [Celery](https://docs.celeryq.dev).

They tend to require more complex configurations, a message/job queue manager like RabbitMQ or Redis, but they allow you to run background tasks in multiple processes, and especially, in multiple servers.

But if you need to access variables and objects from the same **FastAPI** application, or you need to perform small background tasks (like sending an email notification), you can just use `BackgroundTasks`.

## Recap { #recap }

Import and use `BackgroundTasks` with parameters in *path operation functions* and dependencies to add background tasks.

## Summary

In one sentence: **with `BackgroundTasks` the response goes first and the chores follow**. Only suited to lightweight tasks — they're lost if the process restarts; for a reliable queue use a Celery-like tool.
