# 07 REST API Design Concepts

> Reference sources: MDN Web Docs' HTTP/REST concept explanations and the method semantics of the HTTP specification (RFC 9110); companion code: `companion-lab/07-rest/main.py` (route design demo). This text is originally worded, borrowing only the conceptual framework and copying no original text.

## Lesson goals

- Understand the core idea of "resources + methods" and design basic resource routes;
- Master resource naming conventions and know the division of labor among path parameters, query parameters, and the request body;
- Know why list endpoints must paginate and what a paginated response looks like;
- Judge whether an endpoint should use resource-style or action-style design.

## Core idea: resources + methods

REST treats everything in the system as a resource, using URLs to locate resources and HTTP methods to express actions:

```text
GET    /users        user list
GET    /users/1      a single user
POST   /users        create a user
PUT    /users/1      replace wholesale
PATCH  /users/1      partial update
DELETE /users/1      delete
```

Nested resources express belonging: `GET /users/1/orders` is user 1's orders.

## Resource naming

URLs use **plural nouns** and no verbs: not `/getUser` or `/deleteUser` — actions belong to the method. Other conventions: all lowercase, multi-word names hyphenated (`/chat-sessions`, not `/chatSessions`); no file extensions (not `/users.json` — format is decided by Content-Type/Accept); do not nest too deep — beyond two or three levels, consider splitting or filtering with query parameters. Once published, a name becomes a contract and renaming breaks old clients, so get it tidy from the start.

## Statelessness and a uniform interface

Every request carries its full identity (Token) and parameters; the server keeps no session state. The benefit is that any server can handle any request, so scaling means adding machines. A uniform interface means everyone uses the same method semantics and status codes, with no relearning per endpoint.

## Parameter division of labor and pagination

Path parameters locate resources, `/users/{id}`; query parameters handle filtering, pagination, and sorting, `?page=2&size=20&role=admin`; the request body carries data for creation/updates.

**List endpoints must paginate** — never return everything at once: when data grows to tens of thousands of rows, responses are slow, memory explodes, and clients cannot render it anyway. The common approach is page-number pagination, with the response including the total so the client knows how many pages there are:

```json
{"items": [...], "total": 137, "page": 2, "size": 20}
```

For scenarios with real-time insertions/deletions where paging might skip or repeat items (feeds, say), use cursor pagination: the response gives a `next_cursor`, and the next request carries it to continue from the breakpoint. Ordinary admin lists are fine with page-number pagination.

## Status codes and error structure

Creation succeeds with 201 and returns the new resource; deletion succeeds with 204 and no body; validation failure is 422, not found 404, conflict 409. Do not return 200 for everything with a code stuffed in the body — the HTTP-layer information is wasted, and clients and gateways cannot act on status. Keep the error body structure uniform; FastAPI's default `{"detail": "..."}` is enough, and the project uses it throughout.

## Versioning and evolution

When an API must change without breaking old clients, add a version: a path prefix like `/v1/users` is the most straightforward. Only add fields, never delete them, and never change semantics, and old clients keep working.

## Boundaries

REST suits resource-style CRUD. Chat, tool calls, and streaming output are action-style; forcing them into resources is awkward, and `POST /chat` is perfectly reasonable. The test is whether it operates on a locatable piece of data or executes an action. The project is currently action-style; introduce resource-style when adding conversation history and tool management later.

## Hands-on exercises

1. Run `companion-lab/07-rest/main.py` and see how the route dispatch demo matches by method + path;
2. Design routes for "conversation history": list, view one, delete, rename — write out the methods and paths;
3. Change the example's pagination parameters to page=3, size=5 and work out which items come back and how many pages there are in total.

## Common pitfalls

- Verbs in URLs (`/deleteUser?id=1`), throwing away all method semantics;
- Returning 200 for every response with errors stuffed in the body, so clients cannot act on status codes;
- List endpoints without pagination, returning all data at once;
- Excessively deep nesting (`/users/1/orders/2/items/3/...`), making routes hard to maintain;
- Changing field names or semantics after launch, breaking old clients outright — only add, never delete.

## Project cross-reference

The project is currently action-style: `POST /chat` sending messages and calling tools operates on no locatable piece of data. Conversation history later suits resource-style: `GET /sessions` lists conversations, `GET /sessions/{id}` views one conversation's messages, `DELETE /sessions/{id}` deletes a conversation — and remember to paginate the list. The two styles can coexist; choose by the nature of the endpoint.

## Summary

REST = locate resources with URLs, express actions with methods, stateless, uniform status codes. Name with plural nouns, give each parameter its place, and always paginate lists. Action-style endpoints need not be forced into the mold; the test is operating on data vs. executing an action.

## Chapter self-check

1. What is wrong with `/deleteUser?id=1`? What is the correct form?
2. What benefit does statelessness bring?
3. When should you not force REST?
4. Why must list endpoints paginate? What must a paginated response at least carry?
5. What naming problems does `/getChatSessions` have?

<details><summary>Answers</summary>

1. The URL contains a verb. DELETE /users/1.
2. Any server can handle a request, making horizontal scaling easy.
3. Action-style endpoints such as chat and tool calls, which use POST action paths.
4. With large data volumes, returning everything at once is slow and blows memory; at least items and total (or a next-page marker).
5. It contains the verb get and uses camelCase; it should be GET /chat-sessions.

</details>
