# Stream JSON Lines: Pushing Structured Data Item by Item ⭐

Learning index: [Tutorial - User Guide 43-stream-json-lines](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/stream-json-lines/ (MIT license)

## Goals for This Section

- Be able to explain that streaming sends items one by one before all the data is ready, so the client can process as it receives.
- Know that JSON Lines has one JSON object per line, with content type `application/jsonl`.
- Be able to write a JSON Lines stream with `yield` + `AsyncIterable[Model]`, and `Iterable` for the synchronous version.
- Know that it suits streaming structured data such as AI LLM output, logs, and telemetry.

When you want to send a series of data as a "stream", you can use JSON Lines.

> **Note: Note**
>
>
> Added in FastAPI 0.134.0.
>

## What is a Stream { #what-is-a-stream }

"Streaming" data means your application starts sending each data item to the client before the whole data is ready.

That is, it sends the first item, and the client receives it and starts processing it, while your application may still be generating the next item.

```mermaid
sequenceDiagram
    participant App
    participant Client

    App->>App: Produce Item 1
    App->>Client: Send Item 1
    App->>App: Produce Item 2
    Client->>Client: Process Item 1
    App->>Client: Send Item 2
    App->>App: Produce Item 3
    Client->>Client: Process Item 2
    App->>Client: Send Item 3
    Client->>Client: Process Item 3
    Note over App: Keeps producing...
    Note over Client: Keeps consuming...
```
It could even be an infinite stream, where you keep sending data continuously.

## JSON Lines { #json-lines }

In these scenarios, a common approach is to send "JSON Lines", a format where you send one JSON object per line.

The response content type is `application/jsonl` (instead of `application/json`), and the response body looks like this:

```json
{"name": "Plumbus", "description": "A multi-purpose household device."}
{"name": "Portal Gun", "description": "A portal opening device."}
{"name": "Meeseeks Box", "description": "A box that summons a Meeseeks."}
```
It's very similar to a JSON array (equivalent to a Python list), but instead of being wrapped in `[]` and separated by `,` between items, each line is a JSON object, separated from the others by a newline.

> **Note: Note**
>
>
> The key is that your application can generate data line by line while the client consumes the earlier lines.
>

> **Note: Technical Details**
>
>
> As each JSON object will be separated by a newline, their content cannot contain literal newlines, but it can contain escaped newlines (`\n`), which are part of the JSON standard.
>
> But normally you don't need to worry about this, it all happens automatically, keep reading. 🤓
>

## Use Cases { #use-cases }

You can use this to stream data from AI LLM services, logs, or telemetry, or other data that can be structured as JSON items.

> **Tip: Tip**
>
>
> If you want to stream binary data, like video or audio, check the advanced guide: [Stream Data](https://fastapi.tiangolo.com/tutorial/.advanced/stream-data/).
>

## Stream JSON Lines with FastAPI { #stream-json-lines-with-fastapi }

To stream JSON Lines in FastAPI, in your *path operation function* use `yield` to produce each data item one by one instead of `return`.

```python
from collections.abc import AsyncIterable, Iterable

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None

items = [
    Item(name="Plumbus", description="A multi-purpose household device."),
    Item(name="Portal Gun", description="A portal opening device."),
    Item(name="Meeseeks Box", description="A box that summons a Meeseeks."),
]

@app.get("/items/stream")
async def stream_items() -> AsyncIterable[Item]:
    for item in items:
        yield item

@app.get("/items/stream-no-async")
def stream_items_no_async() -> Iterable[Item]:
    for item in items:
        yield item

@app.get("/items/stream-no-annotation")
async def stream_items_no_annotation():
    for item in items:
        yield item

@app.get("/items/stream-no-async-no-annotation")
def stream_items_no_async_no_annotation():
    for item in items:
        yield item
```
If each JSON item you want to return is of type `Item` (a Pydantic model), and this is an async function, you can declare the return type as `AsyncIterable[Item]`:

```python
from collections.abc import AsyncIterable, Iterable

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None

items = [
    Item(name="Plumbus", description="A multi-purpose household device."),
    Item(name="Portal Gun", description="A portal opening device."),
    Item(name="Meeseeks Box", description="A box that summons a Meeseeks."),
]

@app.get("/items/stream")
async def stream_items() -> AsyncIterable[Item]:
    for item in items:
        yield item

@app.get("/items/stream-no-async")
def stream_items_no_async() -> Iterable[Item]:
    for item in items:
        yield item

@app.get("/items/stream-no-annotation")
async def stream_items_no_annotation():
    for item in items:
        yield item

@app.get("/items/stream-no-async-no-annotation")
def stream_items_no_async_no_annotation():
    for item in items:
        yield item
```
If you declare the return type, FastAPI will use it to validate the data, document it in OpenAPI, filter it, and serialize it with Pydantic.

> **Tip: Tip**
>
>
> As Pydantic serializes on the Rust side, you will get better performance if you declare the return type.
>

### Non-async *Path Operation Functions* { #non-async-path-operation-functions }

You can also use a regular `def` function (without `async`) and use `yield` in the same way.

FastAPI will make sure it runs correctly without blocking the event loop.

As this function is not async, the appropriate return type is `Iterable[Item]`:

```python
from collections.abc import AsyncIterable, Iterable

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None

items = [
    Item(name="Plumbus", description="A multi-purpose household device."),
    Item(name="Portal Gun", description="A portal opening device."),
    Item(name="Meeseeks Box", description="A box that summons a Meeseeks."),
]

@app.get("/items/stream")
async def stream_items() -> AsyncIterable[Item]:
    for item in items:
        yield item

@app.get("/items/stream-no-async")
def stream_items_no_async() -> Iterable[Item]:
    for item in items:
        yield item

@app.get("/items/stream-no-annotation")
async def stream_items_no_annotation():
    for item in items:
        yield item

@app.get("/items/stream-no-async-no-annotation")
def stream_items_no_async_no_annotation():
    for item in items:
        yield item
```
### No Return Type { #no-return-type }

You can also omit the return type. FastAPI will then use the [`jsonable_encoder`](https://fastapi.tiangolo.com/tutorial/encoder/) to convert the data to a form that can be serialized as JSON, and then send it as JSON Lines.

```python
from collections.abc import AsyncIterable, Iterable

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None

items = [
    Item(name="Plumbus", description="A multi-purpose household device."),
    Item(name="Portal Gun", description="A portal opening device."),
    Item(name="Meeseeks Box", description="A box that summons a Meeseeks."),
]

@app.get("/items/stream")
async def stream_items() -> AsyncIterable[Item]:
    for item in items:
        yield item

@app.get("/items/stream-no-async")
def stream_items_no_async() -> Iterable[Item]:
    for item in items:
        yield item

@app.get("/items/stream-no-annotation")
async def stream_items_no_annotation():
    for item in items:
        yield item

@app.get("/items/stream-no-async-no-annotation")
def stream_items_no_async_no_annotation():
    for item in items:
        yield item
```
## Server-Sent Events (SSE) { #server-sent-events-sse }

FastAPI also has first-class support for Server-Sent Events (SSE), which are very similar to this but with some extra details. You can learn more in the next chapter: [Server-Sent Events (SSE)](https://fastapi.tiangolo.com/tutorial/server-sent-events/). 🤓

## Summary

In one sentence: **`yield` + `AsyncIterable` is JSON Lines streaming**. It pushes structured data item by item — the Agent typewriter effect relies on it.
