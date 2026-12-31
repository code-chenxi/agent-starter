# Strict Content-Type

Learning index: [Advanced User Guide 34-strict-content-type](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/strict-content-type/ (MIT License)

## Objectives for This Section

- Know that by default the request body is only parsed when Content-Type indicates JSON
- Be able to explain that strict checking guards against CSRF risks for local or intranet apps
- Know not to wrap the request body with Pydantic's Json type
- Be able to use strict_content_type=False to allow requests without Content-Type

By default, **FastAPI** only parses the request body as JSON when the `Content-Type` header indicates JSON (for example `application/json`).

> **Warning: Pydantic's `Json` Type**
>
>
> Avoid using Pydantic's `Json` type for request data.
>
> For a JSON request body, declare the type you expect directly, for example `Item`. Do not wrap the request body type as Pydantic's `Json[Item]`.
>
> That type makes Pydantic decode JSON from a string or bytes during validation. An endpoint declared this way can accept JSON sent as `text/plain` even with `strict_content_type=True` set.
>
> Browsers can send plain text requests cross-origin without a CORS preflight. Even if the browser prevents the page sending the request from reading the response, the endpoint can still change state.

## CSRF Risk { #csrf-risk }

When an app runs on `localhost` or an intranet and trusts requests from that network without authentication, strict Content-Type checking helps protect JSON endpoints from **Cross-Site Request Forgery (CSRF)** attacks.

## Example Attack { #example-attack }

Suppose you build a locally running AI agent.

It provides an API at

```
http://localhost:8000/v1/agents/multivac
```

There is also a frontend at

```
http://localhost:8000
```

> **Tip: Tip**
>
>
> Note that their hosts are the same.

After that, you can use the frontend to have that AI agent perform actions for you.

Because it runs **locally** rather than being exposed to the open internet, you decide **not to configure any authentication** and only trust access to the local network.

So, one of your users installs it and runs it locally.

Then they might open a malicious website, for example

```
https://evilhackers.example.com
```

That malicious website uses `fetch()` with a `Blob` as the body to send a request to the local API at

```
http://localhost:8000/v1/agents/multivac
```

In this example, the request has no `Content-Type` header and no other headers that would trigger a CORS preflight. The local API accepts unauthenticated requests because it trusts access from the local network.

So, that malicious website could make the local AI agent send an angry message to the user's former boss on their behalf... or even worse. 😅

## Open Internet { #open-internet }

If your app is deployed on the open internet, you won't "trust the network" or allow anyone to send privileged requests without authentication.

An attacker could simply run a script to send requests directly to your API without browser interaction, so you have most likely already secured any privileged endpoints.

The example above depends on one premise: the local network is the app's only protection.

## Allowing Requests Without Content-Type { #allowing-requests-without-content-type }

If you need compatibility with clients that don't send a `Content-Type` header, you can turn off strict checking by setting `strict_content_type=False`:

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(strict_content_type=False)

class Item(BaseModel):
    name: str
    price: float

@app.post("/items/")
async def create_item(item: Item):
    return item
```
With that setting enabled, the request body of requests missing a `Content-Type` header will also be parsed as JSON, consistent with the behavior of older FastAPI versions.

> **Note: Note**
>
>
> This behavior and configuration were added in FastAPI 0.132.0.
