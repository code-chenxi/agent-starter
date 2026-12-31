# OpenAPI Webhooks

Learning index: [Advanced User Guide 29-openapi-webhooks](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/openapi-webhooks/ (MIT License)

## Objectives for This Section

- Be able to write a webhooks declaration and find the event catalog in the schema
- Be able to distinguish how webhooks and callbacks are declared
- Know that the framework only documents webhooks and is not responsible for actually pushing them

In some cases, you might want to tell your API **users** that your application can call *their* application with some data (send them a request), usually to **notify** them of some **event**.

This means that, contrary to the usual flow where your users send requests to your API, **your API** (or your app) can **send requests to their system** (their API, their app).

This is usually called a **webhook**.

## Webhooks Steps { #webhooks-steps }

The usual process is that **you** **define** in code the message to send, that is, the **request body**.

You also need to define in some way **when** your application will send these requests or events.

The **user** will define, in some way (for example on a web dashboard), the **URL** your application should use to send these requests.

All the **logic** for registering webhook URLs and the actual code for sending these requests is up to you. You can write it in **your own code** in any way you want.

## Documenting Webhooks with `FastAPI` and OpenAPI { #documenting-webhooks-with-fastapi-and-openapi }

With **FastAPI**, you can use OpenAPI to customize the names of these webhooks, the types of HTTP operations your app can send (for example `POST`, `PUT`, etc.), and the **request body** your app will send.

This makes it easier for your users to **implement their API** to receive your **webhook** requests, and they might even be able to automatically generate some of their own API code.

> **Note: Note**
>
>
> Webhooks are available in OpenAPI 3.1.0 and above, supported by FastAPI `0.99.0` and above.

## An App with Webhooks { #an-app-with-webhooks }

When you create a **FastAPI** application, there is a `webhooks` attribute you can use to define webhooks in the same way as when you define *path operations*, for example using `@app.webhooks.post()`.

```python
from datetime import datetime

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Subscription(BaseModel):
    username: str
    monthly_fee: float
    start_date: datetime

@app.webhooks.post("new-subscription")
def new_subscription(body: Subscription):
    """
    When a new user subscribes to your service we'll send you a POST request with this
    data to the URL that you register for the event `new-subscription` in the dashboard.
    """

@app.get("/users/")
def read_users():
    return ["Rick", "Morty"]
```
The webhooks you define will be included in the `OpenAPI` schema and appear in the automatically generated **docs UI**.

> **Note: Note**
>
>
> The `app.webhooks` object is actually just an `APIRouter`, the same type you use when building an application with multiple files.

Note that when using webhooks, you are not actually declaring a *path* (such as `/items/`); the text you pass is just the **identifier** of this webhook (the name of the event). For example, in `@app.webhooks.post("new-subscription")`, the webhook name is `new-subscription`.

This is because we expect **your users** to define, in other ways (for example through a web dashboard), the actual **URL path** where they want to receive webhook requests.

### Check the Docs { #check-the-docs }

Now you can start your application and visit [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

You will see that your docs not only show the normal *path operations*, but now also some **webhooks**:

![Docs showing Webhooks in addition to path operations](assets/29-openapi-webhooks-official-image01.png)
