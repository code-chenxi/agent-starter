# OpenAPI Callbacks

Learning index: [Advanced User Guide 28-openapi-callbacks](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/openapi-callbacks/ (MIT License)

## Objectives for This Section

- Be able to write a callbacks declaration and find it in the OpenAPI docs
- Be able to explain that the framework only documents callbacks and is not responsible for actually sending them
- Know that the callback's request body and response should be declared in the callback route

You can create an API containing a *path operation* that can trigger a request to an *external API* created by someone else (most likely the same developer who will *use* your API).

When your API application calls the *external API*, this process is called a "callback". Because the software written by the external developer first sends a request to your API, and then your API *calls back*, sending a request to the *external API* (most likely also created by that developer).

In this case, you may want to document what that external API *should* look like. What *path operations* it should have, what request body it should receive, what response it should return, etc.

## An App with Callbacks { #an-app-with-callbacks }

Let's look at all of this through an example.

Suppose you develop an app that can create invoices.

These invoices will have an `id`, `title` (optional), `customer`, and `total`.

Your API user (the external developer) will create an invoice in your API via a POST request.

Then your API will (hypothetically):

* Send the invoice to some customer of the external developer.
* Collect payment.
* Send a notification back to the API user (the external developer).
    * This is done by sending (from *your API*) a POST request to some *external API* provided by that external developer (this is the "callback").

## The Normal **FastAPI** App { #the-normal-fastapi-app }

Let's first see what the regular API app would look like before adding callbacks.

It will have a *path operation* receiving an `Invoice` request body, and a query parameter `callback_url` containing the callback URL.

This part is quite regular, and most of the code should already be familiar to you:

```python
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI()

class Invoice(BaseModel):
    id: str
    title: str | None = None
    customer: str
    total: float

class InvoiceEvent(BaseModel):
    description: str
    paid: bool

class InvoiceEventReceived(BaseModel):
    ok: bool

invoices_callback_router = APIRouter()

@invoices_callback_router.post(
    "{$callback_url}/invoices/{$request.body.id}", response_model=InvoiceEventReceived
)
def invoice_notification(body: InvoiceEvent):
    pass

@app.post("/invoices/", callbacks=invoices_callback_router.routes)
def create_invoice(invoice: Invoice, callback_url: HttpUrl | None = None):
    """
    Create an invoice.

    This will (let's imagine) let the API user (some external developer) create an
    invoice.

    And this path operation will:

    * Send the invoice to the client.
    * Collect the money from the client.
    * Send a notification back to the API user (the external developer), as a callback.
        * At this point is that the API will somehow send a POST request to the
            external API with the notification of the invoice event
            (e.g. "payment successful").
    """
    # Send the invoice, collect the money, send the notification (the callback)
    return {"msg": "Invoice received"}
```

> **Tip: Tip**
>
>
> The `callback_url` query parameter uses Pydantic's [Url](https://pydantic.dev/docs/validation/latest/api/pydantic/networks/) type.

The only new thing is the parameter `callbacks=invoices_callback_router.routes` in the *path operation decorator*. Next we will see what it is.

## Documenting the Callback { #documenting-the-callback }

The actual callback code will depend heavily on your own API application.

And it will most likely vary greatly between different applications.

It might be only one or two lines of code, for example:

```Python
callback_url = "https://example.com/api/v1/invoices/events/"
httpx.post(callback_url, json={"description": "Invoice paid", "paid": True})
```

But the most important part of a callback may be ensuring that your API user (the external developer) correctly implements the *external API*, matching the data *your API* will send in the callback request body, etc.

Therefore, next we will add code to document what that *external API* should look like in order to receive callbacks from *your API*.

This documentation will be shown in the Swagger UI under your API's `/docs`, and will let the external developer know how to build the *external API*.

This example does not implement the callback itself (that might be just one line of code), only the documentation part.

> **Tip: Tip**
>
>
> The actual callback is just an HTTP request.
>
> When implementing a callback yourself, you can use tools like [HTTPX](https://www.python-httpx.org) or [Requests](https://requests.readthedocs.io/).

## Write the Callback Documentation Code { #write-the-callback-documentation-code }

This code will not be executed in your app; we only need it to *document* what that *external API* should look like.

However, you already know how to easily create automatic documentation for an API using **FastAPI**.

Therefore, we will use the same knowledge to document what that *external API* should look like... by creating the *path operations* the external API should implement (that is, the ones your API will call).

> **Tip: Tip**
>
>
> When writing code to document a callback, you can imagine you are that *external developer*. And what you are now implementing is the *external API*, not *your API*.
>
> Temporarily taking this (the *external developer's*) perspective can help you judge more clearly where to put parameters, the request body's Pydantic model, responses, etc. in that *external API*.

### Create a Callback `APIRouter` { #create-a-callback-apirouter }

First create a new `APIRouter`, which will contain one or more callbacks.

```python
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI()

class Invoice(BaseModel):
    id: str
    title: str | None = None
    customer: str
    total: float

class InvoiceEvent(BaseModel):
    description: str
    paid: bool

class InvoiceEventReceived(BaseModel):
    ok: bool

invoices_callback_router = APIRouter()

@invoices_callback_router.post(
    "{$callback_url}/invoices/{$request.body.id}", response_model=InvoiceEventReceived
)
def invoice_notification(body: InvoiceEvent):
    pass

@app.post("/invoices/", callbacks=invoices_callback_router.routes)
def create_invoice(invoice: Invoice, callback_url: HttpUrl | None = None):
    """
    Create an invoice.

    This will (let's imagine) let the API user (some external developer) create an
    invoice.

    And this path operation will:

    * Send the invoice to the client.
    * Collect the money from the client.
    * Send a notification back to the API user (the external developer), as a callback.
        * At this point is that the API will somehow send a POST request to the
            external API with the notification of the invoice event
            (e.g. "payment successful").
    """
    # Send the invoice, collect the money, send the notification (the callback)
    return {"msg": "Invoice received"}
```
### Create the Callback *Path Operation* { #create-the-callback-path-operation }

To create a callback *path operation*, use the same `APIRouter` you created above.

It should look just like a regular FastAPI *path operation*:

* It may declare the request body to receive, for example `body: InvoiceEvent`.
* It can also declare the response to return, for example `response_model=InvoiceEventReceived`.

```python
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI()

class Invoice(BaseModel):
    id: str
    title: str | None = None
    customer: str
    total: float

class InvoiceEvent(BaseModel):
    description: str
    paid: bool

class InvoiceEventReceived(BaseModel):
    ok: bool

invoices_callback_router = APIRouter()

@invoices_callback_router.post(
    "{$callback_url}/invoices/{$request.body.id}", response_model=InvoiceEventReceived
)
def invoice_notification(body: InvoiceEvent):
    pass

@app.post("/invoices/", callbacks=invoices_callback_router.routes)
def create_invoice(invoice: Invoice, callback_url: HttpUrl | None = None):
    """
    Create an invoice.

    This will (let's imagine) let the API user (some external developer) create an
    invoice.

    And this path operation will:

    * Send the invoice to the client.
    * Collect the money from the client.
    * Send a notification back to the API user (the external developer), as a callback.
        * At this point is that the API will somehow send a POST request to the
            external API with the notification of the invoice event
            (e.g. "payment successful").
    """
    # Send the invoice, collect the money, send the notification (the callback)
    return {"msg": "Invoice received"}
```
It has 2 main differences from a regular *path operation*:

* It doesn't need any actual code, because your app will never call this code. It is only used to document the *external API*. Therefore, the function can contain only `pass`.
* The *path* can contain an [OpenAPI 3 expression](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.1.0.md#key-expression) (see below), in which you can use variables with parameters and parts of the original request sent to *your API*.

### The Callback Path Expression { #the-callback-path-expression }

The callback *path* can have an [OpenAPI 3 expression](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.1.0.md#key-expression), which can contain parts of the original request sent to *your API*.

In this example, it is this `str`:

```Python
"{$callback_url}/invoices/{$request.body.id}"
```

So, if your API user (the external developer) sends a request to *your API* at:

```
https://yourapi.com/invoices/?callback_url=https://www.external.org/events
```

with a JSON request body like this:

```JSON
{
    "id": "2expen51ve",
    "customer": "Mr. Richie Rich",
    "total": "9999"
}
```

Then *your API* will process that invoice and, at some later point, send a callback request to `callback_url` (the *external API*):

```
https://www.external.org/events/invoices/2expen51ve
```

with a JSON request body similar to the following:

```JSON
{
    "description": "Payment celebration",
    "paid": true
}
```

It will expect that *external API* to return a response with a JSON request body similar to the following:

```JSON
{
    "ok": true
}
```

> **Tip: Tip**
>
>
> Note that the callback URL used contains the URL received in `callback_url` as a query parameter (`https://www.external.org/events`), and also contains the invoice `id` inside the JSON request body (`2expen51ve`).

### Add the Callback Router { #add-the-callback-router }

At this point, you already have the needed *callback path operations* in the callback router you created above (that is, the ones the *external developer* should implement in the *external API*).

Now, in *your API's path operation decorator*, use the parameter `callbacks`, passing that callback router's `.routes` attribute:

```python
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel, HttpUrl

app = FastAPI()

class Invoice(BaseModel):
    id: str
    title: str | None = None
    customer: str
    total: float

class InvoiceEvent(BaseModel):
    description: str
    paid: bool

class InvoiceEventReceived(BaseModel):
    ok: bool

invoices_callback_router = APIRouter()

@invoices_callback_router.post(
    "{$callback_url}/invoices/{$request.body.id}", response_model=InvoiceEventReceived
)
def invoice_notification(body: InvoiceEvent):
    pass

@app.post("/invoices/", callbacks=invoices_callback_router.routes)
def create_invoice(invoice: Invoice, callback_url: HttpUrl | None = None):
    """
    Create an invoice.

    This will (let's imagine) let the API user (some external developer) create an
    invoice.

    And this path operation will:

    * Send the invoice to the client.
    * Collect the money from the client.
    * Send a notification back to the API user (the external developer), as a callback.
        * At this point is that the API will somehow send a POST request to the
            external API with the notification of the invoice event
            (e.g. "payment successful").
    """
    # Send the invoice, collect the money, send the notification (the callback)
    return {"msg": "Invoice received"}
```

> **Tip: Tip**
>
>
> Note that you are not passing the router itself (`invoices_callback_router`) to `callbacks=`, but its `.routes`, i.e. `invoices_callback_router.routes`. FastAPI will use these routes to generate the OpenAPI documentation for the callback.

### Check the Docs { #check-the-docs }

Now you can start the app and visit [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

You will see that the docs include a "Callbacks" section for your *path operation*, showing what the *external API* should look like:

![The Callbacks section in the docs showing the external API's callback definition](assets/28-openapi-callbacks-official-image01.png)
