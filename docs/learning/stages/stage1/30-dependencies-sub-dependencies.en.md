# Sub-dependencies ⭐

Learning index: [Tutorial - User Guide 30-dependencies-sub-dependencies](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/dependencies/sub-dependencies/ (MIT license)

## Goals for This Section

- Be able to declare sub-dependencies, letting a dependency depend on other dependencies, with the framework resolving them hierarchically.
- Be able to explain how a sub-dependency's return value is injected into the upper dependency and the path operation function.
- Understand that within the same request, the same dependency is called only once and its result is cached and reused.
- Know that when it must actually be called every time, you can set `use_cache=False`.

You can create dependencies that have **sub-dependencies**.

And you can declare them as **deep** as you need them to be.

**FastAPI** will take care of solving the different levels of sub-dependencies.

## First Dependency "dependable" { #first-dependency-dependable }

You can create a first dependency ("dependable") like this:

```python
from typing import Annotated

from fastapi import Cookie, Depends, FastAPI

app = FastAPI()

def query_extractor(q: str | None = None):
    return q

def query_or_cookie_extractor(
    q: Annotated[str, Depends(query_extractor)],
    last_query: Annotated[str | None, Cookie()] = None,
):
    if not q:
        return last_query
    return q

@app.get("/items/")
async def read_query(
    query_or_default: Annotated[str, Depends(query_or_cookie_extractor)],
):
    return {"q_or_cookie": query_or_default}
```
It declares an optional query parameter `q` as a `str`, and then just returns it.

It's quite simple (and not very useful), but it will help us focus on how sub-dependencies work.

## Second Dependency, "dependable" and "dependant" { #second-dependency-dependable-and-dependant }

Then you can create another dependency function (a "dependable") that at the same time declares a dependency of its own (so it is also a "dependant"):

```python
from typing import Annotated

from fastapi import Cookie, Depends, FastAPI

app = FastAPI()

def query_extractor(q: str | None = None):
    return q

def query_or_cookie_extractor(
    q: Annotated[str, Depends(query_extractor)],
    last_query: Annotated[str | None, Cookie()] = None,
):
    if not q:
        return last_query
    return q

@app.get("/items/")
async def read_query(
    query_or_default: Annotated[str, Depends(query_or_cookie_extractor)],
):
    return {"q_or_cookie": query_or_default}
```
Let's focus on the parameters declared:

* Although this function is itself a dependency ("dependable"), it also declares another dependency (it "depends" on something else).
    * It depends on `query_extractor` and assigns the value returned by `query_extractor` to the parameter `q`.
* It also declares an optional cookie `last_query` as a `str`.
    * If the user didn't provide a query `q`, we use the last query used, saved in a cookie.

## Use the Dependency { #use-the-dependency }

Then you can use the dependency:

```python
from typing import Annotated

from fastapi import Cookie, Depends, FastAPI

app = FastAPI()

def query_extractor(q: str | None = None):
    return q

def query_or_cookie_extractor(
    q: Annotated[str, Depends(query_extractor)],
    last_query: Annotated[str | None, Cookie()] = None,
):
    if not q:
        return last_query
    return q

@app.get("/items/")
async def read_query(
    query_or_default: Annotated[str, Depends(query_or_cookie_extractor)],
):
    return {"q_or_cookie": query_or_default}
```
> **Note: Note**
>
>
> Notice that we only declare one dependency in the *path operation function*, `query_or_cookie_extractor`.
>
> But **FastAPI** will have to solve `query_extractor` first, to use its results when calling `query_or_cookie_extractor`.
>

```mermaid
graph TB

query_extractor(["query_extractor"])
query_or_cookie_extractor(["query_or_cookie_extractor"])

read_query["/items/"]

query_extractor --> query_or_cookie_extractor --> read_query
```
## Using the Same Dependency Multiple Times { #using-the-same-dependency-multiple-times }

If one of your dependencies is declared multiple times for the same *path operation*, for example, multiple dependencies have a common sub-dependency, **FastAPI** will know to call that sub-dependency only once per request.

Instead of calling it multiple times for the same request, it will <dfn title="a utility/system for storing already computed/generated values to be reused without having to compute them again">"cache"</dfn> the returned value and pass it to all the "dependants" that need it in that specific request.

In an advanced scenario where you want to override the cached value and need the dependency to be called at every step in the same request (possibly multiple times), you can set the parameter `use_cache=False` when using `Depends`:

**Python**

```Python hl_lines="2"
async def needy_dependency(
    fresh_value: Annotated[str, Depends(get_value, use_cache=False)],
):
    return {"fresh_value": fresh_value}
```
**Python without Annotated**

/// tip | Tip

Prefer the `Annotated` version if possible.

///

```Python hl_lines="1"
async def needy_dependency(fresh_value: str = Depends(get_value, use_cache=False)):
    return {"fresh_value": fresh_value}
```
## Recap { #recap }

Don't be intimidated by all these fancy words in this chapter, the **Dependency Injection** system is really simple.

Dependencies are just functions that work in the same way as *path operation functions*.

But they are still very powerful, allowing you to declare a "graph" or tree of dependencies of any depth.

> **Tip: Tip**
>
>
> These simple examples might not look very useful right now,
>
> but in the **Security** chapter, you will see how useful they are
>
> and how much code they save.
>

## Summary

In one sentence: **dependencies can be nested inside dependencies, and the framework resolves them recursively**. The same dependency runs only once per request (`use_cache` can turn that off); layer them to build an authentication chain.
