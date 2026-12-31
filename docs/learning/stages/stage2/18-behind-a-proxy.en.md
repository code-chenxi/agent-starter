# Behind a Proxy

Learning index: [Advanced User Guide 18-behind-a-proxy](../../README.en.md) (check it off in the workbench)

Official link: https://fastapi.tiangolo.com/advanced/behind-a-proxy/ (MIT License)

## Goals for this section

- Know that forwarded headers are not trusted by default, and `--forwarded-allow-ips` is used to specify trusted IPs
- Be able to explain what `X-Forwarded-For`/`Proto`/`Host` each preserve
- Be able to use `--root-path` for the case where a proxy strips a path prefix
- Know that `root_path` generates an OpenAPI `server` and that this can be turned off
- Be able to use `servers` to declare additional staging and production addresses

In many cases, you will use a **proxy** like Traefik or Nginx in front of your FastAPI application.

These proxies can handle things like HTTPS certificates.

## Proxy Forwarded Headers { #proxy-forwarded-headers }

A **proxy** in front of your application usually temporarily sets some headers before forwarding the request to your **server**, to let the server know that the request was **forwarded** by the proxy, and to tell it the original (public) URL, including the domain name, whether HTTPS is used, etc.

The **server** started by `fastapi run` can parse these headers and then pass this information to your application.

But for security reasons, since the server doesn't know whether it is behind a trusted proxy, it doesn't parse these headers by default.

> **Note: Technical Details**
>
>
> These proxy-related headers include:
>
> * [X-Forwarded-For](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-For)
> * [X-Forwarded-Proto](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-Proto)
> * [X-Forwarded-Host](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/X-Forwarded-Host)

### Enable Proxy Forwarded Headers { #enable-proxy-forwarded-headers }

You can start the FastAPI CLI with the *CLI option* `--forwarded-allow-ips` and pass a list of IP addresses that should be trusted and allowed to have these forwarded headers read.

If you set `--forwarded-allow-ips="*"`, all source IPs will be trusted.

If your **server** is behind a trusted **proxy** and only the proxy will communicate with it, this will make it accept any IP of that **proxy**.

<div class="termy">

```console
$ uv run fastapi run --forwarded-allow-ips="*"
```

</div>

### Redirects with HTTPS { #redirects-with-https }

For example, suppose you define a *path operation* `/items/`:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/")
def read_items():
    return ["plumbus", "portal gun"]
```
If a client tries to access `/items`, by default it will be redirected to `/items/`.

But before setting the *CLI option* `--forwarded-allow-ips`, it might redirect to `http://localhost:8000/items/`.

Whereas your application might be hosted at `https://mysuperapp.com`, and the redirect should be `https://mysuperapp.com/items/`.

By setting `--proxy-headers`, FastAPI can now redirect to the correct location. 😎

```
https://mysuperapp.com/items/
```

> **Tip: Tip**
>
>
> If you want to learn more about HTTPS, check the guide: [About HTTPS](https://fastapi.tiangolo.com/deployment/https/).

### How Proxy Forwarded Headers Work { #how-proxy-forwarded-headers-work }

Below is a visual diagram showing how a **proxy** adds forwarded headers between the client and the **application server**:

```mermaid
sequenceDiagram
    participant Client
    participant Proxy as Proxy/Load Balancer
    participant Server as FastAPI Server

    Client->>Proxy: HTTPS Request<br/>Host: mysuperapp.com<br/>Path: /items

    Note over Proxy: Proxy adds forwarded headers

    Proxy->>Server: HTTP Request<br/>X-Forwarded-For: [client IP]<br/>X-Forwarded-Proto: https<br/>X-Forwarded-Host: mysuperapp.com<br/>Path: /items

    Note over Server: Server interprets headers<br/>(if --forwarded-allow-ips is set)

    Server->>Proxy: HTTP Response<br/>with correct HTTPS URLs

    Proxy->>Client: HTTPS Response
```

The **proxy** intercepts the original client request and adds special *forwarded* headers (`X-Forwarded-*`) before passing the request to the **application server**.

These headers preserve information from the original request that would otherwise be lost:

* **X-Forwarded-For**: the original client's IP address
* **X-Forwarded-Proto**: the original protocol (`https`)
* **X-Forwarded-Host**: the original host (`mysuperapp.com`)

When the **FastAPI CLI** is configured with `--forwarded-allow-ips`, it trusts and uses these headers, for example to generate the correct URL in redirects.

## Proxy with a Stripped Path Prefix { #proxy-with-a-stripped-path-prefix }

You might have a proxy that adds a path prefix for your application.

In these cases, you can use `fastapi run --root-path` to configure the server.

`root_path` is a mechanism provided by the ASGI specification (which FastAPI is based on, built through Starlette).

`root_path` is used to handle these specific cases.

It is also used internally when mounting sub-applications.

A "proxy with a stripped path prefix" here means: you can declare a path `/app` in your code, and then add a layer on top (the proxy) that puts your **FastAPI** application under a path like `/api/v1`.

In this case, the original path `/app` will actually be served at `/api/v1/app`.

Even though all your code assumes there is only `/app`.

```python
from fastapi import FastAPI, Request

app = FastAPI()

@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}
```
The proxy will **"strip"** this **path prefix** on the fly before passing the request to the server, making your application think it is being served at `/app`, so you don't need to update all your code to include the `/api/v1` prefix.

Up to this point, everything will work as usual.

But when you open the integrated documentation interface (the frontend), it will expect to get the OpenAPI schema at `/openapi.json`, not at `/api/v1/openapi.json`.

So the frontend (running in the browser) will try to access `/openapi.json`, but won't be able to get the OpenAPI schema.

Because our application uses a proxy with the path prefix `/api/v1`, the frontend needs to get the OpenAPI schema from `/api/v1/openapi.json`.

```mermaid
graph LR

browser("Browser")
proxy["Proxy on http://0.0.0.0:9999/api/v1/app"]
server["Server on http://127.0.0.1:8000/app"]

browser --> proxy
proxy --> server
```

> **Tip: Tip**
>
>
> The IP `0.0.0.0` usually means the program listens on all available IPs on that machine/server.

The documentation interface also needs the OpenAPI schema to declare that the API's `server` is at `/api/v1` (behind the proxy). For example:

```JSON hl_lines="4-8"
{
    "openapi": "3.1.0",
    // More content here
    "servers": [
        {
            "url": "/api/v1"
        }
    ],
    "paths": {
            // More content here
    }
}
```

In this example, "Proxy" could be something like **Traefik**. And `fastapi run` starts the server running your FastAPI application.

### Providing the `root_path` { #providing-the-root-path }

For this, you can use the command line option `--root-path` as follows:

<div class="termy">

```console
$ uv run fastapi run main.py --forwarded-allow-ips="*" --root-path /api/v1
```

</div>

> **Note: Technical Details**
>
>
> The ASGI specification defines `root_path` for this use case.
>
> The command line option `--root-path` provides that `root_path`.

### Checking the Current `root_path` { #checking-the-current-root-path }

You can get the current `root_path` your application uses for each request; it is part of the `scope` dict (part of the ASGI specification).

Here we include it in the response message just for demonstration.

```python
from fastapi import FastAPI, Request

app = FastAPI()

@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}
```
Then, if you start the server like this:

<div class="termy">

```console
$ uv run fastapi run main.py --forwarded-allow-ips="*" --root-path /api/v1
```

</div>

The response will be similar to:

```JSON
{
    "message": "Hello World",
    "root_path": "/api/v1"
}
```

> **Warning: Deprecated `root_path` parameter**
>
>
> In FastAPI 0.145.0 and earlier, `root_path` could also be configured in `FastAPI()`. This parameter is now deprecated, because its behavior is inconsistent with the server configuration. Use `fastapi run --root-path /api/v1` instead.

## About Proxies with a Stripped Path Prefix { #about-proxies-with-a-stripped-path-prefix }

Remember, stripping the path prefix is just one way to configure a proxy.

In many cases, the default is that the proxy does not strip the path prefix.

In this case (without stripping the path prefix), the proxy listens at something like `https://myawesomeapp.com`, and when the browser accesses `https://myawesomeapp.com/api/v1/app` and your server listens at `http://127.0.0.1:8000`, the proxy (without stripping the path prefix) will access the server at the same path: `http://127.0.0.1:8000/api/v1/app`.

## Testing Locally with Traefik { #testing-locally-with-traefik }

You can easily run a stripped path prefix experiment locally using [Traefik](https://docs.traefik.io/).

[Download Traefik](https://github.com/traefik/traefik/releases); it is a single binary file, and you can extract the archive and run it directly in the terminal.

Then create a `traefik.toml` file with the following content:

```TOML hl_lines="3"
[entryPoints]
  [entryPoints.http]
    address = ":9999"

[providers]
  [providers.file]
    filename = "routes.toml"
```

This tells Traefik to listen on port 9999 and use another file, `routes.toml`.

> **Tip: Tip**
>
>
> We use port 9999 instead of the standard HTTP port 80, so you don't need to run it with administrator (`sudo`) privileges.

Now create another file, `routes.toml`:

```TOML hl_lines="5  12  20"
[http]
  [http.middlewares]

    [http.middlewares.api-stripprefix.stripPrefix]
      prefixes = ["/api/v1"]

  [http.routers]

    [http.routers.app-http]
      entryPoints = ["http"]
      service = "app"
      rule = "PathPrefix(`/api/v1`)"
      middlewares = ["api-stripprefix"]

  [http.services]

    [http.services.app]
      [http.services.app.loadBalancer]
        [[http.services.app.loadBalancer.servers]]
          url = "http://127.0.0.1:8000"
```

This file configures Traefik to use the path prefix `/api/v1`.

Traefik will then forward requests to the server running at `http://127.0.0.1:8000`.

Now start Traefik:

<div class="termy">

```console
$ ./traefik --configFile=traefik.toml

INFO[0000] Configuration loaded from file: /home/user/awesomeapi/traefik.toml
```

</div>

Then start your application with the `--root-path` option:

<div class="termy">

```console
$ uv run fastapi run main.py --forwarded-allow-ips="*" --root-path /api/v1
```

</div>

### Check the Responses { #check-the-responses }

Now, if you access the URL for the server port: [http://127.0.0.1:8000/app](http://127.0.0.1:8000/app), you will see the normal response:

```JSON
{
    "message": "Hello World",
    "root_path": "/api/v1"
}
```

> **Tip: Tip**
>
>
> Note that even though you accessed it via `http://127.0.0.1:8000/app`, it still shows the `root_path` as `/api/v1`, a value that comes from the `--root-path` option.

Now open the URL with the path prefix, using the Traefik port: [http://127.0.0.1:9999/api/v1/app](http://127.0.0.1:9999/api/v1/app).

We get the same response:

```JSON
{
    "message": "Hello World",
    "root_path": "/api/v1"
}
```

But this time the URL has the prefix path provided by the proxy: `/api/v1`.

Of course, the idea here is that everyone accesses the application through the proxy, so the version with the path prefix `/api/v1` is the "correct" one.

Whereas the version without the path prefix (`http://127.0.0.1:8000/app`) is served directly by the server and is only for the _proxy_ (Traefik) to access.

This shows how the proxy (Traefik) uses the path prefix, and how the server uses the `root_path` provided by the `--root-path` option.

### Check the Docs UI { #check-the-docs-ui }

Here comes the interesting part. ✨

The "official" way to access the application should be through the proxy with the path prefix we defined. So, as expected, if you try the documentation interface served directly by the server, without the path prefix, it won't work, because it expects to be accessed through the proxy.

You can check it at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs):

![The docs fail to load the API definition when connected directly without the path prefix](assets/18-behind-a-proxy-official-image01.png)

But if we access the documentation interface at `/api/v1/docs` on the "official" URL (the proxy port is `9999`), it works! 🎉

You can check it at [http://127.0.0.1:9999/api/v1/docs](http://127.0.0.1:9999/api/v1/docs):

![Accessing the docs through the proxy prefix /api/v1 works](assets/18-behind-a-proxy-official-image02.png)

Exactly as we expected. ✔️

This is because FastAPI uses that `root_path` to create a default `server` in OpenAPI, with its URL coming from the `root_path`.

## Additional Servers { #additional-servers }

> **Warning: Warning**
>
>
> This is a more advanced use case and can be skipped.

By default, **FastAPI** creates a `server` in the OpenAPI schema with the URL from the `root_path`.

But you can also provide other alternative `servers`, for example if you want the "same" documentation interface to interact with both the staging environment and the production environment.

If you pass a custom `servers` list and there is a `root_path` (because your API is behind a proxy), **FastAPI** will insert a "server" using that `root_path` at the beginning of the list.

For example, using the same `fastapi run --root-path /api/v1` server configuration:

```python
from fastapi import FastAPI, Request

app = FastAPI(
    servers=[
        {"url": "https://stag.example.com", "description": "Staging environment"},
        {"url": "https://prod.example.com", "description": "Production environment"},
    ],
)

@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}
```
It will generate an OpenAPI schema like the following:

```JSON hl_lines="5-7"
{
    "openapi": "3.1.0",
    // More content here
    "servers": [
        {
            "url": "/api/v1"
        },
        {
            "url": "https://stag.example.com",
            "description": "Staging environment"
        },
        {
            "url": "https://prod.example.com",
            "description": "Production environment"
        }
    ],
    "paths": {
            // More content here
    }
}
```

> **Tip: Tip**
>
>
> Note this automatically generated server, with a `url` value of `/api/v1`, taken from the `root_path`.

In the documentation interface at [http://127.0.0.1:9999/api/v1/docs](http://127.0.0.1:9999/api/v1/docs), it looks like this:

![The documentation interface can switch between additional server addresses](assets/18-behind-a-proxy-official-image03.png)

> **Tip: Tip**
>
>
> The documentation interface will interact with the server you select.

> **Note: Technical Details**
>
>
> The `servers` attribute in the OpenAPI specification is optional.
>
> If you don't specify the `servers` parameter and the `root_path` is equal to `/`, then by default the generated OpenAPI schema will omit the `servers` attribute entirely, which is equivalent to having a single server with a `url` value of `/`.

### Disable Automatic Server from `root_path` { #disable-automatic-server-from-root-path }

If you don't want **FastAPI** to include an automatic server using the `root_path`, you can use the parameter `root_path_in_servers=False`:

```python
from fastapi import FastAPI, Request

app = FastAPI(
    servers=[
        {"url": "https://stag.example.com", "description": "Staging environment"},
        {"url": "https://prod.example.com", "description": "Production environment"},
    ],
    root_path_in_servers=False,
)

@app.get("/app")
def read_main(request: Request):
    return {"message": "Hello World", "root_path": request.scope.get("root_path")}
```
This way it won't be included in the OpenAPI schema.

## Mounting a Sub-Application { #mounting-a-sub-application }

If you need to mount a sub-application while using a proxy with a `root_path` (see [Sub-Applications - Mounts](https://fastapi.tiangolo.com/advanced/sub-applications/)), you can do it normally, as expected.

FastAPI uses the `root_path` intelligently internally, so it just works. ✨
