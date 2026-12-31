# WSGI Compatibility

Learning index: [Advanced User Guide 30-wsgi](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/wsgi/ (MIT License)

## Objectives for This Section

- Be able to wrap a WSGI app such as Flask with WSGIMiddleware
- Be able to mount the wrapped app under a sub-path
- Know that you need to install a2wsgi and that the old fastapi.middleware.wsgi is deprecated
- Be able to verify that sub-path requests go to the WSGI app and the rest to FastAPI

You can mount a WSGI application, as you saw in [Sub-Applications - Mounts](https://fastapi.tiangolo.com/advanced/sub-applications/) and [Behind a Proxy](https://fastapi.tiangolo.com/advanced/behind-a-proxy/).

To do this, you can use `WSGIMiddleware` to wrap your WSGI application, such as Flask, Django, etc.

## Using `WSGIMiddleware` { #using-wsgimiddleware }

> **Note: Note**
>
>
> This requires adding `a2wsgi` to your project, for example with `uv add a2wsgi`.

You need to import `WSGIMiddleware` from `a2wsgi`.

Then use that middleware to wrap the WSGI application (for example Flask).

After that, mount it under a path.

```python
from a2wsgi import WSGIMiddleware
from fastapi import FastAPI
from flask import Flask, request
from markupsafe import escape

flask_app = Flask(__name__)

@flask_app.route("/")
def flask_main():
    name = request.args.get("name", "World")
    return f"Hello, {escape(name)} from Flask!"

app = FastAPI()

@app.get("/v2")
def read_main():
    return {"message": "Hello World"}

app.mount("/v1", WSGIMiddleware(flask_app))
```

> **Note: Note**
>
>
> Previously it was recommended to use `WSGIMiddleware` from `fastapi.middleware.wsgi`, but it is now deprecated.
>
> It is recommended to use the `a2wsgi` package instead; the usage remains the same.
>
> Just make sure the `a2wsgi` package is installed and that `WSGIMiddleware` is correctly imported from `a2wsgi`.

## Check It { #check-it }

Now, all requests defined under the `/v1/` path will be handled by the Flask app.

The rest of the requests will be handled by **FastAPI**.

If you run it and visit [http://localhost:8000/v1/](http://localhost:8000/v1/), you will see the response returned by Flask:

```txt
Hello, World from Flask!
```

If you visit [http://localhost:8000/v2](http://localhost:8000/v2), you will see the response returned by FastAPI:

```JSON
{
    "message": "Hello World"
}
```
