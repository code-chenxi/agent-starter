# Servers and Workers

Learning index: [Deployment 07-server-workers](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/deployment/server-workers/ (MIT License)

## Objectives for This Section

- Know that by default it is a single process, and multiple workers can use multi-core CPUs to handle more requests in parallel;
- Be able to start multiple workers with `fastapi run --workers 4`;
- Be able to start multiple workers with `uvicorn ... --workers 4` and understand the PIDs of the parent process and each worker;
- Know that in Kubernetes there is usually one Uvicorn process per container, with no need for multiple workers;
- Be able to explain that multiple workers only address replication and help slightly with restarts, while HTTPS, memory, etc. still need separate handling.

Let's review the previous deployment concepts:

* Security - HTTPS
* Running on startup
* Restarts
* **Replication (the number of running processes)**
* Memory
* Previous steps before starting

So far, in all the tutorials in the documentation, you have probably been running a **server program**, for example using the `fastapi` command to start Uvicorn, which by default runs in **single-process mode**.

When deploying an application, you may want some **process replication** to take advantage of **multi-core** CPUs and be able to handle more requests.

As you saw in the previous chapter on [deployment concepts](https://fastapi.tiangolo.com/deployment/concepts/), you can use several strategies.

In this section, I will show you how to run **Uvicorn** in **multi-worker mode** using the `fastapi` command or directly using the `uvicorn` command.

> **Note: Note**
>
>
> If you are using containers, such as Docker or Kubernetes, I will tell you more about that in the next chapter: [FastAPI in Containers - Docker](https://fastapi.tiangolo.com/deployment/docker/).
>
> In particular, when running in a **Kubernetes** environment, you usually **don't need** to use multiple workers, but rather **run one Uvicorn process per container**. However, I will detail this later in this section.

## Multiple Workers { #multiple-workers }

You can use the `--workers` command line option to start multiple workers:

//// tab | `fastapi`

If you use the `fastapi` command:

<div class="termy">

```console
$ <font color="#4E9A06">fastapi</font> run --workers 4 <u style="text-decoration-style:solid">main.py</u>

  <span style="background-color:#009485"><font color="#D3D7CF"> FastAPI </font></span>  Starting production server 🚀

             Searching for package file structure from directories with
             <font color="#3465A4">__init__.py</font> files
             Importing from <font color="#75507B">/home/user/code/</font><font color="#AD7FA8">awesomeapp</font>

   <span style="background-color:#007166"><font color="#D3D7CF"> module </font></span>  🐍 main.py

     <span style="background-color:#007166"><font color="#D3D7CF"> code </font></span>  Importing the FastAPI app object from the module with the
             following code:

             <u style="text-decoration-style:solid">from </u><u style="text-decoration-style:solid"><b>main</b></u><u style="text-decoration-style:solid"> import </u><u style="text-decoration-style:solid"><b>app</b></u>

      <span style="background-color:#007166"><font color="#D3D7CF"> app </font></span>  Using import string: <font color="#3465A4">main:app</font>

   <span style="background-color:#007166"><font color="#D3D7CF"> server </font></span>  Server started at <font color="#729FCF"><u style="text-decoration-style:solid">http://0.0.0.0:8000</u></font>
   <span style="background-color:#007166"><font color="#D3D7CF"> server </font></span>  Documentation at <font color="#729FCF"><u style="text-decoration-style:solid">http://0.0.0.0:8000/docs</u></font>

             Logs:

     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Uvicorn running on <font color="#729FCF"><u style="text-decoration-style:solid">http://0.0.0.0:8000</u></font> <b>(</b>Press CTRL+C to
             quit<b>)</b>
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Started parent process <b>[</b><font color="#34E2E2"><b>27365</b></font><b>]</b>
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Started server process <b>[</b><font color="#34E2E2"><b>27368</b></font><b>]</b>
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Started server process <b>[</b><font color="#34E2E2"><b>27369</b></font><b>]</b>
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Started server process <b>[</b><font color="#34E2E2"><b>27370</b></font><b>]</b>
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Started server process <b>[</b><font color="#34E2E2"><b>27367</b></font><b>]</b>
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Waiting for application startup.
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Waiting for application startup.
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Waiting for application startup.
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Waiting for application startup.
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Application startup complete.
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Application startup complete.
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Application startup complete.
     <span style="background-color:#007166"><font color="#D3D7CF"> INFO </font></span>  Application startup complete.
```

</div>

////

//// tab | `uvicorn`

If you prefer to use the `uvicorn` command directly:

<div class="termy">

```console
$ uv run uvicorn main:app --host 0.0.0.0 --port 8080 --workers 4
<font color="#A6E22E">INFO</font>:     Uvicorn running on <b>http://0.0.0.0:8080</b> (Press CTRL+C to quit)
<font color="#A6E22E">INFO</font>:     Started parent process [<font color="#A1EFE4"><b>27365</b></font>]
<font color="#A6E22E">INFO</font>:     Started server process [<font color="#A1EFE4">27368</font>]
<font color="#A6E22E">INFO</font>:     Waiting for application startup.
<font color="#A6E22E">INFO</font>:     Application startup complete.
<font color="#A6E22E">INFO</font>:     Started server process [<font color="#A1EFE4">27369</font>]
<font color="#A6E22E">INFO</font>:     Waiting for application startup.
<font color="#A6E22E">INFO</font>:     Application startup complete.
<font color="#A6E22E">INFO</font>:     Started server process [<font color="#A1EFE4">27370</font>]
<font color="#A6E22E">INFO</font>:     Waiting for application startup.
<font color="#A6E22E">INFO</font>:     Application startup complete.
<font color="#A6E22E">INFO</font>:     Started server process [<font color="#A1EFE4">27367</font>]
<font color="#A6E22E">INFO</font>:     Waiting for application startup.
<font color="#A6E22E">INFO</font>:     Application startup complete.
```

</div>

////

The only new option here is `--workers`, telling Uvicorn to start 4 workers.

You can also see it shows each process's **PID**: the parent process (which is the **process manager**) has PID `27365`, and each worker has PID: `27368`, `27369`, `27370`, and `27367`.

## Deployment Concepts { #deployment-concepts }

Here, you learned how to use multiple **workers** to **parallelize** the application's execution, fully utilize the CPU's **multi-core performance**, and be able to handle **more requests**.

From the deployment concepts list above, using workers mainly helps with the **replication** part and helps a little with **restarts**, but you still need to take care of the other parts:

* **Security - HTTPS**
* **Running on startup**
* ***Restarts***
* Replication (the number of running processes)
* **Memory**
* **Previous steps before starting**

## Containers and Docker { #containers-and-docker }

In the next chapter on [FastAPI in Containers - Docker](https://fastapi.tiangolo.com/deployment/docker/), I will introduce some strategies that can be used to handle the other **deployment concepts**.

I will show you how to **build your own image from scratch** to run a single Uvicorn process. This process is relatively simple, and when using distributed container management systems such as **Kubernetes**, this is usually the approach you need to take.

## Recap { #recap }

When using the `fastapi` or `uvicorn` command, you can enable multiple workers with the `--workers` CLI option to fully utilize **multi-core CPUs** and **run multiple processes in parallel**.

If you want to set up **your own deployment system** while handling the other deployment concepts yourself, you can use these tools and ideas.

Check out the next chapter to learn about **FastAPI** with containers (such as Docker and Kubernetes). You will see that these tools also have simple ways to address the other **deployment concepts**. ✨
