# Frontend Integration: Mounting the Build Output into FastAPI

Learning index: [Tutorial - User Guide 47-frontend](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/frontend/ (MIT license)

## Goals for This Section

- Be able to use `app.frontend()` or `router.frontend()` to mount a frontend build output directory, with API routes matched first.
- Be able to choose a `fallback` mode: `index.html` handles SPA client-side routing, `404.html` is a custom not-found page, `auto` decides automatically, and `None` disables it.
- Know that the fallback only applies to `GET`/`HEAD` browser navigations that accept HTML, and missing static assets still return `404`.
- Know that `check_dir` only warns when the directory is missing in a development environment, and errors directly in other environments.
- Know that it only serves static build output, does no server-side rendering, and that middleware and dependencies also apply to frontend responses.

You can use `app.frontend()` (or `router.frontend()`) to serve a static frontend application.

This is useful for frontend tools that generate static files, such as React with Vite, TanStack Router, Astro, Vue, Svelte, Angular, Solid, etc.

When using these tools, there is usually a step to build the frontend, with a command like:

```bash
npm run build
```
It generates a directory like `./dist/` containing your frontend files.

You can use `app.frontend()` to serve that directory following the conventions these frontend frameworks need.

**FastAPI** checks the *path operations* first. Only when no regular route matches does it check the frontend files, so your API won't be affected.

## Serve a Frontend { #serve-a-frontend }

After building the frontend, for example with `npm run build`, put the generated files in a directory, for example `dist`.

Your project structure might look like this:

```text
.
├── pyproject.toml
├── app
│   ├── __init__.py
│   └── main.py
└── dist
    ├── index.html
    └── assets
        └── app.js
```
Then use `app.frontend()` to serve it:

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist")
```
This way, a request to `/assets/app.js` can serve `dist/assets/app.js`.

If you also have a **FastAPI** *path operation*, the *path operation* takes precedence.

## Client-Side Routing { #client-side-routing }

Many frontend applications, including **single-page applications** (SPAs), use client-side routing. A path like `/dashboard/settings` might not be a real file, but is handled by the framework.

So, if that URL is visited directly (instead of through in-app navigation), the backend should serve the frontend application from `index.html`, so the frontend framework can handle the client-side routing.

For this, use `fallback="index.html"`:

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist", fallback="index.html")
```
**FastAPI** only uses this fallback for `GET` and `HEAD` requests that explicitly accept HTML with `Accept: text/html` or `Accept: application/xhtml+xml`, as browser navigation requests usually do. Missing JavaScript, CSS, image, and similar files still return `404`.

For requests with other methods, such as `POST` or `PUT`, if the path only matches the frontend fallback, it also returns `404`. Regular **FastAPI** *path operations* still have higher priority than frontend routes.

> **Tip: Tip**
>
>
> By default, the value of `fallback` is `fallback="auto"`. In most cases, you don't need to specify `fallback`. See below for details.
>

This is exactly the behavior many frontend applications with client-side routing need, such as React with TanStack Router, Vue, Angular, SvelteKit, or Solid.

## Custom 404 Page { #custom-404-page }

You can also serve a static `404.html` page for missing frontend paths:

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist", fallback="404.html")
```
The response keeps the `404` status code.

In this case, **FastAPI** does not serve `index.html` for missing frontend paths, but returns the `404.html` file.

> **Tip: Tip**
>
>
> By default, the value of `fallback` is `fallback="auto"`. This way, if a `404.html` file is found, it is automatically used as the fallback.
>
> So, normally you can omit the `fallback` parameter.
>

This is useful for frontend tools that generate a static HTML file for each page, such as Astro.

## Fallback Auto { #fallback-auto }

By default, `app.frontend()` uses `fallback="auto"`.

If a `404.html` file exists in the frontend directory, missing frontend paths serve that file with status code `404`.

Otherwise, if an `index.html` file exists, missing browser navigation paths serve `index.html`, which is exactly the behavior many frontend applications with client-side routing expect.

So, in most cases, you can use `app.frontend("/", directory="dist")` without specifying the `fallback` parameter.

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist")
```
## Disable Fallback { #disable-fallback }

If you don't want to serve a fallback file for missing frontend paths, use `fallback=None`:

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist", fallback=None)
```
This way, missing frontend paths return a regular `404`.

## Check Directory { #check-directory }

By default, `app.frontend()` uses `check_dir="auto"`.

When the `FASTAPI_ENV` environment variable is set to `development`, if the frontend build output directory is missing, **FastAPI** only shows a warning. If it is not set yet, the [`fastapi dev` command](https://github.com/fastapi/fastapi-cli#fastapi-dev) sets this environment variable for you. This way you can start the backend during development before building or starting the frontend.

In any other environment, **FastAPI** raises an error when creating the app. This helps catch configuration errors early, before deploying an application missing its frontend files.

You can also set `check_dir=True` to always check the directory when creating the app.

If your frontend files will be created later, for example by a separate build step after the app object is created, set `check_dir=False`:

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist", check_dir=False)
```
With `check_dir=False`, **FastAPI** does not check the directory when the app is created. If the configured directory is still missing when handling a request, **FastAPI** raises an error at that point.

## Use It with `APIRouter` { #use-it-with-apirouter }

You can also add frontend files to an `APIRouter` and include it with a prefix:

```python
from fastapi import APIRouter, FastAPI

app = FastAPI()
router = APIRouter()

router.frontend("/", directory="dist", fallback="index.html")
app.include_router(router, prefix="/app")
```
In this example, the frontend paths will be served under `/app`.

Any regular *path operations* in the application still take precedence, including path operations in other routers.

## Dependencies and Middleware { #dependencies-and-middleware }

Frontend responses run inside the regular **FastAPI** application, so HTTP middleware applies to them.

Dependencies from the app, `APIRouter`, and `include_router()` also apply to frontend responses. This can be used to protect the frontend with cookie authentication or similar.

Dependencies can also modify response headers and add background tasks, just like with regular *path operations*.

## Static Build Output Only { #static-build-output-only }

`app.frontend()` serves the files your frontend build has already generated.

It does not run server-side rendering. It is suited to frontend frameworks that generate static files, not to frameworks that need to render dynamically on the server for each request.

## Summary

In one sentence: **`app.frontend` mounts the build output into FastAPI**. The fallback handles SPA routing; `index` is not cached, and hashed assets get long caching.
