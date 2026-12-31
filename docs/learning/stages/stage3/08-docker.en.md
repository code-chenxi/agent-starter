# Docker Deployment

Learning index: [Deployment 08-docker](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/deployment/docker/ (MIT License)

## Objectives for This Section

- Be able to distinguish container images from containers, and analogize them to programs and processes;
- Be able to write a Dockerfile for FastAPI and explain each line and the cache order of copying dependencies first;
- Be able to build an image with `docker build`, start a container with `docker run -p 80:80`, and check the API and docs;
- Know that changes inside a container are not written back to the image, and HTTPS, autostart on boot, and `--restart` are usually handled by external tools;
- Be able to distinguish the two replication approaches — one process per container in a cluster vs. multiple workers inside a container on a single machine — and consider memory and previous steps before starting.

When deploying a FastAPI app, a common practice is to build a **Linux container image**. This is usually done with [**Docker**](https://www.docker.com/). Then you can deploy that image in one of several ways.

Using Linux containers has multiple advantages, including **security**, **replicability**, **simplicity**, etc.

> **Tip: Tip**
>
>
> In a hurry and already know these? Jump directly to the [`Dockerfile` 👇](#build-a-docker-image-for-fastapi) below.

<details>
<summary>Dockerfile Preview 👀</summary>

```Dockerfile
FROM python:3.14

WORKDIR /code

COPY ./requirements.txt /code/requirements.txt

RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

COPY ./app /code/app

CMD ["fastapi", "run", "app/main.py", "--port", "80"]

# If running behind a proxy such as Nginx or Traefik, add --proxy-headers
# CMD ["fastapi", "run", "app/main.py", "--port", "80", "--proxy-headers"]
```

</details>

## What Is a Container { #what-is-a-container }

A container (mainly a Linux container) is a very **lightweight** way to package an application with all its dependencies and necessary files, and isolate them from other containers (other applications or components) in the same system.

Linux containers reuse the same Linux kernel of the host machine (physical machine, virtual machine, cloud server, etc.). This means they are very lightweight (compared to a full virtual machine simulating an entire operating system).

Therefore, containers consume **few resources**, roughly equivalent to running a process directly (whereas a virtual machine uses much more).

Containers also have their own **isolated** running processes (usually only one), filesystem, and network, simplifying deployment, security, development, etc.

## What Is a Container Image { #what-is-a-container-image }

A **container** runs from a **container image**.

A container image is a **static** version of all the files, environment variables, and the default command/program that should run in the container. Here **static** means the container **image** itself is not running; it is merely packaged files and metadata.

In contrast to the "**container image**" holding static content, a "**container**" usually refers to a running instance, that is, something being **executed**.

Once a **container** starts and runs (started from a **container image**), it can create or modify files, environment variables, etc. These changes exist only in that container and are not persisted to the underlying container image (not written back to disk).

A container image can be analogized to a **program** file and its contents, such as `python` and a file `main.py`.

And the **container** itself (as opposed to the **container image**) is the actual running instance of that image, analogous to a **process**. In fact, a container is only in a running state when there is a **process running** (usually only one process). When no process is running in the container, the container stops.

## Container Images { #container-images }

Docker has been one of the main tools for creating and managing **container images** and **containers**.

There is also a public [Docker Hub](https://hub.docker.com/) providing prebuilt **official container images** for many tools, environments, databases, and applications.

For example, there is an official [Python image](https://hub.docker.com/_/python).

There are also many images for different purposes (such as databases), for example:

* [PostgreSQL](https://hub.docker.com/_/postgres)
* [MySQL](https://hub.docker.com/_/mysql)
* [MongoDB](https://hub.docker.com/_/mongo)
* [Redis](https://hub.docker.com/_/redis), etc.

By using prebuilt container images, it is easy to **combine** and use different tools. For example, trying out a new database. In most cases, you can directly use the **official image**, configuring it only through environment variables.

That way, in many scenarios you can learn containers and Docker and reuse that knowledge across many different tools and components.

Therefore, you can run **multiple containers** containing different things, such as a database, a Python application, and a web server with a React frontend, connected together through their internal network.

All container management systems (such as Docker or Kubernetes) have these networking features built in.

## Containers and Processes { #containers-and-processes }

A **container image** usually includes in its metadata the default program or command that should run when the **container** starts, and the arguments to pass to that program. This is very similar to what you do on the command line.

When the **container** starts, it will run that command/program (although you can override it to run a different command/program).

As long as the **main process** (command or program) is running, the container is running.

A container usually has only **one process**, but the main process can also start child processes, so the same container would have **multiple processes**.

But it is impossible to keep a container running without **at least one running process**. If the main process stops, the container also stops.

## Build a Docker Image for FastAPI { #build-a-docker-image-for-fastapi }

Alright, now let's build something! 🚀

I will demonstrate how to build a **Docker image** for FastAPI **from scratch**, based on the **official Python** image.

This applies in **most cases**, such as:

* Using **Kubernetes** or similar tools
* Running on a **Raspberry Pi**
* Using a cloud service that runs container images for you, etc.

### Package Requirements { #package-requirements }

When you manage a project with `uv`, its direct dependencies are declared in `pyproject.toml`, and the exactly resolved versions are stored in `uv.lock`.

You can add the packages your app needs with the following command:

<div class="termy">

```console
$ uv add "fastapi[standard]" pydantic
---> 100%
```

</div>

> **Note: Note**
>
>
> The Dockerfile below uses `pip` inside the container. You can export the locked dependencies from a uv project into the `requirements.txt` format it expects:
>
> <div class="termy">
>
> ```console
> $ uv export --format requirements-txt --no-dev --no-emit-project --output-file requirements.txt
> ```
>
> </div>
>
> The generated `requirements.txt` is an export file for the container build. Keep using `uv add` to manage dependencies, and regenerate it when `uv.lock` changes.

### Create the **FastAPI** Code { #create-the-fastapi-code }

* Create an `app` directory and enter it
* Create an empty file `__init__.py`
* Create `main.py` with the following contents:

```Python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def read_root():
    return {"Hello": "World"}

@app.get("/items/{item_id}")
def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}
```

### Dockerfile { #dockerfile }

Now create a `Dockerfile` file in the same project directory:

```{ .dockerfile .annotate }
# (1)!
FROM python:3.14

# (2)!
WORKDIR /code

# (3)!
COPY ./requirements.txt /code/requirements.txt

# (4)!
RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

# (5)!
COPY ./app /code/app

# (6)!
CMD ["fastapi", "run", "app/main.py", "--port", "80"]
```

1. Start from the official Python base image.

2. Set the current working directory to `/code`.

    We will put the `requirements.txt` file and the `app` directory here.

3. Copy the dependency file to the `/code` directory.

    First copy **only** the dependency file, not other code.

    Because this file **doesn't change often**, Docker will detect this and use the **cache** at this step, thereby also enabling the cache for the next step.

4. Install the package dependencies in the dependency file.

    The `--no-cache-dir` option tells `pip` not to save downloaded packages locally; that is only needed if you will later use `pip` again to install the same packages, but that is not the case in a container scenario.

    > **Note: Note**
    >
    >
    > `--no-cache-dir` is only related to `pip`, not to Docker or containers.

    The `--upgrade` option tells `pip` to upgrade packages if they are already installed.

    Because the file copy in the previous step may have been detected by the **Docker cache**, this step will also **use the Docker cache** when available.

    When repeatedly building the image during development, using the cache at this step can **save you a lot of time**, instead of **downloading and installing** all dependencies **every time**.

5. Copy the `./app` directory to the `/code` directory.

    This contains all the code that **changes most often**, so the Docker **cache** is hard to use for this step or **steps after it**.

    So putting it **toward the end** of the `Dockerfile` helps optimize the container image build time.

6. Set the **command** using `fastapi run` (which uses Uvicorn underneath).

    `CMD` takes a list of strings, each string equivalent to what you would type on the command line separated by spaces.

    That command will run from the **current working directory**, i.e. the `/code` directory you set with `WORKDIR /code`.

> **Tip: Tip**
>
>
> Click each numbered bubble in the code to see what each line does. 👆

> **Warning: Warning**
>
>
> Be sure to **always** use the **exec form** of the `CMD` instruction, as described below.

#### Use `CMD` - Exec Form { #use-cmd-exec-form }

The [`CMD`](https://docs.docker.com/reference/dockerfile/#cmd) instruction has two forms:

✅ **Exec** form:

```Dockerfile
# ✅ Recommended
CMD ["fastapi", "run", "app/main.py", "--port", "80"]
```

⛔️ **Shell** form:

```Dockerfile
# ⛔️ Don't do this
CMD fastapi run app/main.py --port 80
```

Use the **exec** form to ensure FastAPI can shut down gracefully and run the cleanup code in [lifespan dependencies](https://fastapi.tiangolo.com/advanced/lifespan/).

You can learn more in the [Docker documentation (Shell and Exec form)](https://docs.docker.com/reference/dockerfile/#shell-and-exec-form).

This is especially noticeable when using `docker compose`. For more technical details, see that FAQ: [Why do my services take 10 seconds to recreate or stop?](https://docs.docker.com/compose/faq/#why-do-my-services-take-10-seconds-to-recreate-or-stop)

#### Directory Structure { #directory-structure }

At this point your directory structure should look like:

```
.
├── app
│   ├── __init__.py
│   └── main.py
├── Dockerfile
└── requirements.txt
```

#### Behind a TLS Termination Proxy { #behind-a-tls-termination-proxy }

If you run the container behind a TLS termination proxy (load balancer) such as Nginx or Traefik, add the `--proxy-headers` option, which tells Uvicorn via the FastAPI CLI to trust the headers sent by that proxy indicating the app runs behind HTTPS, etc.

```Dockerfile
CMD ["fastapi", "run", "app/main.py", "--proxy-headers", "--port", "80"]
```

#### Docker Cache { #docker-cache }

There is an important trick in this `Dockerfile`: we first copy **only the dependency file**, not other code. The reason is as follows:

```Dockerfile
COPY ./requirements.txt /code/requirements.txt
```

Tools like Docker **build** container images **incrementally**, starting from the top of the `Dockerfile`, creating **one layer on top of another** for each instruction in order, and adding the files generated at each step.

When building an image, tools like Docker also use an **internal cache**. If a file hasn't changed since the last build, it will **reuse** the layer created last time instead of copying the file again and creating a new layer from scratch.

Merely avoiding copying a file won't bring much improvement, but because that step used the cache, it can **continue using the cache in the next step**. For example, the instruction to install dependencies can also use the cache:

```Dockerfile
RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt
```

The file containing package dependencies **doesn't change frequently**. By copying only that file, Docker can **use the cache** at this step.

Subsequently, Docker can also **use the cache for the next step** (downloading and installing dependencies). This is exactly where we **save a lot of time**. ✨ ...and avoid boring waiting. 😪😆

Downloading and installing dependencies **might take a few minutes**, whereas using the **cache** takes **at most a few seconds**.

And in development you will repeatedly build the image to verify whether code changes take effect, so the accumulated time saved will be a lot.

Then, near the end of the `Dockerfile`, we copy all the code. Because this is the part that **changes most frequently**, putting it later means almost all steps after it won't use the cache.

```Dockerfile
COPY ./app /code/app
```

### Build the Docker Image { #build-the-docker-image }

Now that all files are in place, start building the container image.

* Enter the project directory (where the `Dockerfile` is, containing the `app` directory)
* Build your FastAPI image:

<div class="termy">

```console
$ docker build -t myimage .

---> 100%
```

</div>

> **Tip: Tip**
>
>
> Note the `.` at the end, equivalent to `./`, used to tell Docker which directory to use to build the container image.
>
> Here it is the current directory (`.`).

### Start the Docker Container { #start-the-docker-container }

* Run a container based on your image:

<div class="termy">

```console
$ docker run -d --name mycontainer -p 80:80 myimage
```

</div>

## Check It { #check-it }

You should be able to access it at the URL exposed by the container, for example: [http://192.168.99.100/items/5?q=somequery](http://192.168.99.100/items/5?q=somequery) or [http://127.0.0.1/items/5?q=somequery](http://127.0.0.1/items/5?q=somequery) (or other equivalent addresses, depending on your Docker host).

You will see something like:

```JSON
{"item_id": 5, "q": "somequery"}
```

## Interactive API Docs { #interactive-api-docs }

Now you can visit [http://192.168.99.100/docs](http://192.168.99.100/docs) or [http://127.0.0.1/docs](http://127.0.0.1/docs) (or other equivalent addresses, depending on your Docker host).

You will see the automatically generated interactive API documentation (provided by [Swagger UI](https://github.com/swagger-api/swagger-ui)):

![Interactive API docs in a Docker container (Swagger UI, /docs)](assets/08-docker-official-index-01-swagger-ui-simple-annotated.png)

## Alternative API Docs { #alternative-api-docs }

You can also visit [http://192.168.99.100/redoc](http://192.168.99.100/redoc) or [http://127.0.0.1/redoc](http://127.0.0.1/redoc) (or other equivalent addresses, depending on your Docker host).

You will see the alternative automatic documentation (provided by [ReDoc](https://github.com/Redocly/redoc)):

![Alternative API docs in a Docker container (ReDoc, /redoc)](assets/08-docker-official-index-02-redoc-simple-annotated.png)

## Build a Docker Image with a Single-File FastAPI { #build-a-docker-image-with-a-single-file-fastapi }

If your FastAPI is a single file, for example with no `./app` directory and only `main.py`, your file structure might look like this:

```
.
├── Dockerfile
├── main.py
└── requirements.txt
```

Then you only need to modify the corresponding path in the `Dockerfile` to copy that file:

```{ .dockerfile .annotate hl_lines="10  13" }
FROM python:3.14

WORKDIR /code

COPY ./requirements.txt /code/requirements.txt

RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

# (1)!
COPY ./main.py /code/

# (2)!
CMD ["fastapi", "run", "main.py", "--port", "80"]
```

1. Copy `main.py` directly to `/code` (without the `./app` directory).

2. Use `fastapi run` to run the app in the single file `main.py`.

When you pass a file to `fastapi run`, it automatically detects that this is a single file rather than a package and knows how to import and serve your FastAPI app. 😎

## Deployment Concepts { #deployment-concepts }

Let's discuss some of the same [deployment concepts](https://fastapi.tiangolo.com/deployment/concepts/) again from a container perspective.

Containers are mainly tools to simplify the application **build and deployment** process, but they don't force a particular way of handling these **deployment concepts**; there are multiple strategies to choose from.

The **good news** is that under different strategies there are ways to cover all deployment concepts. 🎉

Let's review these **deployment concepts** from a container perspective:

* HTTPS
* Running on startup
* Restarts on failure
* Replication (the number of running processes)
* Memory
* Previous steps before starting

## HTTPS { #https }

If we only focus on the FastAPI app's **container image** (and the **container** that later runs), HTTPS is usually handled by **external** other tools.

It can be another container, for example using [Traefik](https://traefik.io/), handling **HTTPS** and **automatically** obtaining **certificates**.

> **Tip: Tip**
>
>
> Traefik has integrations with Docker, Kubernetes, etc., so setting up and configuring HTTPS for containers is very easy.

Or, HTTPS might also be provided by a cloud provider as one of its services (with the app still running in a container).

## Running on Startup and Restarts { #running-on-startup-and-restarts }

Usually there will be another tool responsible for **starting and running** your container.

It can be direct **Docker**, **Docker Compose**, **Kubernetes**, some **cloud service**, etc.

In most (or all) cases, there are simple options to run the container on boot and enable restarts on failure. For example, in Docker it is the command line option `--restart`.

Without containers, making an app autostart on boot with restarts might be cumbersome and difficult. But in a **container** scenario, this functionality is usually included by default. ✨

## Replication - Number of Processes { #replication-number-of-processes }

If you have a distributed container <dfn title="Multiple machines configured to connect and work together in some way">cluster</dfn> managed by **Kubernetes**, Docker Swarm Mode, Nomad, or other similar complex systems and running on multiple machines, then you will most likely want to **handle replication** at the **cluster level**, rather than using **process management** in each container (such as having Uvicorn run multiple workers).

Distributed container management systems like Kubernetes usually have some built-in way to handle **container replication** while **load balancing** incoming requests. All of this is done at the **cluster level**.

In these cases, you might want to **build the Docker image from scratch** as [described above](#dockerfile), install dependencies, and run only a **single Uvicorn process**, rather than using multiple Uvicorn workers.

### Load Balancer { #load-balancer }

When using containers, there is usually some component **listening on the main port**. It might be another container also acting as a **TLS termination proxy** to handle **HTTPS**, or a similar tool.

Because that component takes on the **load** of requests and distributes it among workers in a (hopefully) **balanced** way, it is also often called a **load balancer**.

> **Tip: Tip**
>
>
> The **TLS termination proxy** component used for HTTPS will usually also be the **load balancer**.

When using containers, the system you use to start and manage containers itself already has internal tools to pass **network communication** (such as HTTP requests) from that **load balancer** (which might also be the **TLS termination proxy**) into your app containers.

### One Load Balancer - Multiple Worker Containers { #one-load-balancer-multiple-worker-containers }

In distributed container management systems such as **Kubernetes**, using their internal network mechanisms allows a single **load balancer** listening on the main **port** to forward communication (requests) to possibly **multiple** containers running your app.

These containers running your app usually each have only **one process** (for example, a Uvicorn process running the FastAPI app). They are all **identical containers** running the same thing, but each has its own process, memory, etc. That way you can leverage **parallelization** on **different cores** of the CPU, or even on **different machines**.

The distributed container system together with the **load balancer** will **distribute requests in turn** to each app container. Therefore, each request might be handled by one of multiple **replica containers**.

Usually, this **load balancer** can also handle requests sent to *other* apps in the cluster (for example, different domain names or different URL path prefixes) and forward communication to the correct container running *that other* app.

### One Process per Container { #one-process-per-container }

In this scenario, you most likely want **only one (Uvicorn) process per container**, because you have already handled replication at the cluster level.

Therefore, in this case you **don't want** to start multiple workers inside the container again (for example via the `--workers` command line option). You will want each container to have only a **single Uvicorn process** (but there might be multiple containers).

Putting a process manager inside the container again (as when starting multiple workers) would only introduce **unnecessary complexity**, which you have most likely already handled in the cluster system.

### Containers with Multiple Processes and Special Cases { #containers-with-multiple-processes-and-special-cases }

Of course, there are also some **special cases** where you might want **one container** to run multiple **Uvicorn worker processes**.

In these cases, you can use the `--workers` command line option to set the number of workers to run:

```{ .dockerfile .annotate }
FROM python:3.14

WORKDIR /code

COPY ./requirements.txt /code/requirements.txt

RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

COPY ./app /code/app

# (1)!
CMD ["fastapi", "run", "app/main.py", "--port", "80", "--workers", "4"]
```

1. Here we use the `--workers` command line option to set the number of workers to 4.

Here are some examples where this approach might be reasonable:

#### A Simple App { #a-simple-app }

If your app is **simple enough** to run on a **single server** (not a cluster), you might want a process manager inside the container.

#### Docker Compose { #docker-compose }

If you deploy with **Docker Compose** to a **single server** (not a cluster), then you won't have a simple way to manage container replication (via Docker Compose) while retaining shared networking and **load balancing**.

In this case, you might want a **single container**, with a **process manager** starting **multiple worker processes** inside the container.

---

The point is, these are **not iron rules** you must blindly follow. You can use these ideas to **evaluate your own scenario** and decide the approach most suitable for your system, seeing how to manage the following concepts:

* Security - HTTPS
* Running on startup
* Restarts
* Replication (the number of running processes)
* Memory
* Previous steps before starting

## Memory { #memory }

If you **run only one process per container**, then the memory consumed by each container will be easier to define, fairly stable and bounded (multiple containers if there is replication).

Then, you can set the same memory limits and requests in the container management system (such as **Kubernetes**) configuration. That way it can **replicate containers** on **available machines**, while considering the amount of memory containers need and the amount of memory available on machines in the cluster.

If your app is **simple**, this might **not be a problem**, and you might not need to set strict memory caps. But if you **use a lot of memory** (for example, using **machine learning** models), you should check your memory consumption and adjust the **number of containers** running on **each machine** (and perhaps also add machines to the cluster).

If you **run multiple processes per container**, you need to ensure the number of processes started doesn't **consume more than the available memory**.

## Previous Steps Before Starting and Containers { #previous-steps-before-starting-and-containers }

If you are using containers (such as Docker, Kubernetes), you can take two main approaches.

### Multiple Containers { #multiple-containers }

If you have **multiple containers**, possibly each running a **single process** (for example in a **Kubernetes** cluster), then you might want to use a **separate container** to perform the **previous steps**, running one process in one container, completing **before** starting those replicated worker containers.

> **Note: Note**
>
>
> If you use Kubernetes, this will usually be an [Init Container](https://kubernetes.io/docs/concepts/workloads/pods/init-containers/).

If in your use case running these previous steps **multiple times in parallel** is fine (for example, you are not running database migrations but just checking whether the database is ready), then you can also put these steps in each container, executing them before starting the main process.

### Single Container { #single-container }

If your architecture is simpler, using a **single container** and then starting multiple **worker processes** (or only one process), then you can perform these previous steps in the same container, before starting the app processes.

### Base Docker Image { #base-docker-image }

There was once an official FastAPI Docker image: [tiangolo/uvicorn-gunicorn-fastapi](https://github.com/tiangolo/uvicorn-gunicorn-fastapi-docker). But it is now deprecated. ⛔️

You most likely **should not** use this base image (or any other similar image).

If you use **Kubernetes** (or other) and have already set up **replication** at the cluster level using multiple **containers**, then in these cases it is best to **build the image from scratch** as described above: [Build a Docker Image for FastAPI](#build-a-docker-image-for-fastapi).

If you need multiple workers, you can directly use the `--workers` command line option.

> **Note: Technical Details**
>
>
> This Docker image was created in an era when Uvicorn did not yet support managing and restarting failed workers; at that time Gunicorn had to be used with Uvicorn, which introduced considerable complexity just to let Gunicorn manage and restart Uvicorn worker processes.
>
> But now Uvicorn (and the `fastapi` command) already support using `--workers`, so there is no reason not to build the base image yourself (almost the same amount of code 😅).

## Deploy the Container Image { #deploy-the-container-image }

After obtaining the container (Docker) image, there are multiple ways to deploy it.

For example:

* Use **Docker Compose** on a single server
* Use a **Kubernetes** cluster
* Use a Docker Swarm Mode cluster
* Use other tools such as Nomad
* Use a cloud service that receives your container image and deploys it

## Docker Image with `uv` { #docker-image-with-uv }

If you use [uv](https://github.com/astral-sh/uv) to install and manage projects, you can refer to their [uv Docker guide](https://docs.astral.sh/uv/guides/integration/docker/).

## Recap { #recap }

After using container systems (such as **Docker** and **Kubernetes**), handling all **deployment concepts** becomes fairly straightforward:

* HTTPS
* Running on startup
* Restarts on failure
* Replication (the number of running processes)
* Memory
* Previous steps before starting

In most cases, you might not want to use any base image, but instead **build the container image from scratch** based on the official Python Docker image.

Pay attention to the **order** of instructions in the `Dockerfile` and make good use of the **Docker cache** to **minimize build time**, to maximize productivity (and avoid boredom). 😎
