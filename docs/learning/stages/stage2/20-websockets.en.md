# WebSockets Long-Lived Connections

Learning index: [Advanced User Guide 20-websockets](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/websockets/ (MIT License)

## Objectives for This Section

- Be able to write an @app.websocket endpoint and send/receive text after accept
- Be able to handle WebSocketDisconnect disconnections
- Be able to use dependencies and Cookie/Header parameters in a WebSocket

You can use [WebSockets](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API) in **FastAPI**.

## Install `websockets` { #install-websockets }

Add `websockets` (a Python library that makes using the "WebSocket" protocol easier) to your project:

<div class="termy">

```console
$ uv add websockets

---> 100%
```

</div>

## WebSockets Client { #websockets-client }

### In Production { #in-production }

In your production system, you may have created a frontend with a modern framework such as React, Vue.js, or Angular.

To communicate with the backend using WebSockets, you might use the frontend's tools.

Or, you might have a native mobile application that communicates directly with the WebSocket backend using native code.

Or, you might have other ways of communicating with the WebSocket endpoint.

---

But in this example, we will use a very simple HTML document containing some JavaScript, all in one long string.

Of course, this is not optimal, and you should not use it in production.

In production, you should choose one of the options above.

But this is the simplest way to focus on the server side of WebSockets and provide a working example:

```python
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse

app = FastAPI()

html = """
<!DOCTYPE html>
<html>
    <head>
        <title>Chat</title>
    </head>
    <body>
        <h1>WebSocket Chat</h1>
        <form action="" onsubmit="sendMessage(event)">
            <input type="text" id="messageText" autocomplete="off"/>
            <button>Send</button>
        </form>
        <ul id='messages'>
        </ul>
        <script>
            var ws = new WebSocket("ws://localhost:8000/ws");
            ws.onmessage = function(event) {
                var messages = document.getElementById('messages')
                var message = document.createElement('li')
                var content = document.createTextNode(event.data)
                message.appendChild(content)
                messages.appendChild(message)
            };
            function sendMessage(event) {
                var input = document.getElementById("messageText")
                ws.send(input.value)
                input.value = ''
                event.preventDefault()
            }
        </script>
    </body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(html)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await websocket.send_text(f"Message text was: {data}")
```
## Create a `websocket` { #create-a-websocket }

In your **FastAPI** application, create a `websocket`:

```python
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse

app = FastAPI()

html = """
<!DOCTYPE html>
<html>
    <head>
        <title>Chat</title>
    </head>
    <body>
        <h1>WebSocket Chat</h1>
        <form action="" onsubmit="sendMessage(event)">
            <input type="text" id="messageText" autocomplete="off"/>
            <button>Send</button>
        </form>
        <ul id='messages'>
        </ul>
        <script>
            var ws = new WebSocket("ws://localhost:8000/ws");
            ws.onmessage = function(event) {
                var messages = document.getElementById('messages')
                var message = document.createElement('li')
                var content = document.createTextNode(event.data)
                message.appendChild(content)
                messages.appendChild(message)
            };
            function sendMessage(event) {
                var input = document.getElementById("messageText")
                ws.send(input.value)
                input.value = ''
                event.preventDefault()
            }
        </script>
    </body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(html)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await websocket.send_text(f"Message text was: {data}")
```

> **Note: Technical Details**
>
>
> You can also use `from starlette.websockets import WebSocket`.
>
> **FastAPI** provides the same `WebSocket` directly, just for developer convenience. But it comes directly from Starlette.

## Await for Messages and Send Messages { #await-for-messages-and-send-messages }

In your WebSocket route, you can use `await` to wait for messages and send messages.

```python
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse

app = FastAPI()

html = """
<!DOCTYPE html>
<html>
    <head>
        <title>Chat</title>
    </head>
    <body>
        <h1>WebSocket Chat</h1>
        <form action="" onsubmit="sendMessage(event)">
            <input type="text" id="messageText" autocomplete="off"/>
            <button>Send</button>
        </form>
        <ul id='messages'>
        </ul>
        <script>
            var ws = new WebSocket("ws://localhost:8000/ws");
            ws.onmessage = function(event) {
                var messages = document.getElementById('messages')
                var message = document.createElement('li')
                var content = document.createTextNode(event.data)
                message.appendChild(content)
                messages.appendChild(message)
            };
            function sendMessage(event) {
                var input = document.getElementById("messageText")
                ws.send(input.value)
                input.value = ''
                event.preventDefault()
            }
        </script>
    </body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(html)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await websocket.send_text(f"Message text was: {data}")
```
You can receive and send binary, text, and JSON data.

## Try It { #try-it }

Put the code in a file `main.py`, then run your application:

<div class="termy">

```console
$ uv run fastapi dev

<span style="color: green;">INFO</span>:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

</div>

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

You will see a simple page like this:

![Initial state of the WebSocket chat page](assets/20-websockets-official-image01.png)

You can type a message in the input box and send it:

![Typing a message in the input box ready to send](assets/20-websockets-official-image02.png)

Your **FastAPI** application will reply via WebSockets:

![FastAPI replying to a message via WebSocket](assets/20-websockets-official-image03.png)

You can send (and receive) multiple messages:

![Sending and receiving multiple messages over the same WebSocket connection](assets/20-websockets-official-image04.png)

All these messages will use the same WebSocket connection.

## Using `Depends` and Others { #using-depends-and-others }

In a WebSocket endpoint, you can import and use the following from `fastapi`:

* `Depends`
* `Security`
* `Cookie`
* `Header`
* `Path`
* `Query`

They work the same way as in other FastAPI endpoints/*path operations*:

```python
from typing import Annotated

from fastapi import (
    Cookie,
    Depends,
    FastAPI,
    Query,
    WebSocket,
    WebSocketException,
    status,
)
from fastapi.responses import HTMLResponse

app = FastAPI()

html = """
<!DOCTYPE html>
<html>
    <head>
        <title>Chat</title>
    </head>
    <body>
        <h1>WebSocket Chat</h1>
        <form action="" onsubmit="sendMessage(event)">
            <label>Item ID: <input type="text" id="itemId" autocomplete="off" value="foo"/></label>
            <label>Token: <input type="text" id="token" autocomplete="off" value="some-key-token"/></label>
            <button onclick="connect(event)">Connect</button>
            <hr>
            <label>Message: <input type="text" id="messageText" autocomplete="off"/></label>
            <button>Send</button>
        </form>
        <ul id='messages'>
        </ul>
        <script>
        var ws = null;
            function connect(event) {
                var itemId = document.getElementById("itemId")
                var token = document.getElementById("token")
                ws = new WebSocket("ws://localhost:8000/items/" + itemId.value + "/ws?token=" + token.value);
                ws.onmessage = function(event) {
                    var messages = document.getElementById('messages')
                    var message = document.createElement('li')
                    var content = document.createTextNode(event.data)
                    message.appendChild(content)
                    messages.appendChild(message)
                };
                event.preventDefault()
            }
            function sendMessage(event) {
                var input = document.getElementById("messageText")
                ws.send(input.value)
                input.value = ''
                event.preventDefault()
            }
        </script>
    </body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(html)

async def get_cookie_or_token(
    websocket: WebSocket,
    session: Annotated[str | None, Cookie()] = None,
    token: Annotated[str | None, Query()] = None,
):
    if session is None and token is None:
        raise WebSocketException(code=status.WS_1008_POLICY_VIOLATION)
    return session or token

@app.websocket("/items/{item_id}/ws")
async def websocket_endpoint(
    *,
    websocket: WebSocket,
    item_id: str,
    q: int | None = None,
    cookie_or_token: Annotated[str, Depends(get_cookie_or_token)],
):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await websocket.send_text(
            f"Session cookie or query token value is: {cookie_or_token}"
        )
        if q is not None:
            await websocket.send_text(f"Query parameter q is: {q}")
        await websocket.send_text(f"Message text was: {data}, for item ID: {item_id}")
```

> **Note: Note**
>
>
> Since this is a WebSocket, raising `HTTPException` doesn't make much sense; instead, raise `WebSocketException`.
>
> You can use the [valid close codes defined in the specification](https://tools.ietf.org/html/rfc6455#section-7.4.1).

### Try the WebSockets with Dependencies { #try-the-websockets-with-dependencies }

Run your application:

<div class="termy">

```console
$ uv run fastapi dev

<span style="color: green;">INFO</span>:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

</div>

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

In the page, you can set:

* "Item ID", used for the path.
* "Token", as a query parameter.

> **Tip: Tip**
>
>
> Note that the query parameter `token` will be handled by the dependency.

With that, you can connect the WebSocket, then send and receive messages:

![WebSocket connection and message echo with token dependency](assets/20-websockets-official-image05.png)

## Handling Disconnections and Multiple Clients { #handling-disconnections-and-multiple-clients }

When a WebSocket connection closes, `await websocket.receive_text()` will raise a `WebSocketDisconnect` exception, which you can catch and handle, as in this example.

```python
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

app = FastAPI()

html = """
<!DOCTYPE html>
<html>
    <head>
        <title>Chat</title>
    </head>
    <body>
        <h1>WebSocket Chat</h1>
        <h2>Your ID: <span id="ws-id"></span></h2>
        <form action="" onsubmit="sendMessage(event)">
            <input type="text" id="messageText" autocomplete="off"/>
            <button>Send</button>
        </form>
        <ul id='messages'>
        </ul>
        <script>
            var client_id = Date.now()
            document.querySelector("#ws-id").textContent = client_id;
            var ws = new WebSocket(`ws://localhost:8000/ws/${client_id}`);
            ws.onmessage = function(event) {
                var messages = document.getElementById('messages')
                var message = document.createElement('li')
                var content = document.createTextNode(event.data)
                message.appendChild(content)
                messages.appendChild(message)
            };
            function sendMessage(event) {
                var input = document.getElementById("messageText")
                ws.send(input.value)
                input.value = ''
                event.preventDefault()
            }
        </script>
    </body>
</html>
"""

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)

manager = ConnectionManager()

@app.get("/")
async def get():
    return HTMLResponse(html)

@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: int):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.send_personal_message(f"You wrote: {data}", websocket)
            await manager.broadcast(f"Client #{client_id} says: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(f"Client #{client_id} left the chat")
```
Try the following:

* Open the application with multiple browser tabs.
* Send messages from those tabs.
* Then close one of the tabs.

This will raise a `WebSocketDisconnect` exception, and all other clients will receive a message like the following:

```
Client #1596980209979 left the chat
```

> **Tip: Tip**
>
>
> The application above is a minimal and simple example demonstrating how to handle and broadcast messages to multiple WebSocket connections.
>
> But remember, since everything is handled in memory as a single list, it only works while the process is running and with a single process.
>
> If you need a simpler but more robust solution integrated with FastAPI, supporting Redis, PostgreSQL, or others, check out [encode/broadcaster](https://github.com/encode/broadcaster).

## More Info { #more-info }

To learn about more options, check Starlette's documentation:

* [The `WebSocket` class](https://starlette.dev/websockets/).
* [Class-based WebSocket handling](https://starlette.dev/endpoints/#websocketendpoint).
