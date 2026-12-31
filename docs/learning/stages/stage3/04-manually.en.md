# Manual Deployment

Learning index: [Deployment 04-manually](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/deployment/manually/ (MIT License)

## Objectives for This Section

- Be able to start the production server with `fastapi run`;
- Be able to explain that FastAPI is an ASGI framework and Uvicorn is the default ASGI server, and list other options;
- Be able to distinguish the two meanings of "server": server machine and server program;
- Be able to install Uvicorn and run it with `uvicorn main:app --host 0.0.0.0 --port 80`;
- Know not to use `--reload` in production, and that HTTPS, restarts, replication, and other deployment concepts need handling later.

## Use the `fastapi run` Command { #use-the-fastapi-run-command }

In short, use `fastapi run` to run your FastAPI application:

<div class="termy">

```console
$ <font color="#4E9A06">fastapi</font> run <u style="text-decoration-style:solid">main.py</u>

  <span style="background-color:#009485"><font color="#D3D7CF"> FastAPI </font></span>  Starting production server 🚀

             Searching for package file structure from directories
             with <font color="#3465A4">__init__.py</font> files
             Importing from <font color="#75507B">/home/user/code/</font><font color="#AD7FA8">awesomeapp</font>

   <span style="background-color:#007166"><font color="#D3D7CF"> module </font></span>  🐍 main.py

     <span style="background-color:#007166"><font color="#D3D7CF"> code </font></span>  Importing the FastAPI app object from the module with
             the following code:

             <u style="text-decoration-style:solid">from </u><u style="text-decoration-style:solid"><b>main</b></u><u style="text-decoration-style:solid"> import </u><u style="text-decoration-style:solid"><b>app</b></u>

      <span style="background-color:#007166"><font color="#D3D7CF"> app </font></span>  Using import string: <font color="#3465A4">main:app</font>

   <span style="background-color:#007166"><font color="#D3D7CF"> server </font></span>  Server started at <font color="#729FCF"><u style="text-decoration-style:solid">http://0.0.0.0:8000</u></font>
   <span style="background-color:#007166"><font color="#D3D7CF"> server </font></span>  Documentation at <font color="#729FCF"><u style="text-decoration-style:solid">http://0.0.0.0:8000/docs</u></font>

             Logs:

     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Started server process <b>[</b><font color="#34E2E2"><b>2306215</b></font><b>]</b>
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Waiting for application startup.
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Application startup complete.
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Uvicorn running on <font color="#729FCF"><u style="text-decoration-style:solid">http://0.0.0.0:8000</u></font> <b>(</b>Press CTRL+C
             to quit<b>)</b>
```

</div>

This works fine in most cases. 😎

For example, you can use that command to start your **FastAPI** app in a container, on a server, or in other environments.

## ASGI Servers { #asgi-servers }

Let's dive into some details.

FastAPI uses a standard for building Python web frameworks and servers called <abbr title="Asynchronous Server Gateway Interface">ASGI</abbr>. FastAPI is essentially an ASGI web framework.

To run a **FastAPI** app (or any other ASGI app) on a remote server, you need an ASGI server program, such as **Uvicorn**. It is the ASGI server used by default by the `fastapi` command.

Besides that, there are some other optional ASGI servers, such as:

* [Uvicorn](https://uvicorn.dev): A high-performance ASGI server.
* [Hypercorn](https://hypercorn.readthedocs.io/): An ASGI server compatible with HTTP/2 and Trio, etc.
* [Daphne](https://github.com/django/daphne): An ASGI server built for Django Channels.
* [Granian](https://github.com/emmett-framework/granian): A Rust-based HTTP server designed for Python applications.

## Server Machine and Server Program { #server-machine-and-server-program }

Regarding names, there is a small detail to remember. 💡

The word "**server**" is usually used to refer to a remote/cloud computer (physical or virtual) as well as the program running on that computer (such as Uvicorn).

Remember that when you generally read the noun "server", it might refer to either of these two.

When referring to a remote host, it is usually called a **server**, but also a **machine**, **VM** (virtual machine), or **node**. These all refer to some type of remote computer, usually running Linux, where you can run programs.

## Install the Server Program { #install-the-server-program }

When you install FastAPI, it comes with a production server — Uvicorn — and you can use the `fastapi run` command to start it.

However, you can also install an ASGI server manually.

Add the server application to your project.

For example, to install Uvicorn:

<div class="termy">

```console
$ uv add "uvicorn[standard]"

---> 100%
```

</div>

A similar process applies to any other ASGI server program.

> **Tip: Tip**
>
>
> By adding `standard`, Uvicorn will install and use some recommended extra dependencies.
>
> These include `uvloop`, a high-performance alternative to `asyncio` that can significantly improve concurrency performance.
>
> When you add FastAPI with a command like `uv add "fastapi[standard]"`, you also already get `uvicorn[standard]` at the same time.

## Run the Server Program { #run-the-server-program }

If you manually installed an ASGI server, you usually need to pass an import string in a specific format so the server can correctly import your FastAPI app:

<div class="termy">

```console
$ uv run uvicorn main:app --host 0.0.0.0 --port 80

<span style="color: green;">INFO</span>:     Uvicorn running on http://0.0.0.0:80 (Press CTRL+C to quit)
```

</div>

> **Note: Note**
>
>
> The command `uvicorn main:app` means the following:
>
> * `main`: refers to the `main.py` file (i.e. the Python "module").
> * `app`: refers to the object created in the `main.py` file via `app = FastAPI()`.
>
> It is equivalent to the following import statement:
>
> ```Python
> from main import app
> ```

Each ASGI server program usually has a similar command; you can find more information in their official documentation.

> **Warning: Warning**
>
>
> Uvicorn and other servers support the `--reload` option, which is very useful during development.
>
> But the `--reload` option consumes more resources and is relatively unstable.
>
> It is very helpful for the **development stage**, but **should not** be used in **production**.

## Deployment Concepts { #deployment-concepts }

These examples run a server program (such as Uvicorn), starting a **single process** listening on a predefined port (such as `80`) on all IPs (`0.0.0.0`).

That is the basic idea. But you may need to handle some other things, such as:

* Security - HTTPS
* Running on startup
* Restarts
* Replication (the number of running processes)
* Memory
* Steps before starting

In the following sections, I will introduce each concept in detail, how to think about them, and some specific examples and strategies for handling them. 🚀
