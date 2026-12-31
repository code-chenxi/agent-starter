# Static Files: Mounting Images, CSS, and Upload Directories

Learning index: [Tutorial - User Guide 48-static-files](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/static-files/ (MIT license)

## Goals for This Section

- Be able to use `app.mount()` to mount `StaticFiles` at a given path to serve static files.
- Be able to explain that mounting adds an independent sub-application handling all sub-paths, and doesn't appear in the main app's OpenAPI docs.
- Know that parameters like `directory` and `name` can be adjusted to the application's needs.
- Know to use `app.frontend()` instead when hosting a frontend, and that it also uses `StaticFiles` underneath.

You can use `StaticFiles` to serve static files automatically from a directory.

> **Tip: Tip**
>
>
> If you need to host a frontend, use `app.frontend()` instead, you can read about it in [Frontend](https://fastapi.tiangolo.com/tutorial/frontend/).
>
> `app.frontend()` uses `StaticFiles` underneath, and provides a few extra advantages for frontends, such as handling client-side routing.
>

## Use `StaticFiles` { #use-staticfiles }

* Import `StaticFiles`.
* "Mount" a `StaticFiles()` instance at a specific path.

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
```
> **Note: Technical Details**
>
>
> You can also use `from starlette.staticfiles import StaticFiles`.
>
> **FastAPI** provides the same `starlette.staticfiles` as `fastapi.staticfiles` just as a convenience for you, the developer. But it comes directly from Starlette.
>

### What is "Mounting" { #what-is-mounting }

"Mounting" means adding a complete "independent" application at a specific path, that then takes care of handling all the sub-paths.

This is different from using an `APIRouter`, as a mounted application is completely independent. The OpenAPI and docs from your main application won't include anything from the mounted application, etc.

You can learn more in the [Advanced User Guide](https://fastapi.tiangolo.com/tutorial/.advanced/index/).

## Details { #details }

The first `"/static"` refers to the sub-path this "sub-application" will be "mounted" at. So, any path that starts with `"/static"` will be handled by it.

The `directory="static"` refers to the name of the directory that contains your static files.

The `name="static"` gives it a name that can be used internally by **FastAPI**.

All these parameters can be different from "`static`", adjust them with the needs and specific details of your application.

## More Info { #more-info }

For more details and options check [Starlette's static files documentation](https://starlette.dev/staticfiles/).

## Summary

In one sentence: **`StaticFiles` mounts a directory and serves files directly; `mount` is sub-application mounting**. Before exposing an upload directory, think through the security boundary — don't mount sensitive files.
