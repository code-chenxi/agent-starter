# Security

Learning index: [Tutorial - User Guide 34-security](../../README.en.md) (tick off in the workbench)

Official link: https://fastapi.tiangolo.com/tutorial/security/ (MIT license)

## Goals for This Section

- Be able to explain how OAuth2, OpenID Connect, and OpenID relate to each other and their current status.
- Recognize OpenAPI's security schemes: `apiKey`, `http` (including bearer and Basic), `oauth2`, `openIdConnect`.
- Know that OAuth2's `password` flow is suited to handling authentication within the same application.
- Know that `fastapi.security` provides utilities for each security scheme, automatically integrated into the interactive docs.

There are many ways to handle security, authentication, and authorization.

And it's usually a complex and "difficult" topic.

In many frameworks and systems, handling security and authentication takes a lot of effort and code (in many cases it could be 50% or more of all the code written).

**FastAPI** provides several tools to help you handle **security** easily, rapidly, in a standard way, without having to study and learn all the security specifications.

But first, let's check some small concepts.

## In a Hurry { #in-a-hurry }

If you don't care about any of these terms and just need to add security with username and password authentication *immediately*, skip to the next chapters.

## OAuth2 { #oauth2 }

OAuth2 is a specification that defines several ways to handle authentication and authorization.

It's quite an extensive specification, and it covers several complex use cases.

It includes ways to authenticate using a "third party".

That's what all the systems with "Login with Facebook, Google, X (Twitter), GitHub" use underneath.

### OAuth 1 { #oauth-1 }

There was an OAuth 1, which is very different from OAuth2, and more complex, as it included directly the specifications on how to encrypt the communication.

Nowadays it's not very popular or used anymore.

OAuth2 doesn't specify how to encrypt the communication, it expects you to have your application served with HTTPS.

> **Tip: Tip**
>
>
> In the section about **Deployment** you will see how to set up HTTPS for free, using Traefik and Let's Encrypt.
>

## OpenID Connect { #openid-connect }

OpenID Connect is another specification, based on **OAuth2**.

It just extends OAuth2, and specifies some things that are relatively ambiguous in OAuth2, to try to make it more interoperable.

For example, Google login uses OpenID Connect (which underneath uses OAuth2).

But Facebook login doesn't support OpenID Connect. It has its own flavor of OAuth2.

### OpenID (not "OpenID Connect") { #openid-not-openid-connect }

There was also an "OpenID" specification. It tried to solve the same thing that **OpenID Connect** does, but it was not based on OAuth2.

So, it was a complete additional system.

Nowadays it's not very popular or used anymore.

## OpenAPI { #openapi }

OpenAPI (previously known as Swagger) is the open specification for building APIs (now part of the Linux Foundation).

**FastAPI** is based on **OpenAPI**.

That's what enables multiple automatic interactive documentation interfaces, code generation, etc.

OpenAPI has a way to define multiple security "schemes".

By using them, you can take advantage of all these standards-based tools, including these interactive documentation systems.

OpenAPI defines the following security schemes:

* `apiKey`: an application-specific key that can come from:
    * Query parameter.
    * Header.
    * Cookie.
* `http`: standard HTTP authentication systems, including:
    * `bearer`: an `Authorization` header with a value of `Bearer ` plus a token. This is inherited from OAuth2.
    * HTTP Basic authentication.
    * HTTP Digest, etc.
* `oauth2`: all the OAuth2 ways to handle security (called "flows").
    * Several flows are appropriate for building an OAuth 2.0 authentication provider (like Google, Facebook, X (Twitter), GitHub, etc):
        * `implicit`
        * `clientCredentials`
        * `authorizationCode`
    * But there is a specific "flow" that can perfectly fit for handling authentication directly in the same application:
        * `password`: you will see examples of it in the next chapters.
* `openIdConnect`: has a way to define how to discover OAuth2 authentication data automatically.
    * That automatic discovery is what is defined in the OpenID Connect specification.

> **Tip: Tip**
>
>
> Integrating other authentication/authorization providers (like Google, Facebook, X (Twitter), GitHub, etc) is also possible, and relatively easy.
>
> The most complex part would be creating an authentication/authorization provider like those, but **FastAPI** gives you the tools to do it easily, handling the heavy lifting for you.
>

## **FastAPI** Utilities { #fastapi-utilities }

FastAPI provides several tools for each security scheme in the `fastapi.security` module, that simplify the use of these security mechanisms.

In the next chapters you will see how to add security to your API using those tools provided by **FastAPI**.

And you will see how it is automatically integrated in the interactive documentation systems.

## Summary

In one sentence: **first distinguish authentication (who you are) from authorization (what you can do)**. The framework handles token extraction and docs, you write the validation logic yourself, and scopes express the range of permissions.
