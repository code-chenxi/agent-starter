# Deployment Concepts

Learning index: [Deployment 05-concepts](../../README.en.md) (check off in the workbench)

Official link: https://fastapi.tiangolo.com/deployment/concepts/ (MIT License)

## Objectives for This Section

- Be able to list the six deployment concepts: security, running on startup, restarts, replication, memory, and previous steps before starting;
- Be able to distinguish programs from processes, and explain the responsibilities of a TLS termination proxy and certificate renewal;
- Know to use external tools to ensure autostart on boot and automatic restart after crashes, and be able to list example tools;
- Be able to explain that with multiple workers a single process listens on the port and each process has its own memory, as well as resource utilization trade-offs;
- Know that previous steps such as database migrations should usually be executed only once by a single process.

When deploying a **FastAPI** application, or actually any type of Web API, there are several concepts you might care about; by mastering these concepts you can find the **most suitable** way to **deploy your application**.

Some important concepts are:

* Security - HTTPS
* Running on startup
* Restarts
* Replication (the number of running processes)
* Memory
* Previous steps before starting

Next we will learn how they affect **deployment**.

The ultimate goal is to be able to serve **your API clients** in a **secure** way while **avoiding interruptions**, and use **computing resources** (such as remote servers/virtual machines) as efficiently as possible. 🚀

I will tell you more about these **concepts** here, hoping to give you the **intuition** to decide how to deploy your API in very different environments, even in **future** environments that don't exist yet.

By considering these concepts, you will be able to **evaluate and design** the best way to deploy **your own API**.

In the following sections, I will provide you with more **specific solutions** for deploying FastAPI applications.

But for now, let's take a close look at these important **conceptual ideas**. These concepts also apply to any other type of Web API. 💡

## Security - HTTPS { #security-https }

In the [previous chapter on HTTPS](https://fastapi.tiangolo.com/deployment/https/), we learned how HTTPS provides encryption for your API.

We also saw that HTTPS is usually provided by a component **external** to the application server (a **TLS termination proxy**).

And something must be responsible for **renewing HTTPS certificates**; it can be the same component or a different one.

### Example Tools for HTTPS { #example-tools-for-https }

Some tools you can use as a TLS termination proxy include:

* Traefik
    * Automatically handles certificate renewal ✨
* Caddy
    * Automatically handles certificate renewal ✨
* Nginx
    * Uses an external component such as Certbot for certificate renewal
* HAProxy
    * Uses an external component such as Certbot for certificate renewal
* Kubernetes with an Ingress Controller (such as Nginx)
    * Uses an external component such as cert-manager for certificate renewal
* Handled internally by the cloud provider as part of its service (read below 👇)

Another option is that you can use a **cloud service** to do more of the work, including setting up HTTPS. It may have some limitations or charge you more, etc. But in that case, you don't have to set up a TLS termination proxy yourself.

I will show you some specific examples in the following sections.

---

The next concepts to consider are all about the program running the actual API (such as Uvicorn).

## Program and Process { #program-and-process }

We will talk a lot about running "**processes**", so it is useful to clarify what it means and how it differs from the word "**program**".

### What Is a Program { #what-is-a-program }

The word **program** is usually used to describe many things:

* The **code** you write, the **Python files**.
* A **file** the operating system can **execute**, such as: `python`, `python.exe`, or `uvicorn`.
* A specific program **running** on the operating system, using CPU and storing things in memory. This is also called a **process**.

### What Is a Process { #what-is-a-process }

The word **process** is usually used in a more specific way, referring only to something running in the operating system (as in the last point above):

* A specific program **running** on the operating system.
    * This does not refer to a file or to code; it **specifically** refers to what the operating system is **executing** and managing.
* Any program, any code, **can only do things when executed**. Therefore, it is when there is a **process running**.
* That process can be **terminated** (or "killed") by you or the operating system. At that point, it stops running/being executed, and it **can no longer do things**.
* Behind every application running on your computer there are some processes, each running program, each window, etc. And usually many processes run **simultaneously** while the computer is on.
* The **same program** can have **multiple processes** running simultaneously.

If you check the "Task Manager" or "System Monitor" (or similar tool) in your operating system, you will be able to see many running processes.

For example, you might see multiple processes running the same browser program (Firefox, Chrome, Edge, etc.). They usually run one process per tab, plus some other extra processes.

![System monitor process list: multiple processes of the same program](assets/05-concepts-official-image01-annotated.png)

---

Now that we know the difference between the terms **process** and **program**, let's continue discussing deployment.

## Running on Startup { #running-on-startup }

In most cases, when you create a Web API, you want it to **run always**, without interruption, so your clients can always access it. Of course, unless you have a specific reason to want it to run only in certain situations, most of the time you want it to keep running and be **available**.

### In a Remote Server { #in-a-remote-server }

When you set up a remote server (cloud server, virtual machine, etc.), the simplest thing you can do is use `fastapi run` (which uses Uvicorn) or similar, running it manually, just like in local development.

It will work **during development** and be useful.

But if your connection to the server is lost, the **running process** might terminate.

If the server restarts (for example after an update or after migrating from a cloud provider), you might **not notice it**. Therefore, you don't even know you must manually restart that process. So your API will stay down. 😱

### Run Automatically on Startup { #run-automatically-on-startup }

In general, you probably want the server program (such as Uvicorn) to start automatically when the server starts, without any **human intervention**, keeping the process running with your API at all times (such as Uvicorn running your FastAPI application).

### Separate Program { #separate-program }

To achieve this, you usually have a **separate program** to ensure your application runs on startup. In many cases, it can also ensure other components or applications run as well, such as a database.

### Example Tools to Run at Startup { #example-tools-to-run-at-startup }

Some examples of tools that can do this work are:

* Docker
* Kubernetes
* Docker Compose
* Docker in Swarm Mode
* Systemd
* Supervisor
* Handled internally by the cloud provider as part of its service
* Others...

I will provide you with more specific examples in the following sections.

## Restarts { #restarts }

Similar to ensuring the application runs on startup, you may also want to ensure it **restarts** after a failure.

### We Make Mistakes { #we-make-mistakes }

As humans, we always make **mistakes**. Software almost *always* hides **bugs** in different places. 🐛

As developers, when we find these bugs and implement new features (which may also add new bugs 😅), we continuously improve the code.

### Small Errors Automatically Handled { #small-errors-automatically-handled }

When building a Web API with FastAPI, if there is an error in our code, FastAPI usually confines it to the single request that triggered the error. 🛡

For that request, the client will receive a **500 Internal Server Error**, but the application will continue handling the next request instead of crashing completely.

### Bigger Errors - Crashes { #bigger-errors-crashes }

Nevertheless, in some cases, some code we write might **cause the entire application to crash**, thereby causing Uvicorn and Python to crash. 💥

Nevertheless, you probably don't want the application to stay dead because of an error somewhere; you probably want it to **keep running**, at least for the *path operations* that aren't broken.

### Restart After Crash { #restart-after-crash }

But in cases where those serious errors cause the running **process** to crash, you need an external component responsible for **restarting** the process, at least trying a few times...

> **Tip: Tip**
>
>
> ...although if the entire application just **crashes immediately**, restarting it forever might not make sense. But in those cases, you might notice it during development, or at least immediately after deployment.
>
> Therefore, let's focus on the main case where, in some specific situation in the **future**, it might crash completely, but restarting it still makes sense.

You probably want the thing responsible for restarting your application to be an **external component**, because by then, the same application using Uvicorn and Python has already crashed, so nothing in the same code of the same application can do anything about it.

### Example Tools to Restart Automatically { #example-tools-to-restart-automatically }

In most cases, the same tool used to **run programs on startup** is also used to handle automatic **restarts**.

For example, it can be handled in the following ways:

* Docker
* Kubernetes
* Docker Compose
* Docker in Swarm Mode
* Systemd
* Supervisor
* Handled internally by the cloud provider as part of its service
* Others...

## Replication - Processes and Memory { #replication-processes-and-memory }

For a FastAPI application, using a server program like the `fastapi` command running Uvicorn, running once in **one process** can serve multiple clients simultaneously.

But in many cases, you will want to run multiple workers simultaneously.

### Multiple Processes - Workers { #multiple-processes-workers }

If your number of clients is more than a single process can handle (for example, if the virtual machine is not too big) and the server's CPU has **multiple cores**, then you can have **multiple processes** run the same application simultaneously and distribute all requests among them.

When you run **multiple processes** of the same API program, they are usually called **workers**.

### Worker Processes and Ports { #worker-processes-and-ports }

Remember what the documentation [on HTTPS](https://fastapi.tiangolo.com/deployment/https/) said, that in a server only one process can listen on a combination of port and IP address?

That is still true now.

Therefore, to be able to have **multiple processes** simultaneously, there must be a **single process listening on the port**, which then somehow transmits communication to each worker process.

### Memory per Process { #memory-per-process }

Now, when a program loads things into memory, for example loading a machine learning model into a variable or loading a large file's contents into a variable, all of that **consumes some of the server's memory (RAM)**.

Multiple processes usually **don't share any memory**. This means each running process has its own things, variables, and memory. If your code consumes a lot of memory, **each process** will consume an equal amount of memory.

### Server Memory { #server-memory }

For example, if your code loads a machine learning model **of size 1 GB**, then when you run one process with the API, it will consume at least 1 GB of RAM. If you start **4 processes** (4 workers), each process will consume 1 GB of RAM. Therefore, your API will consume **4 GB of RAM** in total.

If your remote server or virtual machine has only 3 GB of RAM, trying to load more than 4 GB of RAM will cause problems. 🚨

### Multiple Processes - An Example { #multiple-processes-an-example }

In this example, there is a **Manager Process** that starts and controls two **Worker Processes**.

That manager process might be the process listening on the **port** in the IP. It transmits all communication to the worker processes.

These worker processes will be the processes running your application; they will perform the main computation to receive **requests** and return **responses**, and they will load anything you put into variables in RAM.

![Multiple processes example: manager and two worker processes each using 1 GB of memory](assets/05-concepts-official-process-ram-annotated.png)

Of course, besides your application, the same machine might also run **other processes**.

An interesting detail is that over time, the **CPU percentage** used by each process may vary a lot, but **memory (RAM)** usually stays more or less **stable**.

If you have an API that performs a considerable amount of computation each time and you have many clients, then **CPU utilization** might *also stay stable* (rather than constantly rising and falling rapidly).

### Examples of Replication Tools and Strategies { #examples-of-replication-tools-and-strategies }

This can be achieved in multiple ways; I will introduce specific strategies to you in the following sections, such as when talking about Docker and containers.

The main limitation to consider is that there must be a **single** component handling the **port** in the **public IP**. Then it must have a way to **transmit** communication to the replicated **processes/workers**.

Here are some possible combinations and strategies:

* **Uvicorn** with `--workers`
    * A Uvicorn **process manager** will listen on the **IP** and **port**, and it will start **multiple Uvicorn worker processes**.
* **Kubernetes** and other distributed **container systems**
    * Something in the **Kubernetes** layer will listen on the **IP** and **port**. Replication will be done by having **multiple containers**, each running **one Uvicorn process**.
* A **cloud service** handles this for you
    * The cloud service might **handle replication for you**. It might let you define the **processes to run** or the **container image** to use; in any case, it is most likely a **single Uvicorn process**, and the cloud service will be responsible for replicating it.

> **Tip: Tip**
>
>
> If these things about **containers**, Docker, or Kubernetes don't make much sense yet, don't worry.
>
> I will introduce container images, Docker, Kubernetes, etc. to you in later sections: [FastAPI in Containers - Docker](https://fastapi.tiangolo.com/deployment/docker/).

## Previous Steps Before Starting { #previous-steps-before-starting }

In many cases, you want to perform some steps before **starting** the application.

For example, you might want to run **database migrations**.

But in most cases, you only want to perform these steps **once**.

Therefore, before starting the application, you will need a **single process** to perform these **previous steps**.

And you must ensure it is the single process running the previous steps, *even* if you later start **multiple processes** (multiple workers) for the application itself. If these steps are run by **multiple processes**, they will **duplicate** work by running in **parallel**, and if these steps need careful handling like database migrations, they might conflict with each other.

Of course, there are also cases where running the previous steps multiple times is fine, and then it's much easier.

> **Tip: Tip**
>
>
> Also, remember that depending on your setup, in some cases you **might not even need any previous steps** before starting the application.
>
> In that case, you don't have to worry about these. 🤷

### Examples of Previous Steps Strategies { #examples-of-previous-steps-strategies }

This will **largely depend on how you deploy your system**, and may be related to how you start programs, handle restarts, etc.

Here are some possible ideas:

* An "Init Container" in Kubernetes running before the application container
* A bash script that runs the previous steps, then starts your application
    * You still need a way to start/restart *that* bash script, detect errors, etc.

> **Tip: Tip**
>
>
> I will provide you with more specific examples of doing this with containers in later sections: [FastAPI in Containers - Docker](https://fastapi.tiangolo.com/deployment/docker/).

## Resource Utilization { #resource-utilization }

Your server is a **resource**; you can consume or **utilize** computing time on the CPU and available RAM memory through your program.

How much system resources do you want to consume/utilize? You might easily think "not much", but actually, you might want to **consume as much as possible** without crashing.

If you pay for 3 servers but only use a little of their RAM and CPU, you might **waste money** 💸 and might **waste server electricity** 🌎, etc.

In that case, it is better to have only 2 servers and use a higher proportion of resources (CPU, memory, disk, network bandwidth, etc.).

On the other hand, if you have 2 servers and are using **100% of their CPU and RAM**, at some point a process will request more memory and the server will have to use disk as "memory" (which might be thousands of times slower), or even **crash**. Or a process might need to perform some computation and have to wait until the CPU is free again.

In that case, it is better to buy **an extra server** and run some processes on it so they all have **enough RAM and CPU time**.

For some reason, your API's usage might also **spike**. Maybe it goes viral, or maybe some other service or bot starts using it. In those cases, you might need extra resources to be safe.

You can set an **arbitrary number** as a target, for example resource utilization **between 50% and 90%**. The point is that these might be the main things you want to measure and use to adjust deployment.

You can use simple tools like `htop` to see the CPU and RAM used in the server or the amount used by each process. Or you can use more complex monitoring tools, which might be distributed across servers, etc.

## Recap { #recap }

You read here some of the main concepts you might need to keep in mind when deciding how to deploy an application:

* Security - HTTPS
* Running on startup
* Restarts
* Replication (the number of running processes)
* Memory
* Previous steps before starting

Understanding these ideas and how to apply them should give you enough intuition to make any decision when configuring and tuning deployment. 🤓

In the following parts, I will provide you with more specific examples of possible strategies you can follow. 🚀
