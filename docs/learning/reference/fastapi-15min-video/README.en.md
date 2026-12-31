# FastAPI 15-Minute Introductory Video Summary

<details class="fold-list">
<summary>Video information and how to read this</summary>

- Video: [Python FastAPI Tutorial: Build a REST API in 15 Minutes](https://www.youtube.com/watch?v=iWS9ogMPOI0) (pixegami, YouTube)
- Date compiled: 2026-12-29; chapters restructured along the learning route on 2026-12-30
- In one sentence: In 15 minutes, using a to-do list application, it runs through the core of getting started with FastAPI; suitable to watch once as a preview before studying Stage 1.
- How to read: Chapters are divided along the learning route (install → first endpoint → routes → parameters → models → docs), not as a playback-time log; 85 screenshots in total are grouped into the corresponding chapters, each image has a figure title below it, the small text under the title is a video timestamp link that jumps to the corresponding second of the original video when opened, and below that the screen content is written out in full (code/commands/page text transcription); each section opens with a paraphrase in our own words of what the author means, matched to the screenshots.

</details>

<details class="fold-list">
<summary>Learning route</summary>

- Tour: Why use FastAPI
- 1. Installation and startup
- 2. The first endpoint: root path
- 3. Routes and POST: adding things to the list
- 4. Path parameters: fetching a single item by id
- 5. Error handling: changing 500 to 404
- 6. Query parameters: limit controls the count
- 7. Request body and Pydantic model validation
- 8. Response model response_model
- 9. Automatic documentation /docs: Swagger UI
- 10. ReDoc documentation
- 11. openapi.json: the source of the documentation
- 12. FastAPI vs Flask / Django
- 13. Summary: what to learn next

</details>

## Tour: Why Use FastAPI

The author first makes clear what this episode will do: build a runnable API application from scratch with FastAPI. His reasons for recommending this framework are just three — easy to get started with, fast to write, and high performance, with the high performance largely coming from its default support for async. The opening also shows what the finished product looks like first: the startup command, the written code, and the built-in interactive documentation page, so viewers know what they will get after fifteen minutes. This section's goals are set accordingly: install the framework, build the first application, and open its built-in documentation.

![Presenter opening: building an API application with FastAPI](images/01-0000.jpg)

<small>[Video 00:00](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=0s)</small>

The presenter appears on camera to open, introducing that this episode will use FastAPI to build an API application. The screen has no subtitles, slides, or code.

![Three benefits of FastAPI: easy to learn, fast development, high performance](images/02-0018.jpg)

<small>[Video 00:18](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=18s)</small>

The slide lists three benefits of FastAPI, and the presenter goes through them one by one: easy to learn, fast development, high performance (async by default).

```text
✅ BENEFITS

👉 Easy To Learn
👉 Fast Development
👉 High Performance
```

![FastAPI is designed specifically for building APIs](images/03-0032.jpg)

<small>[Video 00:32](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=32s)</small>

The presenter continues on camera, explaining that FastAPI is a framework designed specifically for building APIs and that its performance ranks near the front among Python frameworks. The screen has no text.

![Preview: uvicorn startup command](images/04-0038.jpg)

<small>[Video 00:38](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=38s)</small>

Preview screen: the startup command typed in the terminal (not yet executed). This is the uvicorn startup method that will be used later.

```bash
uvicorn main:app --reload
```

![Preview: finished main.py code with three endpoints](images/05-0040.jpg)

<small>[Video 00:40](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=40s)</small>

Preview screen: the finished `main.py` code in VS Code, with three endpoints already written — the root path, POST adding, and GET fetching by id and raising 404. The end of the last line is covered by the presenter's small window.

```python
@app.get("/")
def root():
    return {"Hello": "World"}



@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items



@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not f...
```

![Preview: Swagger UI automatic documentation](images/06-0042.jpg)

<small>[Video 00:42](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=42s)</small>

Preview screen: the browser opens the Swagger UI at `127.0.0.1:8000/docs`, automatically listing four endpoints and Schemas, with the mouse resting on the second GET.

```text
FastAPI  0.1.0  OAS3
/openapi.json

default

GET   /                  Root
GET   /items             List Items
POST  /items             Create Item
GET   /items/{item_id}   Get Item

Schemas
HTTPValidationError  >
Item                 >
ValidationError      >
```

![This episode's goals: install, build an app, view the interactive documentation](images/07-0045.jpg)

<small>[Video 00:45](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=45s)</small>

The presenter appears on camera to close the opening, stating this episode's goals: install FastAPI, build the first application, and view the built-in interactive documentation. The screen has no text.

![Channel intro transition](images/08-0046.jpg)

<small>[Video 00:46](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=46s)</small>

Channel intro transition: a pink-purple origami logo on a black background plus the `pixegami` lettering, with no explanatory content.

## 1. Installation and Startup

Installation requires only two packages: FastAPI itself is responsible for writing endpoints, and uvicorn is the server that runs the application. The author actually typed the install command in the terminal, but his machine had long since had them installed, so the output was all "requirement already satisfied" with no actual downloading. The key point of this step is distinguishing the two roles: the framework manages logic, the server manages serving externally, and starting the application later relies precisely on uvicorn.

![Install commands: fastapi and uvicorn](images/09-0049.jpg)

<small>[Video 00:49](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=49s)</small>

The slide illustrates the install commands: installing the two packages, FastAPI itself and the uvicorn server.

```bash
pip install fastapi
pip install uvicorn
```

![Typing the install command in the terminal](images/10-0102.jpg)

<small>[Video 01:02](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=62s)</small>

Terminal hands-on: typing the install command in the `fastapi-tutorial` project directory (not yet executed to produce output).

```bash
→ pip install fastapi
```

![Install output: dependencies already installed](images/11-0103.jpg)

<small>[Video 01:03](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=63s)</small>

Install output: a string of `Requirement already satisfied`, indicating that fastapi 0.94.0 and dependencies such as starlette and pydantic 1.10.5 were already installed, so nothing was actually downloaded.

## 2. The First Endpoint: Root Path

The first application is only a few lines: import FastAPI, create the application object, bind the root path to a function with a decorator, and the function returns a dictionary. After starting the server and opening the root address in the browser, the page directly displays JSON — the author uses this to explain that the returned dictionary is automatically converted by the framework into a JSON response, with no need to assemble strings yourself. Once the endpoint works, the whole chain is connected.

![Creating a blank main.py](images/12-0106.jpg)

<small>[Video 01:06](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=66s)</small>

VS Code creates a blank `main.py`, with the cursor on line 2 and no code written yet. The Explorer on the left has `__pycache__`, `.git`, `.gitignore`, `main.py`, and `README.md`.

![First application finished: root path route](images/12a-0120.jpg)

<small>[Video 01:20](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=80s)</small>

Additional screenshot at 01:20: the first application in `main.py` is finished — importing FastAPI, creating `app`, and the root path route returning a dictionary, with the `@app.get("/")` line selected for explanation.

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def root():
    return {"Hello": "World"}
```

![Terminal cleared, ready to start](images/13-0137.jpg)

<small>[Video 01:37](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=97s)</small>

After clearing the terminal, only the prompt remains, ready to type the startup command. The screen has no command output.

![Complete uvicorn startup output](images/13a-0158.jpg)

<small>[Video 01:58](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=118s)</small>

Additional screenshot at 01:58: the complete output after executing the startup command in the terminal — uvicorn running on 127.0.0.1:8000, the hot-reload process started, and application startup complete.

```bash
→ uvicorn main:app --reload
INFO:     Will watch for changes in these directories: ['/Users/pixegami/tutorials/fastapi-tutorial']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [27822] using StatReload
INFO:     Started server process [27824]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

![Browser visiting the root path returns JSON](images/14-0200.jpg)

<small>[Video 02:00](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=120s)</small>

The browser visits `127.0.0.1:8000`, and the page displays the root path return value as JSON; the first endpoint works.

```json
{
    "Hello": "World"
}
```

## 3. Routes and POST: Adding Things to the List

Being able to read alone is not enough; the author starts adding to-do items to an in-memory list. He adds a POST route that appends the incoming content to the list and returns the whole list, and uses curl in the terminal to send requests for verification: first adding an apple, then an orange, with the list in the response growing step by step. This shows that the data is temporarily stored in memory and will be cleared when the service restarts, but that is enough to demonstrate how routes receive and save data.

![Chapter page: Creating Routes](images/15-0221.jpg)

<small>[Video 02:21](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=141s)</small>

Chapter title page: `CREATING ROUTES`, entering the section on adding routes.

![Minimal application: root path GET route](images/16-0237.jpg)

<small>[Video 02:37](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=157s)</small>

The minimal application in `main.py` is written: importing FastAPI, creating `app`, and the root path GET route returning a dictionary.

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def root():
    return {"Hello": "World"}
```

![POST route just written, app.post signature hint](images/16a-0254.jpg)

<small>[Video 02:54](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=174s)</small>

Additional screenshot at 02:54: the POST route has just been written, and the editor hover hint expands the complete signature of `app.post` (parameters such as path, response_model, status_code, tags); at this point the function's last line is still `return item` (returning only a single item, later changed to return the whole list).

```python
@app.post("/items")
def create_item(item: str):
    items.append(item)
    return item
```

![curl sending POST to /items](images/17-0314.jpg)

<small>[Video 03:14](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=194s)</small>

The terminal uses curl to send a POST to `/items`, passing item as the query parameter `item=apple`; the screen does not yet show the response.

```bash
→ curl -X POST -H "Content-Type: application/json" 'http://127.0.0.1:8000/items?item=apple'
```

![curl POST response: the list now has apple](images/17a-0328.jpg)

<small>[Video 03:28](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=208s)</small>

Additional screenshot at 03:28: the response after executing the curl POST; the list now has the first to-do item, apple.

```bash
→ curl -X POST -H "Content-Type: application/json" 'http://127.0.0.1:8000/items?item=apple'
["apple"]
```

![POST route: appending to the in-memory list](images/18-0341.jpg)

<small>[Video 03:41](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=221s)</small>

The code adds a POST route: appending the incoming `item` to the in-memory list `items` and returning the whole list.

```python
@app.get("/")
def root():
    return {"Hello": "World"}


@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items
```

![Consecutive POSTs adding apple and orange](images/19-0422.jpg)

<small>[Video 04:22](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=262s)</small>

The terminal sends two consecutive POSTs adding apple and orange, with the response list gradually accumulating, verifying that the data is stored in the in-memory list.

```bash
→ curl -X POST -H "Content-Type: application/json" 'http://127.0.0.1:8000/items?item=apple'
["apple"]

→ curl -X POST -H "Content-Type: application/json" 'http://127.0.0.1:8000/items?item=orange'
["apple", "orange"]
```

## 4. Path Parameters: Fetching a Single Item by id

When fetching a single to-do item, the author writes the number into the path, using curly braces as a placeholder — this is a path parameter. After the function parameter is annotated as an integer, the string passed in the URL is automatically converted to a number, with no manual conversion needed. Using curl to request item 0 and item 1 respectively accurately retrieves the corresponding content, showing that a path parameter is "writing the variable in the address".

![Full view of three routes on one screen](images/18a-0416.jpg)

<small>[Video 04:16](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=256s)</small>

Additional screenshot at 04:16: full view of three routes on one screen — the root path, POST adding, and GET fetching a single item by `item_id`, with the in-memory list `items = []` at the top.

```python
items = []


@app.get("/")
def root():
    return {"Hello": "World"}


@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items


@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    item = items[item_id]
    return item
```

![Path parameter {item_id} fetching a single item](images/20-0442.jpg)

<small>[Video 04:42](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=282s)</small>

The code adds a GET route for fetching a single item by index; the curly-brace `{item_id}` is a path parameter, and annotating it `int` converts the type automatically.

```python
@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items


@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    item = items[item_id]
    return item
```

![Fetching items by index to verify path parameters](images/21-0502.jpg)

<small>[Video 05:02](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=302s)</small>

The terminal fetches items by index: `/items/0` returns apple and `/items/1` returns orange; the path parameter takes effect.

```bash
→ curl -X GET http://127.0.0.1:8000/items/0
"apple"

→ curl -X GET http://127.0.0.1:8000/items/1
"orange"
```

## 5. Error Handling: Changing 500 to 404

When requesting a nonexistent number, the program crashes straight into a 500, with only a single internal-error sentence on the page, of no help to the caller. The author first looks up the classification of HTTP status codes, confirms that "resource does not exist" should use 404 from the client errors, then returns to the code: when the index is out of bounds, proactively raise an exception carrying 404 and explanatory text. Requesting the same address again, what returns becomes clearly structured JSON, and the caller can tell at a glance that the thing does not exist rather than the server being broken. Later he also changes the explanatory text to include the specific number, making it easier to locate when an error occurs.

![Chapter page: Raising Errors](images/22-0527.jpg)

<small>[Video 05:27](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=327s)</small>

Chapter title page: `RAISING ERRORS`, entering the error handling section.

![Requesting a nonexistent index returns 500](images/23-0532.jpg)

<small>[Video 05:32](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=332s)</small>

The terminal requests the nonexistent index `/items/3` (the list has only 2 items); without error handling it directly returns 500 text, carrying no information for the user.

```bash
→ curl -X GET http://127.0.0.1:8000/items/3
Internal Server Error
```

![MDN HTTP status codes overview](images/24-0541.jpg)

<small>[Video 05:41](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=341s)</small>

The browser opens MDN's HTTP status codes overview page, and the presenter introduces the five major classes of status codes.

```text
HTTP response status codes
1. Informational responses (100 – 199)
2. Successful responses (200 – 299)
3. Redirection messages (300 – 399)
4. Client error responses (400 – 499)
5. Server error responses (500 – 599)
```

![MDN client errors 400, 401, 402](images/25-0559.jpg)

<small>[Video 05:59](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=359s)</small>

The MDN page scrolls to the Client error responses section, showing the definitions of 400 Bad Request, 401 Unauthorized, and 402 Payment Required. What the presenter is looking for is 404 in the client error class.

![MDN scrolling to 404 Not Found](images/26-0600.jpg)

<small>[Video 06:00](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=360s)</small>

The MDN page continues scrolling down; after 402 and 403 Forbidden, the 404 Not Found heading appears, with the definition cut off at the bottom of the screen.

![404 definition: the requested resource cannot be found](images/27-0604.jpg)

<small>[Video 06:04](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=364s)</small>

The 404 definition is fully revealed: the server cannot find the requested resource; in an API it also means the endpoint exists but the resource itself does not exist. The presenter chooses 404 to indicate the item does not exist.

```text
404 Not Found
The server cannot find the requested resource. In the browser, this means the URL
is not recognized. In an API, this can also mean that the endpoint is valid but the
resource itself does not exist.
```

![Terminal stopped at Internal Server Error](images/28-0606.jpg)

<small>[Video 06:06](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=366s)</small>

Cutting back to the terminal, it is still stopped at the screen where `/items/3` returned `Internal Server Error`, ready to go back into the code and change it.

![Importing HTTPException to change the code](images/29-0608.jpg)

<small>[Video 06:08](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=368s)</small>

Back in VS Code to change the code: line 1 has already imported `HTTPException`, the in-memory list `items = []` and the three endpoints are all there, and the lower half of `get_item` is cut off by the screen.

```python
from fastapi import FastAPI, HTTPException

app = FastAPI()


items = []


@app.get("/")
def root():
    return {"Hello": "World"}


@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items


@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    item = items[item_id]
```

![First version of error handling: raising 404 with hard-coded detail](images/29a-0632.jpg)

<small>[Video 06:32](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=392s)</small>

Additional screenshot at 06:32: the first version of error handling is written — when the index is out of bounds it raises 404, with `detail` hard-coded as `Item not found` for now (later changed to an f-string carrying the id).

```python
@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail="Item not found")
```

![Requesting /items/3 again returns 404 JSON](images/30-0639.jpg)

<small>[Video 06:39](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=399s)</small>

After the change, requesting `/items/3` again: it is no longer Internal Server Error but returns JSON with detail, showing that raising `HTTPException(404, detail=...)` takes effect.

```bash
→ curl -X GET http://127.0.0.1:8000/items/3
Internal Server Error

→ curl -X GET http://127.0.0.1:8000/items/3
{"detail":"Item 3 not found"}
```

![detail changed to an f-string carrying item_id](images/32a-0713.jpg)

<small>[Video 07:13](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=433s)</small>

Additional screenshot at 07:13: `detail` has been changed to an f-string carrying the specific `item_id`, with three routes on one screen.

```python
@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
```

## 6. Query Parameters: limit Controls the Count

After the list grows longer, the author adds an endpoint that can control the number of items returned: the function parameter limit has a default value of 10; it is not in the path but passed after the question mark — this is a query parameter. Annotating it as an integer likewise converts automatically; if not passed, the default value is used, and if passed, the list is truncated to the passed count. He demonstrates with a list that has accumulated several apples; the numbers returned with and without limit are clearly different.

![Chapter page: Request & Path Parameters](images/31-0648.jpg)

<small>[Video 06:48](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=408s)</small>

Chapter title page: `REQUEST & PATH PARAMETERS`.

![Current state of the code: three endpoints, no list endpoint yet](images/32-0657.jpg)

<small>[Video 06:57](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=417s)</small>

Current state of the code: three endpoints — the root path, POST adding, and GET fetching by id (with 404); at this point there is not yet a list endpoint.

```python
@app.get("/")
def root():
    return {"Hello": "World"}


@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items


@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
```

![POSTing apple again, the list accumulates to 8](images/33-0727.jpg)

<small>[Video 07:27](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=447s)</small>

The terminal POSTs `item=apple` once more; the returned list already has 8 apples — in-memory data accumulated from repeated earlier testing.

![List endpoint query parameter limit, default 10](images/34-0730.jpg)

<small>[Video 07:30](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=450s)</small>

The code adds a list endpoint: the query parameter `limit: int = 10` controls the number returned; annotating it int automatically converts the URL string to an integer, and if not passed, the default value 10 is used.

```python
@app.post("/items")
def create_item(item: str):
    items.append(item)
    return items


@app.get("/items")
def list_items(limit: int = 10):
    return items[0:limit]


@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
```

![POSTing apple again to prepare data for testing limit](images/35-0751.jpg)

<small>[Video 07:51](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=471s)</small>

The terminal POSTs `item=apple` again; the list grows to 9 apples, preparing data for testing limit.

![list_items default value written in the function signature](images/36-0803.jpg)

<small>[Video 08:03](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=483s)</small>

The code again shows `list_items` containing `limit`, with the cursor stopped on a blank line; the presenter emphasizes that the default value is written in the function signature.

![Typing the GET command with limit=3](images/37-0807.jpg)

<small>[Video 08:07](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=487s)</small>

The terminal has typed the GET command with `limit=3` but does not yet show the execution result.

```bash
→ curl -X GET 'http://127.0.0.1:8000/items?limit=3'
```

![Without limit, using the default value returns everything](images/38-0818.jpg)

<small>[Video 08:18](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=498s)</small>

The terminal calls `GET /items` without limit, using the default value 10 to return all 9 apples, with the output highlighted and selected.

```bash
→ curl -X GET 'http://127.0.0.1:8000/items'
["apple","apple","apple","apple","apple","apple","apple","apple","apple"]
```

## 7. Request Body and Pydantic Model Validation

A to-do item being just a string is too thin, so the author switches to a Pydantic model to define the structure: a text field and a boolean field for whether it is done, with a default value. After the POST endpoint is changed to receive this model, the old query-parameter passing method immediately stops working, and data must be passed with a JSON request body; when only the text is passed, the omitted field is automatically filled in. Deliberately writing the field name wrong, the framework directly returns a validation error pointing out which field is missing — this is the value of model validation: the data format is checked at the door, and business code no longer needs to judge each field one by one.

![Full view of the code, leading into defining structure with a model](images/39-0820.jpg)

<small>[Video 08:20](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=500s)</small>

Full view of the code: the root path return value plus the three items endpoints — POST, GET list, and GET single item — with the end of the last line covered by the presenter's small window. From this the presenter leads in: a to-do item should not be just a string; use a model to define the structure.

![Importing BaseModel in preparation](images/39a-0850.jpg)

<small>[Video 08:50](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=530s)</small>

Additional screenshot at 08:50: preparing for the request body model, `from pydantic import BaseModel` is newly added at the top, and `HTTPException` has also been merged into the FastAPI import line; below, the `list_items(limit: int = 10)` query parameter route already exists.

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


items = []
```

![Item model definition complete](images/39b-0902.jpg)

<small>[Video 09:02](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=542s)</small>

Additional screenshot at 09:02: the `Item` model definition is complete, with two fields carrying default values; afterwards POST is changed to receive this model.

```python
class Item(BaseModel):
    text: str = None
    is_done: bool = False
```

![Old passing method POST item=apple, about to demonstrate it failing](images/40-0919.jpg)

<small>[Video 09:19](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=559s)</small>

The terminal has typed the curl command POSTing `item=apple` but does not yet show output, preparing to demonstrate that the old passing method fails after switching to the model.

![create_item changed to receive the Item model](images/41-0927.jpg)

<small>[Video 09:27](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=567s)</small>

The code has been upgraded: `create_item(item: Item)` receives the Pydantic model, and `get_item`'s return type has also been changed to `Item`.

```python
items = []


@app.get("/")
def root():
    return {"Hello": "World"}


@app.post("/items")
def create_item(item: Item):
    items.append(item)
    return items


@app.get("/items")
def list_items(limit: int = 10):
    return items[0:limit]


@app.get("/items/{item_id}")
def get_item(item_id: int) -> Item:
    if item_id < len(items):
```

![Query-parameter passing fails validation; switching to JSON body](images/42-0936.jpg)

<small>[Video 09:36](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=576s)</small>

Terminal comparison: still passing item via query parameter directly fails validation (missing body); the command using `-d` to send a JSON body has been typed, awaiting execution.

```bash
→ curl -X POST -H "Content-Type: application/json" 'http://127.0.0.1:8000/items?item=apple'
{"detail":[{"loc":["body"],"msg":"field required","type":"value_error.missing"}]}

→ curl -X POST -H "Content-Type: application/json" -d '{"text":"apple"}' 'http://127.0.0.1:8000/items'
```

![JSON body POST succeeds, filling in the default value](images/43-0950.jpg)

<small>[Video 09:50](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=590s)</small>

The JSON body POST succeeds: passing only `text`, the returned object automatically has the `is_done: false` default value filled in.

```bash
→ curl -X POST -H "Content-Type: application/json" -d '{"text":"apple"}' 'http://127.0.0.1:8000/items'
[{"text":"apple","is_done":false}]
```

![Back to the code to explain create_item](images/44-0957.jpg)

<small>[Video 09:57](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=597s)</small>

Back to the code to explain `create_item`, the same as image 41. The Explorer has two extra mistakenly generated filename entries such as `{'item':'apple'}` (marked U), produced by earlier curl quoting not being handled properly.

![Emphasizing the is_done default value being filled in automatically](images/45-0959.jpg)

<small>[Video 09:59](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=599s)</small>

The same successful command and output in the terminal, with the cursor stopped at `is_done`, emphasizing that the default value is filled in automatically.

![Item model fields and default values](images/46-1007.jpg)

<small>[Video 10:07](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=607s)</small>

Scrolling to the top of the file to view the model definition: `Item` inherits `BaseModel`, `text` carries the `= None` default, and `is_done` defaults to False.

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


class Item(BaseModel):
    text: str = None
    is_done: bool = False


items = []
```

![Terminal cleared, preparing the next command](images/47-1017.jpg)

<small>[Video 10:17](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=617s)</small>

The terminal is cleared, leaving only an empty prompt, preparing the next command. The screen has no command output.

![Validation error from passing the wrong field name title](images/47a-1029.jpg)

<small>[Video 10:29](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=629s)</small>

Additional screenshot at 10:29: deliberately passing the wrong field name `title` (the model wants `text`), FastAPI automatically returns a validation error pointing out that the `text` field is missing in the body.

```bash
→ curl -X POST -H "Content-Type: application/json" -d '{"title":"apple"}' 'http://127.0.0.1:8000/items'
{"detail":[{"loc":["body","text"],"msg":"field required","type":"value_error.missing"}]}
```

![text changed to a required field](images/48-1033.jpg)

<small>[Video 10:33](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=633s)</small>

Model change: removing `text`'s `= None` makes `text: str` a required field, preparing to demonstrate validation failure.

```python
class Item(BaseModel):
    text: str
    is_done: bool = False
```

## 8. Response Model response_model

Requests can be declared with a model, and responses can too. The author adds response models to both GET endpoints: the one fetching a single item declares returning an Item, and the one fetching the list declares returning a list of Items. This way the shape of the returned data is explicitly fixed, the documentation can also accurately display the response structure, and callers do not need to guess what they will get.

![Chapter page: Response Models](images/49-1038.jpg)

<small>[Video 10:38](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=638s)</small>

Chapter title page: `RESPONSE MODELS`.

![Responses can likewise be declared with a model](images/50-1046.jpg)

<small>[Video 10:46](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=646s)</small>

The response model section opens by returning to the code; `Item.text` again shows `text: str = None`, with the cursor at `items = []`. The presenter explains that requests can be modeled, and responses can likewise be declared with the same model.

![Full view of the code before adding response models](images/50a-1056.jpg)

<small>[Video 10:56](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=656s)</small>

Additional screenshot at 10:56: full view of the code before adding response models — POST receives `Item`, `list_items` returns a slice, and `get_item`'s return is annotated `-> Item`.

```python
@app.post("/items")
def create_item(item: Item):
    items.append(item)
    return items


@app.get("/items")
def list_items(limit: int = 10):
    return items[0:limit]


@app.get("/items/{item_id}")
def get_item(item_id: int) -> Item:
    if item_id < len(items):
        return items[item_id]
    else:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
```

![Single-item GET with response_model=Item added](images/50b-1113.jpg)

<small>[Video 11:13](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=673s)</small>

Additional screenshot at 11:13: first adding `response_model=Item` to the single-item GET; the list GET has not had it added yet.

```python
@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int) -> Item:
```

![List GET with response_model as a list of Items added](images/50c-1128.jpg)

<small>[Video 11:28](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=688s)</small>

Additional screenshot at 11:28: the list GET also has `response_model=list[Item]` added; both GETs' response models are now declared (the end of the last line is covered by the presenter's small window).

```python
@app.get("/items", response_model=list[Item])
def list_items(limit: int = 10):
    return items[0:limit]


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int) -> Item:
```

## 9. Automatic Documentation /docs: Swagger UI

Typing curl in the terminal is long and error-prone, so the author instead opens the framework's built-in interactive documentation. The page automatically lists all endpoints and data models; expanding any endpoint shows parameters, request body examples, and response descriptions; clicking Try it out lets you directly edit the request body and click Execute, and the page also generates the equivalent curl command and the complete response. The author's point is: as long as endpoints and models are written in a standardized way, the documentation does not need separate maintenance — the framework generates it for you, and you can test directly on the page.

![Chapter page: Interactive Documentation](images/51-1141.jpg)

<small>[Video 11:41](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=701s)</small>

Chapter title page: `INTERACTIVE DOCUMENTATION`.

![curl passing the wrong field name, validation error](images/52-1159.jpg)

<small>[Video 11:59](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=719s)</small>

The terminal uses curl to pass only `title` (field name written wrong), returning a validation error for the missing required `text`. The presenter uses this to say: typing curl in the terminal is troublesome, leading into the interactive documentation.

```bash
→ curl -X POST -H "Content-Type: application/json" -d '{"title":"apple"}' 'http://127.0.0.1:8000/items'
{"detail":[{"loc":["body","text"],"msg":"field required","type":"value_error.missing"}]}
```

![Swagger UI listing all endpoints](images/53-1207.jpg)

<small>[Video 12:07](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=727s)</small>

The browser opens `127.0.0.1:8000/docs`, and Swagger UI automatically lists all 4 endpoints and 3 Schemas.

```text
FastAPI  0.1.0  OAS3
/openapi.json

default
GET   /                  Root
GET   /items             List Items
POST  /items             Create Item
GET   /items/{item_id}   Get Item

Schemas
HTTPValidationError  >
Item                 >
ValidationError      >
```

![Expanding GET /items/{item_id} details](images/54-1222.jpg)

<small>[Video 12:22](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=742s)</small>

Expanding the `GET /items/{item_id}` details: the path parameter `item_id` is a required integer, the Try it out button, and 200/422 response descriptions, with the 200 example being the Item structure.

```text
Parameters                                  [Try it out]
Name        Description
item_id * required      [item_id          ]
integer
(path)

Responses
200     Successful Response                 No links
        Example Value | Schema
        {
          "text": "string",
          "is_done": false
        }
422     Validation Error                    No links
```

![Swagger UI page header and complete endpoint list](images/55-1224.jpg)

<small>[Video 12:24](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=744s)</small>

The same expanded-state page scrolled up, revealing the page header title and the complete endpoint list, with the mouse stopped on that endpoint's title row.

![Expanding the POST /items request body example](images/56-1227.jpg)

<small>[Video 12:27](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=747s)</small>

Expanding `POST /items`: no parameters, request body required, the example value is the Item structure, with Try it out in the top-right corner.

```text
Parameters                                  [Try it out]
No parameters

Request body required                       [application/json]
Example Value | Schema
{
  "text": "string",
  "is_done": false
}
```

![After Try it out, the request body is editable](images/57-1229.jpg)

<small>[Video 12:29](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=749s)</small>

After clicking Try it out: the button becomes Cancel, the request body becomes an editable text box, and a blue Execute button appears below.

![Execute generating curl and a 200 response](images/58-1236.jpg)

<small>[Video 12:36](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=756s)</small>

Changing text to walk the dog and clicking Execute, the page generates the equivalent curl, the Request URL, and a 200 response.

```bash
curl -X 'POST' \
  'http://127.0.0.1:8000/items' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "text": "walk the dog",
  "is_done": false
}'
```

```json
[
  {
    "text": "walk the dog",
    "is_done": false
  }
]
```

![Execution result response headers fully revealed](images/59-1236.jpg)

<small>[Video 12:36](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=756s)</small>

The same execution result screen shifted slightly up, with the response headers fully revealed: `content-length: 41`, `content-type: application/json`, `server: uvicorn`.

![Selecting the automatically generated curl command](images/60-1240.jpg)

<small>[Video 12:40](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=760s)</small>

The presenter selects and highlights the curl command automatically generated by the page, emphasizing that it can be copied directly to the terminal for use; below, the pre-declared 200 response description is revealed.

![Full view of the POST execution result](images/61-1242.jpg)

<small>[Video 12:42](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=762s)</small>

Full view of the same POST execution result: curl, Request URL, 200 response body and response headers, with the Responses declaration area beginning to appear below.

![The filled-in request body and execution response](images/62-1244.jpg)

<small>[Video 12:44](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=764s)</small>

The top half of the page is the filled-in request body (text is walk the dog, is_done is false), and the bottom half is the curl and 200 response body after execution.

![Swagger UI overview with POST expanded](images/63-1245.jpg)

<small>[Video 12:45](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=765s)</small>

Swagger UI overview, with `POST /items` expanded and the request body filled in; the Cancel/Reset and Execute/Clear buttons are all present.

![Expanding the GET single-item endpoint details](images/65-1249.jpg)

<small>[Video 12:49](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=769s)</small>

Expanding `GET /items/{item_id}`, with the path parameter and 200/422 response descriptions; the same details page as image 54.

## 10. ReDoc Documentation

Besides Swagger UI, the framework also comes with another documentation page, ReDoc: endpoint navigation on the left, explanations in the middle, and response examples on the right, laid out more like a formal API manual. The author just takes a quick look, explaining that the same endpoint definitions can switch to a different documentation appearance without changing the content.

![ReDoc documentation three-column layout](images/66-1254.jpg)

<small>[Video 12:54](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=774s)</small>

Opening the ReDoc documentation at `/redoc`: endpoint navigation on the left, explanations in the middle, response examples on the right. List Items' query parameter `limit` is an integer defaulting to 10, and the Root response example is null.

```text
FastAPI (0.1.0)
Download OpenAPI specification: Download

Root
GET /
Response samples 200: null

List Items
QUERY PARAMETERS
limit  integer (Limit)  Default: 10
GET /items
```

![ReDoc scrolled full view](images/66a-1259.jpg)

<small>[Video 12:59](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=779s)</small>

Additional screenshot at 12:59: full view of the ReDoc page after scrolling — endpoint navigation on the left, Root and List Items explanations in the middle (`limit` integer default 10, 422 Validation Error), and response examples on the right (Root is null, the List Items example contains text/is_done).

```text
FastAPI (0.1.0)
Download OpenAPI specification: Download

Root
GET /
Response samples 200: null

List Items
QUERY PARAMETERS
limit  integer (Limit)  Default: 10
GET /items
Responses: 200 Successful Response / 422 Validation Error
```

## 11. openapi.json: The Source of the Documentation

Behind both documentation pages is actually the same data: the OpenAPI specification JSON automatically generated by the framework, spelling out each path, parameter, and response structure. The author opens this raw file to explain that the documentation pages merely render this specification; the specification can also be exported to other tools to generate client code, so it is the source of the entire documentation system.

![Pointing at the /openapi.json link](images/67-1303.jpg)

<small>[Video 13:03](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=783s)</small>

Back to the Swagger UI overview, with the mouse pointing at the `/openapi.json` link below the title, preparing to open the raw schema.

![openapi.json raw schema](images/68-1307.jpg)

<small>[Video 13:07](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=787s)</small>

The browser opens `/openapi.json`, the OpenAPI specification JSON automatically generated by FastAPI (Parsed collapsed view), containing version, paths, parameters, and response definitions, exportable for generating clients.

```json
{
  "openapi": "3.0.2",
  "info": {
    "title": "FastAPI",
    "version": "0.1.0"
  },
  "paths": {
    "/": {
      "get": {
        "summary": "Root",
        "operationId": "root__get",
        "responses": {
          "200": {
            "description": "Successful Response",
            "content": {
              "application/json": {
                "schema": {}
              }
            }
          }
        }
      }
    },
    "/items": {
      "get": {
        "summary": "List Items",
        "operationId": "list_items_items_get",
        "parameters": [
          {
            "required": false,
            "schema": {
              "title": "Limit",
              "type": "integer",
              "default": 10
            },
            "name": "limit",
            "in": "query"
          }
        ]
      }
    }
  }
}
```

![The /items path section of openapi.json](images/68a-1320.jpg)

<small>[Video 13:20](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=800s)</small>

Additional screenshot at 13:20: `/openapi.json` scrolled to the `/items` path section — `list_items`' limit parameter, the 200 response schema referencing `#/components/schemas/Item`, the 422 referencing HTTPValidationError, with POST Create Item appearing below.

```json
"get": {
  "summary": "List Items",
  "operationId": "list_items_items_get",
  "parameters": [
    {
      "required": false,
      "schema": {"title": "Limit", "type": "integer", "default": 10},
      "name": "limit",
      "in": "query"
    }
  ],
  "responses": {
    "200": {
      "description": "Successful Response",
      "content": {
        "application/json": {
          "schema": {
            "title": "Response List Items Items Get",
            "type": "array",
            "items": {"$ref": "#/components/schemas/Item"}
          }
        }
      }
    },
    "422": {"description": "Validation Error"}
  }
}
```

## 12. FastAPI vs Flask / Django

Finally, the author compares FastAPI with Flask and Django, laying out its advantages and shortcomings. The core point is: for building APIs, FastAPI has the supporting pieces such as validation and documentation built in, saving you from assembling them yourself; but it focuses on the API layer, and complete website functionality is not its positioning — the choice depends on what you are building.

![FastAPI vs Flask comparison slide](images/69-1331.jpg)

<small>[Video 13:31](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=811s)</small>

Comparison slide FastAPI vs Flask: two advantages and one disadvantage.

```text
⚔️ FASTAPI VS FLASK

✅ Async By Default
✅ Easier To Use
❌ Less Adoption and Support
```

## 13. Summary: What to Learn Next

In closing, the author gives directions for going deeper: connect the application to a database so data can be persisted, add JWT authentication to protect the endpoints, and finally deploy the application online. In other words, these fifteen minutes only build the skeleton of the API; a real project still needs to add the three pieces of storage, security, and going live.

![Closing: next steps are database, authentication, deployment](images/70-1436.jpg)

<small>[Video 14:36](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=876s)</small>

The presenter appears full-screen to close, suggesting learning to connect a database, JWT authentication, and deploying online as next steps. The screen has no text.

![Black ending transition](images/71-1513.jpg)

<small>[Video 15:13](https://www.youtube.com/watch?v=iWS9ogMPOI0&t=913s)</small>

Black ending transition screen, with a white X with chromatic aberration in the center and no explanatory content.

## Correspondence with Stage 1

| Video content | Stage 1 document |
|---|---|
| Installation and startup, first endpoint, interactive documentation | 01-first-steps |
| Path parameter `/items/{item_id}` | 02-path-params |
| Query parameter `limit` | 03-query-params |
| Pydantic request body model | 04-body, 09-body-fields |
| Response model `response_model` | 17-response-model |
| HTTPException error handling | 24-handling-errors |

## Outdated-Point Reminders

<details class="fold-list">
<summary>Outdated-point reminders</summary>

- The video uses `uvicorn main:app --reload` to start; now use `uv run fastapi dev` (in ai-lab, include each section's `main.py` path).
- The video's POST first passing data via query parameter is only a demonstration; the formal form is the Pydantic JSON body kind that comes later.

</details>
