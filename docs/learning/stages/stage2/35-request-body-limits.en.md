# Request Body Size Limits

Learning index: [Advanced User Guide 35-request-body-limits](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/request-body-limits/ (MIT License)

## Objectives for This Section

- Be able to set max_body_size separately for the app, routers, and individual path operations
- Know that exceeding the limit returns 413 and that chunked sending also counts bytes
- Know that the limit counts the entire request body, excluding the URL and headers
- Be able to use form_limits to limit the number of form fields, number of files, and size of a single field
- Know that when middleware reads the request body first, it is subject to the app-level limit

Suppose your app receives small JSON requests, but you also want to allow users to upload larger files.

When creating the `FastAPI` app, you can set `max_body_size` in bytes. Then, you can set different limits for an `APIRouter` or an individual *path operation*.

```python
from fastapi import APIRouter, FastAPI, UploadFile

app = FastAPI(max_body_size=1 * 1024 * 1024)
uploads = APIRouter(prefix="/uploads", max_body_size=100 * 1024 * 1024)

@app.post("/items")
def create_item(item: dict):
    return item

@uploads.post("/")
def upload(file: UploadFile):
    return {"filename": file.filename, "size": file.size}

@uploads.post("/small", max_body_size=10 * 1024 * 1024)
def small_upload(file: UploadFile):
    return {"filename": file.filename, "size": file.size}

app.include_router(uploads)
```
* `POST /items` uses the app's limit, i.e. 1 MiB (`1024 * 1024` bytes).
* `POST /uploads/` uses the router's limit, i.e. 100 MiB.
* `POST /uploads/small` has its own limit, i.e. 10 MiB.

## What Counts Toward the Limit? { #what-counts-toward-the-limit }

The limit applies to the **entire request body**. If you upload two files in the same request, both files, all form fields, and the bytes used to encode the multipart form all count toward the same limit. The URL and headers are not part of the request body.

Even if the client sends the request body in chunks without a `Content-Length` header, **FastAPI** counts the bytes read. If the limit is exceeded while reading, FastAPI stops reading and, if it has not yet started sending a response, returns an HTTP **413 Content Too Large** response.

If your *path operation* reads the request body itself, it may start running before FastAPI knows the total size. For example, if you stream an upload to a temporary file, only publish that file after reading is complete.

When using [`UploadFile`](https://fastapi.tiangolo.com/tutorial/request-files/#file-parameters-with-uploadfile), a file may be spooled from memory to disk as it grows. Its contents still count toward the same limit.

## Set a Default for a Router { #set-a-default-for-a-router }

You can also pass `max_body_size` to `include_router()`. The included router will use that default unless it declares its own limit. A *path operation* can always declare a smaller or larger independent limit.

If you keep `max_body_size` at the default `None`, it inherits the limit of its router or app. Mounted apps inherit the parent app's limit in the same way. If you don't set a limit anywhere, FastAPI won't limit the request body size. Use a positive integer to specify bytes, or use `0` to allow only an empty request body.

> **Note: Middleware That Reads the Request Body**
>
>
> If middleware reads the request body before FastAPI selects a *path operation*, that read is subject to the app-level limit. In the example above, middleware calling `await request.body()` would reject a 2 MiB upload before it reaches the router that allows 100 MiB.
>
> If middleware passes the request to a mounted app, that app's limit also applies to bytes already read.
>
> If your middleware needs to read these uploads, set the app's limit large enough and set limits separately for *path operations* that need a smaller limit.

## Set Limits for Form Fields and Files { #set-limits-for-form-fields-and-files }

You can set limits for form fields and files in the `form_limits` configuration.

Each setting is inherited independently, so you can override only the limits you need on the app, a router, `include_router()`, or an individual *path operation*.

```python
from typing import Annotated

from fastapi import FastAPI, Form

app = FastAPI(form_limits={"max_fields": 5})

@app.post("/notes")
async def create_note(text: Annotated[str, Form()]):
    return {"size": len(text)}

@app.post("/documents", form_limits={"max_part_size": 2 * 1024 * 1024})
async def create_document(text: Annotated[str, Form()]):
    return {"size": len(text)}
```
* `max_fields` sets the maximum number of text fields. The default is 1,000.
* `max_files` sets the maximum number of files in a multipart form. The default is 1,000.
* `max_part_size` sets the maximum size of each text field, in bytes. The default is 1 MiB. For URL-encoded forms, Starlette counts the encoded field name and value together.

When FastAPI parses a request for `Form`, `File`, or `UploadFile` parameters, it passes these settings to Starlette, including parameters in dependencies. Exceeding a parser limit returns HTTP 400. Use `max_body_size` to limit the entire request body, including uploaded file contents.

If you parse the form yourself, pass the limits on the first call to `request.form()`. Starlette caches the parsed form on that request.
