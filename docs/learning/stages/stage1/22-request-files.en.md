# Request Files

Learning index: [Tutorial - User Guide 22-request-files](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/request-files/ (MIT license)

## Goals for this section

- Be able to distinguish the two ways of receiving files, `UploadFile` and `bytes`, and choose correctly.
- Be able to write single-file, multiple-file, and optional-file endpoints, with the client sending them correctly.
- Know that the filename and content_type are not trustworthy, and that size limits are up to you.

You can define files to be uploaded by the client using `File`.

> **Note**
>
>
> To receive uploaded files, first install [`python-multipart`](https://github.com/Kludex/python-multipart).
>
> Add it to your project:
>
> ```console
> $ uv add python-multipart
> ```
>
> This is because uploaded files are sent as "form data".
>

## Import `File` { #import-file }

Import `File` and `UploadFile` from `fastapi`:

```python
from typing import Annotated

from fastapi import FastAPI, File, UploadFile

app = FastAPI()

@app.post("/files/")
async def create_file(file: Annotated[bytes, File()]):
    return {"file_size": len(file)}

@app.post("/uploadfile/")
async def create_upload_file(file: UploadFile):
    return {"filename": file.filename}
```

## Define `File` parameters { #define-file-parameters }

Create file parameters the same way as for `Body` or `Form`:

```python
from typing import Annotated

from fastapi import FastAPI, File, UploadFile

app = FastAPI()

@app.post("/files/")
async def create_file(file: Annotated[bytes, File()]):
    return {"file_size": len(file)}

@app.post("/uploadfile/")
async def create_upload_file(file: UploadFile):
    return {"filename": file.filename}
```

> **Note**
>
>
> `File` is a class that inherits directly from `Form`.
>
> But remember that when you import `Query`, `Path`, `File` and others from `fastapi`, those are actually functions that return special classes.
>

> **Tip**
>
>
> To declare file bodies, you need to use `File`, otherwise the parameters would be interpreted as query parameters or body (JSON) parameters.
>

The files will be uploaded as "form data".

If you declare the type of your *path operation function* parameter as `bytes`, **FastAPI** will read the file for you and you will receive the contents as `bytes`.

Keep in mind that this means that the whole contents will be stored in memory. This will work well for small files.

But there are several cases in which you might benefit from using `UploadFile`.

## File parameters with `UploadFile` { #file-parameters-with-uploadfile }

Declare the type of the file parameter as `UploadFile`:

```python
from typing import Annotated

from fastapi import FastAPI, File, UploadFile

app = FastAPI()

@app.post("/files/")
async def create_file(file: Annotated[bytes, File()]):
    return {"file_size": len(file)}

@app.post("/uploadfile/")
async def create_upload_file(file: UploadFile):
    return {"filename": file.filename}
```

Using `UploadFile` has several advantages over `bytes`:

* You don't have to use `File()` in the default value of the parameter.
* It uses a "spooled" file:
    * A file stored in memory up to a maximum size limit, and after passing this limit it will be stored in disk.
* This means that it will work well for big files like images, videos, large binaries, etc. without consuming all the memory.
* You can get metadata from the uploaded file.
* It has a [file-like](https://docs.python.org/3/glossary.html#term-file-like-object) `async` interface.
* It exposes an actual Python [`SpooledTemporaryFile`](https://docs.python.org/3/library/tempfile.html#tempfile.SpooledTemporaryFile) object that you can pass directly to other libraries that expect a "file-like" object.

### `UploadFile` { #uploadfile }

`UploadFile` has the following attributes:

* `filename`: A `str` with the original file name that was uploaded (e.g. `myimage.jpg`).
* `content_type`: A `str` with the content type (MIME type / media type) (e.g. `image/jpeg`).
* `file`: A [`SpooledTemporaryFile`](https://docs.python.org/3/library/tempfile.html#tempfile.SpooledTemporaryFile) (a [file-like](https://docs.python.org/3/glossary.html#term-file-like-object) object). This is the actual Python file that you can pass directly to other functions or libraries that expect a "file-like" object.

`UploadFile` has the following `async` methods. They all call the corresponding file methods underneath (using the internal `SpooledTemporaryFile`).

* `write(data)`: Writes `data` (`str` or `bytes`) to the file.
* `read(size)`: Reads `size` (`int`) bytes/characters of the file.
* `seek(offset)`: Goes to the byte position `offset` (`int`) in the file.
    * E.g., `await myfile.seek(0)` would go to the start of the file.
    * This is especially useful if you run `await myfile.read()` once and then need to read the contents again.
* `close()`: Closes the file.

As all these methods are `async` methods, you need to "await" them.

For example, inside of an `async` *path operation function* you could get the contents with:

```Python
contents = await myfile.read()
```

If you are inside of a normal `def` *path operation function*, you can access `UploadFile.file` directly, for example:

```Python
contents = myfile.file.read()
```

> **Note: `async` Technical Details**
>
>
> When you use the `async` methods, **FastAPI** will run the corresponding file methods in a thread pool and await them.
>

> **Note: Starlette Technical Details**
>
>
> **FastAPI**'s `UploadFile` inherits directly from **Starlette**'s `UploadFile`, but adds some necessary parts to make it compatible with **Pydantic** and the other parts of FastAPI.
>

## What is "form data" { #what-is-form-data }

The way HTML forms (`<form></form>`) send the data to the server normally uses a "special" encoding for that data, it's different from JSON.

**FastAPI** will make sure to read that data from the right place instead of JSON.

> **Note: Technical Details**
>
>
> Data from forms is normally encoded using the "media type" `application/x-www-form-urlencoded` when it doesn't include files.
>
> But when the form includes files, it is encoded as `multipart/form-data`. If you use `File`, **FastAPI** will know to get the files from the correct part of the body.
>
> If you want to read more about these encodings and form fields, head to the [<abbr title="Mozilla Developer Network">MDN</abbr> web docs for `POST`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/POST).
>

> **Warning**
>
>
> You can declare multiple `File` and `Form` parameters in a *path operation*, but you can't also declare `Body` fields that you expect to receive as JSON, as the body of the request will be encoded using `multipart/form-data` instead of `application/json`.
>
> This is not a limitation of **FastAPI**, it's part of the HTTP protocol.
>

## Optional file upload { #optional-file-upload }

You can make a file optional by using standard type annotations and setting a default value of `None`:

```python
from typing import Annotated

from fastapi import FastAPI, File, UploadFile

app = FastAPI()

@app.post("/files/")
async def create_file(file: Annotated[bytes | None, File()] = None):
    if not file:
        return {"message": "No file sent"}
    else:
        return {"file_size": len(file)}

@app.post("/uploadfile/")
async def create_upload_file(file: UploadFile | None = None):
    if not file:
        return {"message": "No upload file sent"}
    else:
        return {"filename": file.filename}
```

## `UploadFile` with additional metadata { #uploadfile-with-additional-metadata }

You can also use `File()` together with `UploadFile`, for example, to set additional metadata:

```python
from typing import Annotated

from fastapi import FastAPI, File, UploadFile

app = FastAPI()

@app.post("/files/")
async def create_file(file: Annotated[bytes, File(description="A file read as bytes")]):
    return {"file_size": len(file)}

@app.post("/uploadfile/")
async def create_upload_file(
    file: Annotated[UploadFile, File(description="A file read as UploadFile")],
):
    return {"filename": file.filename}
```

## Multiple file uploads { #multiple-file-uploads }

It is possible to upload multiple files at the same time.

They will be associated with the same "form field" sent using "form data".

To declare that, use a list of `bytes` or `UploadFile`:

```python
from typing import Annotated

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse

app = FastAPI()

@app.post("/files/")
async def create_files(files: Annotated[list[bytes], File()]):
    return {"file_sizes": [len(file) for file in files]}

@app.post("/uploadfiles/")
async def create_upload_files(files: list[UploadFile]):
    return {"filenames": [file.filename for file in files]}

@app.get("/")
async def main():
    content = """

<form action="/files/" enctype="multipart/form-data" method="post">
<input name="files" type="file" multiple>
<input type="submit">
</form>
<form action="/uploadfiles/" enctype="multipart/form-data" method="post">
<input name="files" type="file" multiple>
<input type="submit">
</form>

    """
    return HTMLResponse(content=content)
```

you will receive a `list` of `bytes` or `UploadFile`s.

> **Note: Technical Details**
>
>
> You could also use `from starlette.responses import HTMLResponse`.
>
> `fastapi.responses` is the same as `starlette.responses` just to give you, the developer, convenience. Actually, most of the responses in **FastAPI** come directly from Starlette.
>

### Multiple file uploads with additional metadata { #multiple-file-uploads-with-additional-metadata }

And the same way as before, you can set additional parameters for `File()`, even with `UploadFile`:

```python
from typing import Annotated

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse

app = FastAPI()

@app.post("/files/")
async def create_files(
    files: Annotated[list[bytes], File(description="Multiple files as bytes")],
):
    return {"file_sizes": [len(file) for file in files]}

@app.post("/uploadfiles/")
async def create_upload_files(
    files: Annotated[
        list[UploadFile], File(description="Multiple files as UploadFile")
    ],
):
    return {"filenames": [file.filename for file in files]}

@app.get("/")
async def main():
    content = """

<form action="/files/" enctype="multipart/form-data" method="post">
<input name="files" type="file" multiple>
<input type="submit">
</form>
<form action="/uploadfiles/" enctype="multipart/form-data" method="post">
<input name="files" type="file" multiple>
<input type="submit">
</form>

    """
    return HTMLResponse(content=content)
```

## Recap { #recap }

Use `File`, `bytes`, and `UploadFile` to declare files uploaded in the request, sent as form data.

## Summary

In one sentence: **use UploadFile by default for file uploads; bytes is only suitable for small files**. The framework doesn't enforce size or type limits — you must validate them yourself.
