# Dependencies - First Steps ⭐

Learning index: [Tutorial - User Guide 28-dependencies](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/dependencies/ (MIT license)

## Goals for This Section

- Understand that a dependency runs before the path operation function, and its return value is injected into the parameter.
- Be able to extract common query parameters into a dependency function and inject it into multiple endpoints with `Depends`.
- Be able to reuse the same dependency with an `Annotated` type alias while preserving type hints.
- Know that a dependency can use `async def` or plain `def`, and the framework handles both correctly.
- Know that the requests and validation declared by dependencies are integrated into the OpenAPI docs.

**FastAPI** has a very powerful but intuitive **<dfn title="also known as: components, resources, providers, services, injectables">Dependency Injection</dfn>** system.

It is designed to be very simple to use, and to make it very easy for any developer to integrate other components with **FastAPI**.

## What is "Dependency Injection" { #what-is-dependency-injection }

**"Dependency Injection"** means, in programming, that there is a way for your code (in this case, your *path operation functions*) to declare things that it requires to work and use: "dependencies".

And then, that system (in this case **FastAPI**) will take care of doing whatever is needed to provide your code with those needed dependencies ("inject" the dependencies).

This is very useful when you need to:

* Have shared logic (the same code logic again and again).
* Share database connections.
* Enforce security, authentication, role requirements, etc.
* And many other things...

All this, while minimizing code repetition.

## First Steps { #first-steps }

Let's see a very simple example. It is so simple that for now it is not very useful.

But this way we can focus on how the **Dependency Injection** system works.

### Create a Dependency, or "dependable" { #create-a-dependency-or-dependable }

First focus on the dependency.

It is just a function that can take all the same parameters that a *path operation function* can take:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return commons

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return commons
```
And that's it.

**2 lines**.

It has the same shape and structure that all your *path operation functions* have.

You could think of it as a *path operation function* without the "decorator" (without the `@app.get("/some-path")`).

And it can return anything you want.

In this case, this dependency expects:

* An optional query parameter `q` that is a `str`.
* An optional query parameter `skip` that is an `int`, and by default is `0`.
* An optional query parameter `limit` that is an `int`, and by default is `100`.

And then it just returns a `dict` with those values.

> **Note: Note**
>
>
> FastAPI added support for `Annotated` (and started recommending it) in version 0.95.0.
>
> If you have an older version, you will get errors when trying to use `Annotated`.
>
> Make sure you [upgrade the FastAPI version](https://fastapi.tiangolo.com/tutorial/..deployment/versions/#upgrading-the-fastapi-versions) to at least 0.95.1 before using `Annotated`.
>

### Import `Depends` { #import-depends }

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return commons

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return commons
```
### Declare the Dependency in the "dependant" { #declare-the-dependency-in-the-dependant }

Same way that you use `Body`, `Query`, etc. with the parameters of your *path operation functions*, use `Depends` with a new parameter:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return commons

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return commons
```
Although you use `Depends` in the parameters of your function the same way you use `Body`, `Query`, etc., `Depends` works a bit differently.

You only give `Depends` a single parameter.

This parameter must be a callable, like a function.

You don't call it directly (don't add the parentheses at the end), you just pass it as a parameter to `Depends()`.

And that function takes parameters in the same way that *path operation functions* do.

> **Tip: Tip**
>
>
> In the next chapter you will see what other "things" besides functions can be used as dependencies.
>

Whenever a new request arrives, **FastAPI** will take care of:

* Calling your dependency ("dependable") function with the correct parameters.
* Getting the result from your function.
* Assigning that result to the parameter in your *path operation function*.

```mermaid
graph TB

common_parameters(["common_parameters"])
read_items["/items/"]
read_users["/users/"]

common_parameters --> read_items
common_parameters --> read_users
```
This way you write shared code once and **FastAPI** takes care of calling it for your *path operations*.

> **Tip: Tip**
>
>
> Note that you don't have to create a special class and pass it somewhere to **FastAPI** to "register" it or something similar.
>
> You just pass it to `Depends` and **FastAPI** knows how to do the rest.
>

## Share `Annotated` Dependencies { #share-annotated-dependencies }

In the examples above, you can see that there is a bit of **code duplication**.

When you need to use the `common_parameters()` dependency, you have to write the whole parameter with the type annotation and `Depends()`:

```Python
commons: Annotated[dict, Depends(common_parameters)]
```
But as we are using `Annotated`, we can store this `Annotated` value in a variable and use it in multiple places:

```python
from typing import Annotated

from fastapi import Depends, FastAPI

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

CommonsDep = Annotated[dict, Depends(common_parameters)]

@app.get("/items/")
async def read_items(commons: CommonsDep):
    return commons

@app.get("/users/")
async def read_users(commons: CommonsDep):
    return commons
```
> **Tip: Tip**
>
>
> This is just standard Python, it's called a "type alias", it's not specific to **FastAPI**.
>
> But because **FastAPI** is based on Python standards (including `Annotated`), you can use this trick in your code. 😎
>

These dependencies will still work the same, and the **best part** is that the **type information is preserved**, so your editor will still provide you with **autocompletion**, **inline errors**, etc. Same for other tools like `mypy`.

This will be especially useful when you use the **same dependency** over and over again in **many *path operations*** and in a **big codebase**.

## To `async` or Not to `async` { #to-async-or-not-to-async }

As dependencies will also be called by **FastAPI** (the same as your *path operation functions*), the same rules apply when defining your functions.

You can use `async def` or normal `def`.

And you can declare a dependency with `async def` inside of a normal `def` *path operation function*, or a dependency with `def` inside of an `async def` *path operation function*, etc.

It doesn't matter, **FastAPI** will know what to do.

> **Note: Note**
>
>
> If you don't know, check the section about `async` and `await` in the docs: [Async: *"In a hurry?"*](https://fastapi.tiangolo.com/tutorial/..async/#in-a-hurry).
>

## Integrated with OpenAPI { #integrated-with-openapi }

All the requests, validations and requirements declared in your dependencies (and sub-dependencies) will be integrated in the same OpenAPI schema.

So, the interactive docs will also have all the information from those dependencies:

![Swagger UI: query parameters from the dependency](assets/28-dependencies-official-image01.png)

## Simple Usage { #simple-usage }

If you think about it, *path operation functions* are declared to be used whenever a *path* and *operation* match, and then **FastAPI** will call that function with the correct parameters, extracting data from the request.

Actually, all (or most) web frameworks work the same way.

You never call those functions directly. They are called by your framework (in this case, **FastAPI**).

With the Dependency Injection system, you can tell **FastAPI** that your *path operation function* also "depends" on something else that should be executed before your *path operation function*, and **FastAPI** will take care of executing it, and "injecting" the results.

Other common terms for the same idea of "dependency injection" are:

* resources
* providers
* services
* injectables
* components

## **FastAPI** Plug-ins { #fastapi-plug-ins }

Integrations and "plug-ins" can be built using the **Dependency Injection** system. But actually, there's **no need to create "plug-ins"**, because by using dependencies it's possible to declare an infinite number of integrations and interactions that become available to your *path operation functions*.

And dependencies can be created in a very simple and intuitive way that allows you to just import the Python packages you need, and integrate them with your API functions in literally a couple of lines of code, *literally*.

You will see examples of this for relational databases, NoSQL databases, security, etc. in the next chapters.

## **FastAPI** Compatibility { #fastapi-compatibility }

The simplicity of the dependency injection system makes **FastAPI** compatible with:

* all the relational databases
* NoSQL databases
* external packages
* external APIs
* authentication and authorization systems
* API usage monitoring systems
* response data injection systems
* etc.

## Simple and Powerful { #simple-and-powerful }

The hierarchical dependency injection system is very simple to define and use, but still very powerful.

You can define dependencies that in turn define dependencies themselves.

In the end, a hierarchical tree of dependencies is built, and the **Dependency Injection** system takes care of solving all these dependencies for you (and their sub-dependencies) and providing (injecting) the results at each step.

For example, let's say you have 4 API path operations (*endpoints*):

* `/items/public/`
* `/items/private/`
* `/users/{user_id}/activate`
* `/items/pro/`

You could add different permission requirements to each one using only dependencies and sub-dependencies:

```mermaid
graph TB

current_user(["current_user"])
active_user(["active_user"])
admin_user(["admin_user"])
paying_user(["paying_user"])

public["/items/public/"]
private["/items/private/"]
activate_user["/users/{user_id}/activate"]
pro_items["/items/pro/"]

current_user --> active_user
active_user --> admin_user
active_user --> paying_user

current_user --> public
active_user --> private
admin_user --> activate_user
paying_user --> pro_items
```
## Integrated with **OpenAPI** { #integrated-with-openapi_1 }

All these dependencies, while declaring their requirements, add parameters, validations, etc. to your *path operations*.

**FastAPI** will take care of adding it all to the OpenAPI schema, so that it is shown in the interactive documentation systems.

## Summary

In one sentence: **`Depends` extracts shared logic into a dependency function; the framework executes it and injects the return value**. Authentication, pagination, and configuration all make good dependencies.
