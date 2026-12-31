# First Steps: Creating the App and the First Endpoint ⭐

Learning index: [Tutorial - User Guide 01-first-steps](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/first-steps/ (MIT license)

## Goals for this section

- Be able to create a FastAPI instance and declare a path operation with `@app.get`
- Be able to run the application with `uv run fastapi dev`
- Be able to view the API documentation at `/docs` and `/redoc`, and know the OpenAPI overview
- Know that return values are automatically converted to JSON
- Know that you can configure the application entry point with `entrypoint`

The simplest FastAPI file could look like this:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

<div class="code-annot" data-legend-title="What this code does" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
from fastapi import <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">FastAPI</span><br>
<br>
<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">app = FastAPI()</span><br>
<br>
<span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">@app.get("/")</span><br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">async def root():</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;return <span style="border:2.5px dashed #ec4899;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(236,72,153,.16);color:#ec4899">{{"message": "Hello World"}}</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">FastAPI</b>: imports the <code>FastAPI</code> class from the <code>fastapi</code> package; it provides all the functionality for creating the app, binding routes, etc.</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">app = FastAPI()</b>: creates a FastAPI instance <code>app</code>; all the endpoints that follow are attached to it, and this <code>app</code> is what the server looks for when it runs.</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">@app.get("/")</b>: the path operation decorator, binding the function below to <code>GET /</code>: it is called when the root path is accessed. Similar to Spring's <code>@GetMapping("/")</code>.</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">async def root():</b>: the path operation function; <code>async</code> marks it as an asynchronous function. <code>root</code> is just the function name; renaming it to <code>abc</code> wouldn't affect access to <code>/</code> — what matters is the decorator above.</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #ec4899;border-radius:5px;margin-top:4px;background:rgba(236,72,153,.25)"></span><span><b style="color:#ec4899">{"message": "Hello World"}</b>: returns a dict; FastAPI automatically converts it to a JSON response, with no manual serialization needed.</span></div>
</div>
</div>

Copy it to a file `main.py`.

> **Tip**
>
>
> FastAPI has an [official VS Code extension](https://marketplace.visualstudio.com/items?itemName=FastAPILabs.fastapi-vscode) (and Cursor), which provides many features, including a path operation browser, path operation search, CodeLens navigation in tests (jumping from a test to the definition), and FastAPI Cloud deployment and logs, all from within your editor.
>
> On-site docs: [03 Installing the Python extension in VS Code](../../tools/03-vscode-python-extension.en.md)
>

Run the live server:

```console
$ uv run fastapi dev

   FastAPI   Starting development server 🚀

             Searching for package file structure from directories
             with __init__.py files
             Importing from /home/user/code/awesomeapp

    module   🐍 main.py

      code   Importing the FastAPI app object from the module with
             the following code:

             from main import app

       app   Using import string: main:app

    server   Server started at http://127.0.0.1:8000
    server   Documentation at http://127.0.0.1:8000/docs

       tip   Running in development mode, for production use:
             fastapi run

             Logs:

      INFO   Will watch for changes in these directories:
             ['/home/user/code/awesomeapp']
      INFO   Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C
             to quit)
      INFO   Started reloader process [383138] using WatchFiles
      INFO   Started server process [383153]
      INFO   Waiting for application startup.
      INFO   Application startup complete.
```

In the output, there will be a line like:

```hl_lines="4"
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

That line shows the URL where your app is being served, in your local machine.

## Check it { #check-it }

Open your browser at [http://127.0.0.1:8000](http://127.0.0.1:8000).

You will see the JSON response as:

```JSON
{"message": "Hello World"}
```

## Interactive API docs { #interactive-api-docs }

Now go to [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

You will see the automatic interactive API documentation (provided by [Swagger UI](https://github.com/swagger-api/swagger-ui)):

![Swagger UI interactive documentation: GET /items/{item_id}](assets/01-first-steps-official-index-01-swagger-ui-simple.png)

## Alternative API docs { #alternative-api-docs }

And now, go to [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc).

You will see the alternative automatic documentation (provided by [ReDoc](https://github.com/Redocly/redoc)):

![ReDoc alternative documentation: GET /items/{item_id}](assets/01-first-steps-official-index-02-redoc-simple.png)

## OpenAPI { #openapi }

**FastAPI** generates a "schema" with all your API using the **OpenAPI** standard for defining APIs.

#### "Schema" { #schema }

A "schema" is a definition or description of something. Not the code that implements it, but just an abstract description.

#### API "schema" { #api-schema }

In this case, [OpenAPI](https://github.com/OAI/OpenAPI-Specification) is a specification that dictates how to define an API schema.

This schema definition includes your API paths, the possible parameters they take, etc.

#### Data "schema" { #data-schema }

The term "schema" might also refer to the shape of some data, like JSON content.

In that case, it would mean the JSON attributes, and the data types they have, etc.

#### OpenAPI and JSON Schema { #openapi-and-json-schema }

OpenAPI defines an API schema for your API. And that schema includes definitions (or "schemas") of the data sent and received by your API using the JSON data schema standard: **JSON Schema**.

#### Check the `openapi.json` { #check-the-openapi-json }

If you are curious about how that raw OpenAPI schema looks like, FastAPI automatically generates a JSON (schema) with the complete description of all your API.

You can see it directly at: [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json).

It will show a JSON like:

```JSON
{
  "openapi": "3.1.0",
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
    }
  }
}
```

#### What is OpenAPI for { #what-is-openapi-for }

The OpenAPI schema is what powers the two interactive documentation systems included.

And there are dozens of alternatives, all based on OpenAPI. You could easily add any of those alternatives to your application built with **FastAPI**.

You could also use it to generate code automatically, for clients that communicate with your API. For example, a web frontend, mobile or IoT applications.


<details class="fold-quote"><summary>Extra: OpenAPI and Swagger</summary>

**schema = a structural definition / blueprint**: a specification of "what it looks like", not implementation code:

- Database schema: which fields a table has, what types they are, and which one is the primary key.
- JSON schema: which properties a piece of JSON has, and what type each property is.
- API schema: which paths an API has, what parameters it takes, and what structure it returns.

By analogy with Java: a schema is like a DTO class definition + an interface signature, declaring only structure. FastAPI reads your decorators, function signatures and Pydantic models and automatically generates `openapi.json`, this specification; the `/docs` page doesn't look at your code, it only reads this schema to draw the interactive documentation.

**OpenAPI is the specification standard, Swagger is the tool brand.** OpenAPI was originally called Swagger; after being donated to the Linux Foundation in 2015 it was renamed OpenAPI and became the industry standard; Swagger remained the name for the tools, for example Swagger UI is that interface at `/docs`. What people colloquially call "Swagger docs" is formally OpenAPI documentation.

</details>

## Configure the app `entrypoint` in `pyproject.toml` { #configure-the-app-entrypoint-in-pyproject-toml }

You can configure the location of your app in the `pyproject.toml` file, for example:

```toml
[tool.fastapi]
entrypoint = "main:app"
```

The `entrypoint` tells the `fastapi` command to import the app like:

```python
from main import app
```

If your code structure is like:

```
.
├── backend
│   ├── main.py
│   ├── __init__.py
```

Then you can set the `entrypoint` to:

```toml
[tool.fastapi]
entrypoint = "backend.main:app"
```

This is equivalent to:

```python
from backend.main import app
```

## `fastapi dev` with path or with `--entrypoint` CLI option { #fastapi-dev-with-path-or-with-entrypoint-cli-option }

You can also pass a file path to the `fastapi dev` command, and it will try to infer the FastAPI app object to use:

```console
$ uv run fastapi dev main.py
```

Or you can pass the `--entrypoint` option to the `fastapi dev` command:

```console
$ uv run fastapi dev --entrypoint main:app
```

But then you would need to remember to pass the correct path\entrypoint every time you call the `fastapi` command.

Also, other tools might not be able to find it, for example the [VS Code extension](https://fastapi.tiangolo.com/tutorial/.editor-support/) or [FastAPI Cloud](https://fastapicloud.com), so using `entrypoint` in `pyproject.toml` is recommended.

## Deploy your app (optional) { #deploy-your-app-optional }

You can optionally deploy your FastAPI app to [FastAPI Cloud](https://fastapicloud.com) with a single command. 🚀

```console
$ uv run fastapi deploy

Deploying to FastAPI Cloud...

✅ Deployment successful!

🐔 Ready the chicken! Your app is ready at https://myapp.fastapicloud.dev
```

The CLI will automatically detect your FastAPI app and deploy it to the cloud. If you are not logged in yet, your browser will open to complete the authentication flow.

That's it! Now you can access your app at that URL. ✨

## Recap step by step { #recap-step-by-step }

### Step 1: import `FastAPI` { #step-1-import-fastapi }

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

`FastAPI` is a Python class that provides all the functionality for your API.

> **Note: Technical details**
>
>
> `FastAPI` is a class that inherits directly from `Starlette`.
>
> You can also use all the [Starlette](https://starlette.dev/) functionality with `FastAPI`.
>

### Step 2: create a `FastAPI` "instance" { #step-2-create-a-fastapi-instance }

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

Here the variable `app` will be an "instance" of the class `FastAPI`.

This will be the main point of interaction to create all your API.

### Step 3: create a *path operation* { #step-3-create-a-path-operation }

#### Path { #path }

"Path" here refers to the last part of the URL starting from the first `/`.

So, in a URL like:

```
https://example.com/items/foo
```

...the path would be:

```
/items/foo
```

> **Note**
>
>
> A "path" is also commonly called an "endpoint" or a "route".
>

When building an API, the "path" is the main way to separate "concerns" and "resources".

#### Operation { #operation }

"Operation" here refers to one of the HTTP "methods".

One of:

* `POST`
* `GET`
* `PUT`
* `DELETE`

...and the more exotic ones:

* `OPTIONS`
* `HEAD`
* `PATCH`
* `TRACE`

In the HTTP protocol, you can communicate to each path using one (or more) of these "methods".

---

When building APIs, you normally use these specific HTTP methods to perform a specific action.

Normally you use:

* `POST`: to create data.
* `GET`: to read data.
* `PUT`: to update data.
* `DELETE`: to delete data.

So, in OpenAPI, each of the HTTP methods is called an "operation".

We are also going to call them "operations".

#### Define a *path operation decorator* { #define-a-path-operation-decorator }

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

The `@app.get("/")` tells **FastAPI** that the function right below is in charge of handling requests that go to:

* the path `/`
* using a <dfn title="An HTTP GET method"><code>get</code> operation</dfn>

> **Note: `@decorator` info**
>
>
> The `@something` syntax in Python is called a "decorator".
>
> You put it on top of a function. Like a pretty decorative hat (I guess that's where the term came from).
>
> A "decorator" takes the function below and does something with it.
>
> In our case, this decorator tells **FastAPI** that the function below corresponds to the **path** `/` with an operation `get`.
>
> It is the "**path operation decorator**".
>

You can also use the other operations:

* `@app.post()`
* `@app.put()`
* `@app.delete()`

And the more exotic ones:

* `@app.options()`
* `@app.head()`
* `@app.patch()`
* `@app.trace()`

> **Tip**
>
>
> You are free to use each operation (HTTP method) as you wish.
>
> **FastAPI** doesn't enforce any specific meaning.
>
> The information here is provided as a guide, not a requirement.
>
> For example, when using GraphQL you normally perform all the actions using only `POST` operations.
>

### Step 4: define the **path operation function** { #step-4-define-the-path-operation-function }

This is our "**path operation function**":

* **path**: is `/`.
* **operation**: is `get`.
* **function**: is the function below the "decorator" (below `@app.get("/")`).

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

This is a Python function.

It will be called by **FastAPI** whenever it receives a request to the URL "`/`" using a `GET` operation.

In this case, it's an `async` function.

---

You could also define it as a normal function instead of `async def`:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"message": "Hello World"}
```

> **Note**
>
>
> If you don't know the difference, check [Concurrency: *In a hurry?*](https://fastapi.tiangolo.com/tutorial/.async/#in-a-hurry).
>

### Step 5: return the content { #step-5-return-the-content }

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

You can return a `dict`, `list`, singular values as `str`, `int`, etc.

You can also return Pydantic models (you'll see more about that later).

There are many other objects and models that will be automatically converted to JSON (including ORMs, etc.). Try using your favorite one, it's highly probable that it's already supported.

### Step 6: deploy it { #step-6-deploy-it }

Deploy your app to **[FastAPI Cloud](https://fastapicloud.com)** with a single command: `fastapi deploy`. 🎉

#### About FastAPI Cloud { #about-fastapi-cloud }

**[FastAPI Cloud](https://fastapicloud.com)** is built by the author and team behind **FastAPI**.

It simplifies the process of **building**, **deploying** and **accessing** an API with minimal effort.

It brings the same **developer experience** of building apps with FastAPI to **deploying** them to the cloud. 🎉

FastAPI Cloud is the main sponsor and funding provider for *FastAPI and friends* open source projects. ✨

#### Deploy to other cloud providers { #deploy-to-other-cloud-providers }

FastAPI is open source and based on standards. You can deploy a FastAPI app to any cloud provider you choose.

Follow your cloud provider's guides to deploy FastAPI applications. 🤓

## Recap { #recap }

* Import `FastAPI`.
* Create an `app` instance.
* Write a **path operation decorator** using decorators like `@app.get("/")`.
* Define a **path operation function**; for example, `def root(): ...`.
* Run the development server with the command `fastapi dev`.
* Optional: deploy your app with `fastapi deploy`.

