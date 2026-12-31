# Request Forms and Files

Learning index: [Tutorial - User Guide 23-request-forms-and-files](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/request-forms-and-files/ (MIT license)

## Goals for this section

- Be able to use `File` and `Form` in the same endpoint to receive files and form fields
- Know that files and form fields are uploaded as `multipart/form-data`
- Know that you cannot also declare request body fields that receive JSON
- Be able to distinguish the two file declarations, `bytes` and `UploadFile`

FastAPI supports using `File` and `Form` together to define files and form fields.

> **Note**
>
>
> To receive uploaded files and/or form data, first install [`python-multipart`](https://github.com/Kludex/python-multipart).
>
> Add it to your project:
>
> ```console
> $ uv add python-multipart
> ```
>

## Import `File` and `Form` { #import-file-and-form }

```python
from typing import Annotated

from fastapi import FastAPI, File, Form, UploadFile

app = FastAPI()

@app.post("/files/")
async def create_file(
    file: Annotated[bytes, File()],
    fileb: Annotated[UploadFile, File()],
    token: Annotated[str, Form()],
):
    return {
        "file_size": len(file),
        "token": token,
        "fileb_content_type": fileb.content_type,
    }
```

## Define `File` and `Form` parameters { #define-file-and-form-parameters }

Create file and form parameters the same way as `Body` and `Query`:

```python
from typing import Annotated

from fastapi import FastAPI, File, Form, UploadFile

app = FastAPI()

@app.post("/files/")
async def create_file(
    file: Annotated[bytes, File()],
    fileb: Annotated[UploadFile, File()],
    token: Annotated[str, Form()],
):
    return {
        "file_size": len(file),
        "token": token,
        "fileb_content_type": fileb.content_type,
    }
```

The files and form fields will be uploaded as form data and you will receive both the files and the form fields.

And you can declare some of the files as `bytes` and some as `UploadFile`.

> **Warning**
>
>
> You can declare multiple `File` and `Form` parameters in a *path operation*, but you can't also declare `Body` fields that you expect to receive as JSON, as the body of the request will be encoded using `multipart/form-data` instead of `application/json`.
>
> This is not a limitation of **FastAPI**, it's part of the HTTP protocol.
>

## Recap { #recap }

Use `File` and `Form` together when you need to receive data and files in the same request.

## Summary

In one sentence: **form + files in the same request go as multipart, and regular fields must be declared with Form()**. Don't mix in a JSON body, and don't put credentials in form fields.
