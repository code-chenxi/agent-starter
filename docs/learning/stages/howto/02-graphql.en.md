# GraphQL

Learning index: [How-To 02-graphql](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/how-to/graphql/ (MIT license)

## Goals for This Section

- Be able to explain the trade-offs between GraphQL and REST, and know which scenarios make it worth adopting;
- Be able to use Strawberry to mount GraphQL on FastAPI's `/graphql`, coexisting with REST paths;
- Know that FastAPI itself does not have built-in GraphQL, and relies on ASGI compatibility to integrate third-party libraries.

Since **FastAPI** is based on the **ASGI** standard, it's easy to integrate any **GraphQL** library that is also ASGI-compatible.

You can combine regular FastAPI *path operations* with GraphQL in the same application.

> **Tip: Tip**
>
>
> **GraphQL** solves some very specific use cases.
>
> Compared with common **Web APIs**, it has its own **advantages** and **disadvantages**.
>
> Make sure to evaluate whether, in your use case, these **benefits** are enough to offset these **disadvantages**. 🤓

## GraphQL Libraries { #graphql-libraries }

Here are some **GraphQL** libraries that support **ASGI**. You can use them with **FastAPI**:

* [Strawberry](https://strawberry.rocks/) 🍓
    * Provides [documentation for FastAPI](https://strawberry.rocks/docs/integrations/fastapi)
* [Ariadne](https://ariadnegraphql.org/)
    * Provides [documentation for FastAPI](https://ariadnegraphql.org/server/Integrations/fastapi-integration)
* [Tartiflette](https://tartiflette.io/)
    * Provides [Tartiflette ASGI](https://tartiflette.github.io/tartiflette-asgi/) for ASGI integration
* [Graphene](https://graphene-python.org/)
    * Can be used with [starlette-graphene3](https://github.com/ciscorn/starlette-graphene3)

## GraphQL with Strawberry { #graphql-with-strawberry }

If you need or want to use **GraphQL**, [**Strawberry**](https://strawberry.rocks/) is the **recommended** library, because its design is closest to **FastAPI**, all based on **type annotations**.

Depending on your use case, you might prefer another library, but if you ask me, I would most likely suggest you try **Strawberry** first.

Here is a small preview of integrating Strawberry with FastAPI:

```python
import strawberry
from fastapi import FastAPI
from strawberry.fastapi import GraphQLRouter


@strawberry.type
class User:
    name: str
    age: int


@strawberry.type
class Query:
    @strawberry.field
    def user(self) -> User:
        return User(name="Patrick", age=100)


schema = strawberry.Schema(query=Query)

graphql_app = GraphQLRouter(schema)

app = FastAPI()

app.include_router(graphql_app, prefix="/graphql")
```

You can learn more in the [Strawberry documentation](https://strawberry.rocks/).

There is also documentation on [using Strawberry with FastAPI](https://strawberry.rocks/docs/integrations/fastapi).

## Older `GraphQLApp` in Starlette { #older-graphqlapp-in-starlette }

Earlier versions of Starlette included a `GraphQLApp` class for integrating with [Graphene](https://graphene-python.org/).

It has been deprecated in Starlette, but if your code uses it, you can easily **migrate** to [starlette-graphene3](https://github.com/ciscorn/starlette-graphene3), which covers the same use cases with an **almost identical** interface.

> **Tip: Tip**
>
>
> If you need GraphQL, I still recommend taking a look at [Strawberry](https://strawberry.rocks/), because it is based on type annotations rather than custom classes and types.

## Learn More { #learn-more }

You can learn more about **GraphQL** in the [official GraphQL documentation](https://graphql.org/).

You can also read more about each library through the links above.
