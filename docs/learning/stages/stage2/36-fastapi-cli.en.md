# FastAPI CLI

Learning index: [Advanced User Guide 36-fastapi-cli](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/fastapi-cli/ (MIT License)

## Objectives for This Section

- Be able to distinguish the uses of fastapi dev and fastapi run
- Know that dev auto-reloads and listens on 127.0.0.1, while run listens on 0.0.0.0
- Be able to configure entrypoint in pyproject.toml to specify the app
- Be able to explicitly specify the app with a path argument or --entrypoint
- Know that the CLI is installed with fastapi[standard] and uses Uvicorn internally

The **FastAPI <abbr title="command line interface">CLI</abbr>** is a command line program you can use to deploy and run your FastAPI app, manage FastAPI projects, and more.

When you add FastAPI to your project (for example with `uv add "fastapi[standard]"`), it comes with a command line program you can run in the terminal.

To run your FastAPI app in a development environment, you can use the `fastapi dev` command:

<div class="termy">

```console
$ <font color="#4E9A06">fastapi</font> dev

  <span style="background-color:#009485"><font color="#D3D7CF"> FastAPI </font></span>  Starting development server 🚀

             Searching for package file structure from directories with
             <font color="#3465A4">__init__.py</font> files
             Importing from <font color="#75507B">/home/user/code/</font><font color="#AD7FA8">awesomeapp</font>

   <span style="background-color:#007166"><font color="#D3D7CF"> module </font></span>  🐍 main.py

     <span style="background-color:#007166"><font color="#D3D7CF"> code </font></span>  Importing the FastAPI app object from the module with the
             following code:

             <u style="text-decoration-style:solid">from </u><u style="text-decoration-style:solid"><b>main</b></u><u style="text-decoration-style:solid"> import </u><u style="text-decoration-style:solid"><b>app</b></u>

      <span style="background-color:#007166"><font color="#D3D7CF"> app </font></span>  Using import string: <font color="#3465A4">main:app</font>

   <span style="background-color:#007166"><font color="#D3D7CF"> server </font></span>  Server started at <font color="#729FCF"><u style="text-decoration-style:solid">http://127.0.0.1:8000</u></font>
   <span style="background-color:#007166"><font color="#D3D7CF"> server </font></span>  Documentation at <font color="#729FCF"><u style="text-decoration-style:solid">http://127.0.0.1:8000/docs</u></font>

      <span style="background-color:#007166"><font color="#D3D7CF"> tip </font></span>  Running in development mode, for production use:
             <b>fastapi run</b>

             Logs:

     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Will watch for changes in these directories:
             <b>[</b><font color="#4E9A06">&apos;/home/user/code/awesomeapp&apos;</font><b>]</b>
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Uvicorn running on <font color="#729FCF"><u style="text-decoration-style:solid">http://127.0.0.1:8000</u></font> <b>(</b>Press CTRL+C to
             quit<b>)</b>
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Started reloader process <b>[</b><font color="#34E2E2"><b>383138</b></font><b>]</b> using WatchFiles
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Started server process <b>[</b><font color="#34E2E2"><b>383153</b></font><b>]</b>
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Waiting for application startup.
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Application startup complete.
```

</div>

> **Tip: Tip**
>
>
> In production, you will use `fastapi run` instead of `fastapi dev`. 🚀

Internally, the **FastAPI CLI** uses [Uvicorn](https://uvicorn.dev), a high-performance ASGI server suitable for production. 😎

The `fastapi` CLI tries to automatically detect the FastAPI app to run, assuming by default that it is an object named `app` in the file `main.py` (or a few other variants).

But you can also explicitly configure the app to use.

## Configure the App `entrypoint` in `pyproject.toml` { #configure-the-app-entrypoint-in-pyproject-toml }

You can configure the app's location in the `pyproject.toml` file, for example:

```toml
[tool.fastapi]
entrypoint = "main:app"
```

This `entrypoint` tells the `fastapi` command to import the app as follows:

```python
from main import app
```

If your code structure is as follows:

```
.
├── backend
│   ├── main.py
│   ├── __init__.py
```

Then you can set `entrypoint` to:

```toml
[tool.fastapi]
entrypoint = "backend.main:app"
```

This is equivalent to:

```python
from backend.main import app
```

### `fastapi dev` with Path or with `--entrypoint` CLI Option { #fastapi-dev-with-path-or-with-entrypoint-cli-option }

You can also pass a file path to the `fastapi dev` command, and it will guess the FastAPI app object to use:

```console
$ uv run fastapi dev main.py
```

Or, you can pass the `--entrypoint` option to the `fastapi dev` command:

```console
$ uv run fastapi dev --entrypoint main:app
```

But every time you run the `fastapi` command, you need to remember to pass the correct path\entrypoint.

In addition, other tools might not find it, such as the [VS Code extension](https://fastapi.tiangolo.com/editor-support/) or [FastAPI Cloud](https://fastapicloud.com), so using `entrypoint` in `pyproject.toml` is recommended.

## `fastapi dev` { #fastapi-dev }

Running `fastapi dev` starts development mode.

By default, it enables **auto-reload**, so when you change code, it automatically reloads the server. This feature is resource-intensive and less stable than not enabling it, so you should only use it in a development environment. It also listens on IP address `127.0.0.1`, the IP your machine uses to communicate only with itself (`localhost`).

Before importing your app, `fastapi dev` sets the `FASTAPI_ENV` environment variable to `development`. If `FASTAPI_ENV` is already set, its existing value is kept. This lets app startup code choose development-appropriate behavior while allowing you to provide an app-specific environment such as `staging`.

The conventional `FASTAPI_ENV` values are `development` and `production`. `fastapi run` currently leaves `FASTAPI_ENV` unchanged, so if your app needs to detect production mode, set it explicitly.

## `fastapi run` { #fastapi-run }

Running `fastapi run` starts FastAPI in production mode.

By default, **auto-reload is disabled**. It will listen on IP address `0.0.0.0`, i.e. all available IP addresses, so anyone who can communicate with that machine can access it publicly. This is usually how you run it in production, for example in a container.

In most cases, you will (and should) have a "termination proxy" on top handling HTTPS for you; depending on how you deploy the application, your provider might handle this for you, or you might need to set it up yourself.

> **Tip: Tip**
>
>
> You can learn more in the [deployment documentation](https://fastapi.tiangolo.com/deployment/index/).
