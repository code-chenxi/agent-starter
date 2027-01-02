# 06 The HTTP Protocol

> Reference sources: MDN Web Docs' HTTP concept explanations and the method/status-code semantics of the HTTP specification (RFC 9110); companion code: `companion-lab/06-http/main.py` (local demo, no network). This text is originally worded, borrowing only the conceptual framework and copying no original text.

## Lesson goals

- Explain what parts an HTTP request and response each consist of;
- Distinguish the common methods and understand how idempotency affects retries;
- On seeing a status code, first judge by its class which side the problem is on;
- Know what common headers such as Content-Type and Authorization do.

## Requests and responses

HTTP is a question-and-answer exchange between client and server:

```text
POST /chat HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer <token>

{"text": "你好"}
```

```text
HTTP/1.1 200 OK
Content-Type: application/json

{"reply": "你好，有什么可以帮你"}
```

Request = method + path + headers + body; response = status code + headers + body. Headers are key-value metadata; the body is the actual data. **Stateless** means each request is independent and the server by default does not remember who came last; identity comes from the Cookie or Authorization Token carried on every request.

## Methods

GET fetches data and should not change state; it is cacheable and retryable. POST submits data to create or process, such as sending a message or calling a model. PUT replaces a resource wholesale; PATCH updates part of it; DELETE deletes.

**Idempotent** means sending the same request repeatedly leaves the server in the same final state as sending it once: GET/PUT/DELETE are idempotent, POST is not, and PATCH is not guaranteed (it depends on the implementation). Note that idempotent does not mean every response is identical — a second DELETE may return 404, but the outcome that the resource is deleted does not change. When a network timeout hits, the client does not know whether the request arrived at all; idempotent methods can be retried safely, while retrying a POST may create duplicate orders or double charges. When deduplication is needed, the usual tool is an "idempotency key": the client generates a unique ID per operation, and the server does not re-execute one it has seen.

## Status codes

- 2xx success: 200 OK, 201 Created, 204 No Content;
- 3xx redirection: 301 moved permanently, 302 temporary, 304 cache unchanged;
- 4xx client error: 400 malformed request, 401 unauthenticated (not logged in / invalid Token), 403 authenticated but not permitted, 404 resource does not exist, 409 conflict, 422 semantic validation failure (FastAPI parameter validation is this), 429 too many requests, rate-limited;
- 5xx server error: 500 internal error, 502 gateway upstream broken, 503 service unavailable/overloaded, 504 gateway timeout.

Troubleshooting mnemonic: for 4xx check your own request first, for 5xx check the server and upstream; on 429 back off and retry, do not hammer.

## Headers and formats

**Content-Type tells the other side what format the body is** — the instruction sheet for parsing the body: `application/json` is most common, forms are `application/x-www-form-urlencoded`, file uploads are `multipart/form-data`; text types can also carry a charset, e.g. `application/json; charset=utf-8`. Write Content-Type wrong or omit it and the server parses the wrong way: at best 422 validation failure, at worst 415 Unsupported Media Type outright. Responses likewise carry Content-Type, which the client uses to decide how to read the body.

Accept says what you can accept; Authorization carries credentials. Header names are case-insensitive. HTTPS is HTTP wrapped in TLS encryption, preventing eavesdropping and tampering; mandatory in production, while local development can use HTTP.

## Hands-on exercises

1. Run `companion-lab/06-http/main.py`, change the example's request method to GET and remove the body, and see what the printed request looks like;
2. Add 201 and 503 to the example's status code table and confirm the classification function judges their classes correctly;
3. Think: if a model API call times out, can it be retried automatically? What if the API charges per call?

## Common pitfalls

- Blindly retrying a POST after a timeout, creating duplicate data;
- Conflating 401 and 403 — one is about credentials, the other about permissions;
- Sending JSON but forgetting to set Content-Type to application/json;
- Treating a 200 status as success when a business error may hide in the response body;
- Putting the Token in URL query parameters, where logs and browser history record it; it belongs in the Authorization header.

## Project cross-reference

FastAPI's `@app.post("/chat")` corresponds to method + path; request model validation failures automatically return 422; calling the model API is an HTTPS POST with an Authorization header; future auth, rate limiting, and timeout retries all live at the HTTP layer.

## Summary

HTTP is a question-and-answer of method + path + headers + body, stateless, with credentials and format descriptions carried in headers. Choose methods correctly, think idempotency through, and troubleshoot status codes by class — first locate which side an API problem is on, then act.

## Chapter self-check

1. What is the difference between 401 and 403?
2. Why must POST retries be careful?
3. When a 422 appears, what do you check first?
4. GET and PUT are both idempotent; where do they differ?
5. What happens if you send JSON with Content-Type set to text/plain?

<details><summary>Answers</summary>

1. 401 is unauthenticated; 403 is authenticated but without permission.
2. POST is not idempotent; resending may create duplicates.
3. The request body's field types and required fields, checked against the API model.
4. GET is read-only and changes no state; PUT changes state but repeated execution gives a consistent result.
5. The server parses it as plain text and does not treat it as JSON; usually validation fails or it returns 415.

</details>
