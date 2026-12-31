# Self-Host Custom Documentation UI Static Assets

Learning index: [How-To 07-custom-docs-ui-assets](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/how-to/custom-docs-ui-assets/ (MIT license)

## Goals for This Section

- Know that `/docs` and `/redoc` load JS/CSS from a CDN by default, and will show a blank page offline / on an intranet;
- Be able to switch the CDN, or download the static assets locally and self-host them with `StaticFiles`;
- Be able to turn off the automatic documentation routes, write your own documentation page routes, and specify the asset addresses.

The API documentation uses Swagger UI and ReDoc, each of which needs some JavaScript and CSS files.

By default, these files are served from a CDN (<dfn title="Content Delivery Network: a service, usually made up of multiple servers, used to serve static files such as JavaScript and CSS. It is often used to serve these files from a server closer to the client, improving performance.">CDN</dfn>).

But you can customize this: you can specify a particular CDN, or serve these files yourself.

## Custom CDN for JavaScript and CSS { #custom-cdn-for-javascript-and-css }

Suppose you want to use a different CDN (<dfn title="Content Delivery Network">CDN</dfn>), for example `https://unpkg.com/`.

This is useful if your country/region blocks certain URLs.

### Disable the Automatic Docs { #disable-the-automatic-docs }

The first step is to disable the automatic documentation, because by default it uses the default CDN.

To disable it, set its URLs to `None` when creating the `FastAPI` app:

```python
from fastapi import FastAPI
from fastapi.openapi.docs import (
    get_redoc_html,
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)

app = FastAPI(docs_url=None, redoc_url=None)


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js",
        swagger_css_url="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css",
    )


@app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
async def swagger_ui_redirect():
    return get_swagger_ui_oauth2_redirect_html()


@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=app.title + " - ReDoc",
        redoc_js_url="https://unpkg.com/redoc@2/bundles/redoc.standalone.js",
    )


@app.get("/users/{username}")
async def read_user(username: str):
    return {"message": f"Hello {username}"}
```

### Include the Custom Docs { #include-the-custom-docs }

Now you can create *path operations* for the custom documentation.

You can reuse FastAPI's internal functions to create the documentation HTML pages, passing in the required parameters:

* `openapi_url`: The URL from which the documentation HTML page fetches your API's OpenAPI schema. Here you can use the `app.openapi_url` attribute.
* `title`: Your API title.
* `oauth2_redirect_url`: Here you can use `app.swagger_ui_oauth2_redirect_url` to use the default value.
* `swagger_js_url`: The URL from which your Swagger UI documentation HTML fetches the **JavaScript** file. Here it is the custom CDN URL.
* `swagger_css_url`: The URL from which your Swagger UI documentation HTML fetches the **CSS** file. Here it is the custom CDN URL.

ReDoc is similar...

```python
from fastapi import FastAPI
from fastapi.openapi.docs import (
    get_redoc_html,
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)

app = FastAPI(docs_url=None, redoc_url=None)


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js",
        swagger_css_url="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css",
    )


@app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
async def swagger_ui_redirect():
    return get_swagger_ui_oauth2_redirect_html()


@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=app.title + " - ReDoc",
        redoc_js_url="https://unpkg.com/redoc@2/bundles/redoc.standalone.js",
    )


@app.get("/users/{username}")
async def read_user(username: str):
    return {"message": f"Hello {username}"}
```

> **Tip: Tip**
>
>
> The `swagger_ui_redirect` *path operation* is a helper for when you use OAuth2.
>
> If you integrate your API with an OAuth2 provider, you can complete authentication and return to the API documentation with the obtained credentials. Then interact with it using real OAuth2 authentication.
>
> Swagger UI handles this behind the scenes for you, but it needs this "redirect" helper path.

### Create a Path Operation for Testing { #create-a-path-operation-for-testing }

Now, to test that everything works, create a *path operation*:

```python
from fastapi import FastAPI
from fastapi.openapi.docs import (
    get_redoc_html,
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)

app = FastAPI(docs_url=None, redoc_url=None)


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js",
        swagger_css_url="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css",
    )


@app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
async def swagger_ui_redirect():
    return get_swagger_ui_oauth2_redirect_html()


@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=app.title + " - ReDoc",
        redoc_js_url="https://unpkg.com/redoc@2/bundles/redoc.standalone.js",
    )


@app.get("/users/{username}")
async def read_user(username: str):
    return {"message": f"Hello {username}"}
```

### Test It { #test-it }

Now you should be able to visit [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) and refresh the page, and the page will load these resources from the new CDN.

## Self-Hosting JavaScript and CSS for Docs { #self-hosting-javascript-and-css-for-docs }

If you need the application to still work offline, without internet access, or only on a local network, self-hosting the JavaScript and CSS is useful.

Here you will see how to serve these files yourself in the same FastAPI application and configure the documentation to use them.

### Project File Structure { #project-file-structure }

Suppose your project file structure is as follows:

```
.
├── app
│   ├── __init__.py
│   ├── main.py
```

Now create a directory to hold these static files.

Your new file structure might look like this:

```
.
├── app
│   ├── __init__.py
│   ├── main.py
└── static/
```

### Download the Files { #download-the-files }

Download the static files needed by the documentation and put them in the `static/` directory.

You can usually right-click each link and choose an option like "Save link as...".

Swagger UI uses the following files:

* [`swagger-ui-bundle.js`](https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js)
* [`swagger-ui.css`](https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css)

And ReDoc uses the following file:

* [`redoc.standalone.js`](https://cdn.jsdelivr.net/npm/redoc@2/bundles/redoc.standalone.js)

Afterwards, your file structure might look like this:

```
.
├── app
│   ├── __init__.py
│   ├── main.py
└── static
    ├── redoc.standalone.js
    ├── swagger-ui-bundle.js
    └── swagger-ui.css
```

### Serve the Static Files { #serve-the-static-files }

* Import `StaticFiles`.
* "Mount" a `StaticFiles()` instance on a specific path.

```python
from fastapi import FastAPI
from fastapi.openapi.docs import (
    get_redoc_html,
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)
from fastapi.staticfiles import StaticFiles

app = FastAPI(docs_url=None, redoc_url=None)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
    )


@app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
async def swagger_ui_redirect():
    return get_swagger_ui_oauth2_redirect_html()


@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=app.title + " - ReDoc",
        redoc_js_url="/static/redoc.standalone.js",
    )


@app.get("/users/{username}")
async def read_user(username: str):
    return {"message": f"Hello {username}"}
```

### Test the Static Files { #test-the-static-files }

Start your application and visit [http://127.0.0.1:8000/static/redoc.standalone.js](http://127.0.0.1:8000/static/redoc.standalone.js).

You should see a very long **ReDoc** JavaScript file.

It might start with something like:

```JavaScript
/*! For license information please see redoc.standalone.js.LICENSE.txt */
!function(e,t){"object"==typeof exports&&"object"==typeof module?module.exports=t(require("null")):
...
```

This confirms that your application can serve static files, and that you have put the static files needed by the documentation in the right place.

Now we can configure the application so that the documentation uses these static files.

### Disable the Automatic Docs for Static Files { #disable-the-automatic-docs-for-static-files }

As with *using a custom CDN*, the first step is to disable the automatic documentation, because by default it uses a CDN.

To disable it, set its URLs to `None` when creating the `FastAPI` app:

```python
from fastapi import FastAPI
from fastapi.openapi.docs import (
    get_redoc_html,
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)
from fastapi.staticfiles import StaticFiles

app = FastAPI(docs_url=None, redoc_url=None)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
    )


@app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
async def swagger_ui_redirect():
    return get_swagger_ui_oauth2_redirect_html()


@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=app.title + " - ReDoc",
        redoc_js_url="/static/redoc.standalone.js",
    )


@app.get("/users/{username}")
async def read_user(username: str):
    return {"message": f"Hello {username}"}
```

### Include the Custom Docs for Static Files { #include-the-custom-docs-for-static-files }

Similarly, now you can create *path operations* for the custom documentation.

You can again reuse FastAPI's internal functions to create the documentation HTML pages, passing in the required parameters:

* `openapi_url`: The URL from which the documentation HTML page fetches your API's OpenAPI schema. Here you can use the `app.openapi_url` attribute.
* `title`: Your API title.
* `oauth2_redirect_url`: Here you can use `app.swagger_ui_oauth2_redirect_url` to use the default value.
* `swagger_js_url`: The URL from which your Swagger UI documentation HTML fetches the **JavaScript** file. **This is the one now served by your own application**.
* `swagger_css_url`: The URL from which your Swagger UI documentation HTML fetches the **CSS** file. **This is the one now served by your own application**.

ReDoc is similar...

```python
from fastapi import FastAPI
from fastapi.openapi.docs import (
    get_redoc_html,
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)
from fastapi.staticfiles import StaticFiles

app = FastAPI(docs_url=None, redoc_url=None)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
    )


@app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
async def swagger_ui_redirect():
    return get_swagger_ui_oauth2_redirect_html()


@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=app.title + " - ReDoc",
        redoc_js_url="/static/redoc.standalone.js",
    )


@app.get("/users/{username}")
async def read_user(username: str):
    return {"message": f"Hello {username}"}
```

> **Tip: Tip**
>
>
> The `swagger_ui_redirect` *path operation* is a helper for when you use OAuth2.
>
> If you integrate your API with an OAuth2 provider, you can complete authentication and return to the API documentation with the obtained credentials. Then interact with it using real OAuth2 authentication.
>
> Swagger UI handles this behind the scenes for you, but it needs this "redirect" helper path.

### Create a Path Operation for Testing Static Files { #create-a-path-operation-for-testing-static-files }

Now, to test that everything works, create a *path operation*:

```python
from fastapi import FastAPI
from fastapi.openapi.docs import (
    get_redoc_html,
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)
from fastapi.staticfiles import StaticFiles

app = FastAPI(docs_url=None, redoc_url=None)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
    )


@app.get(app.swagger_ui_oauth2_redirect_url, include_in_schema=False)
async def swagger_ui_redirect():
    return get_swagger_ui_oauth2_redirect_html()


@app.get("/redoc", include_in_schema=False)
async def redoc_html():
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=app.title + " - ReDoc",
        redoc_js_url="/static/redoc.standalone.js",
    )


@app.get("/users/{username}")
async def read_user(username: str):
    return {"message": f"Hello {username}"}
```

### Test the Static Files UI { #test-the-static-files-ui }

Now you can disconnect WiFi, visit [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs), and refresh the page.

Even without internet, you can see the API documentation and interact with it.
