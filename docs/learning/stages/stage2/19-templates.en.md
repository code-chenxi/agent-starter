# Templates

Learning index: [Advanced User Guide 19-templates](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/templates/ (MIT License)

## Goals for this section

- Be able to render templates with `Jinja2Templates` and `TemplateResponse`
- Know that the path operation must declare a `Request` parameter and pass a context dict
- Be able to use `url_for` in a template to generate links, and add `.path` to get only the path
- Be able to mount `StaticFiles` and reference static files in a template
- Know that `response_class=HTMLResponse` lets the docs know the response is HTML

---
render_macros: false
---

# Templates { #templates }

You can use any template engine you want with **FastAPI**.

A common choice is Jinja2, which is also the template engine used by Flask and other tools.

There are tools to configure it easily, and you can use it directly in your **FastAPI** application (provided by Starlette).

## Install Dependencies { #install-dependencies }

Add `jinja2` to your project:

<div class="termy">

```console
$ uv add jinja2

---> 100%
```

</div>

## Using `Jinja2Templates` { #using-jinja2templates }

* Import `Jinja2Templates`.
* Create a reusable `templates` object.
* Declare a `Request` parameter in the *path operation* that returns the template.
* Use the `templates` you created to render and return a `TemplateResponse`, passing the template's name, the request object, and a "context" dict containing key-value pairs (for the Jinja2 template).

```python
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

@app.get("/items/{id}", response_class=HTMLResponse)
async def read_item(request: Request, id: str):
    return templates.TemplateResponse(
        request=request, name="item.html", context={"id": id}
    )
```

> **Note: Note**
>
>
> Before FastAPI 0.108.0 and Starlette 0.29.0, `name` was the first parameter.
>
> And, in older versions before that, the `request` object was passed as part of the key-value pairs in the Jinja2 context.

> **Tip: Tip**
>
>
> By declaring `response_class=HTMLResponse`, the documentation UI will know the response will be HTML.

> **Note: Technical Details**
>
>
> You can also use `from starlette.templating import Jinja2Templates`.
>
> **FastAPI** provides the same `starlette.templating` as `fastapi.templating`, just for the convenience of developers. But most of the available responses come directly from Starlette. The same goes for `Request` and `StaticFiles`.

## Writing Templates { #writing-templates }

Then you can write a template in `templates/item.html`, for example:

```jinja hl_lines="7"
{!../../docs_src/templates/templates/item.html!}
```

### Template Context Values { #template-context-values }

In the HTML containing a statement like:

```jinja
Item ID: {{ id }}
```

...it will display the `id` taken from the "context" `dict` you passed in:

```Python
{"id": id}
```

For example, when the ID is `42`, it will render as:

```html
Item ID: 42
```

### Template `url_for` Arguments { #template-url-for-arguments }

You can also use `url_for()` inside the template, with the same arguments as the *path operation function*.

So, this part:

```jinja
<a href="{{ url_for('read_item', id=id) }}">
```

...will generate a link pointing to the same URL handled by the *path operation function* `read_item(id=id)`.

`url_for()` returns an absolute URL including the scheme and host, based on the current request.

For example, if your application is deployed at `https://example.com`, when the ID is `42`, it will render as:

```html
<a href="https://example.com/items/42">
```

### URL Paths in Templates { #url-paths-in-templates }

For links to the same site, you can use the `.path` attribute to get only the URL path, for example, in `templates/item_path.html`:

```jinja hl_lines="4 7"
{!../../docs_src/templates/templates/item_path.html!}
```

Pass the template name to `TemplateResponse`:

```python
@app.get("/items/{id}", response_class=HTMLResponse)
async def read_item(request: Request, id: str):
    return templates.TemplateResponse(
        request=request, name="item_path.html", context={"id": id}
    )
```
Using the same example, the item link will render as:

```html
<a href="/items/42">
```

The leading `/` means the path is relative to the current site's root path.

The `.path` attribute doesn't include the scheme, host, query parameters, or fragment. For links to other hosts, use the full URL.

> **Tip: Tip**
>
>
> If your application is behind a proxy, configure the forwarded headers and `root_path` as described in [Behind a Proxy](https://fastapi.tiangolo.com/advanced/behind-a-proxy/).

## Templates and Static Files { #templates-and-static-files }

You can also use `url_for()` inside a template, for example together with the `StaticFiles` you mounted with `name="static"`.

```jinja hl_lines="4"
{!../../docs_src/templates/templates/item.html!}
```

In this example, it will link to the CSS file in `static/styles.css` through:

```CSS hl_lines="4"
{!../../docs_src/templates/static/styles.css!}
```

And because you used `StaticFiles`, that CSS file will be automatically served by your **FastAPI** application at the URL `/static/styles.css`.

## More Details { #more-details }

For more details, including how to test templates, check [Starlette's templates documentation](https://starlette.dev/templates/).
