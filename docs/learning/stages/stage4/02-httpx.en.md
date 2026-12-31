# The httpx Client (Checklist: Companion Knowledge 02-httpx)

## 1. Where httpx stands

httpx is the spiritual successor to requests: a similar API, but filling in modern needs — async support, HTTP/2, type annotations, streaming. FastAPI's TestClient is also built on httpx underneath, so learning it kills two birds with one stone.

```python
import httpx

resp = httpx.get("https://api.example.com/health", timeout=5.0)
print(resp.status_code, resp.json())
```

One-off calls can use module-level functions; frequent calls should create a Client to reuse the connection pool.

## 2. Synchronous and asynchronous

```python
# Synchronous: for scripts and synchronous code
with httpx.Client(base_url="https://api.example.com", timeout=10.0) as client:
    resp = client.get("/models")
    resp.raise_for_status()
    data = resp.json()

# Asynchronous: for FastAPI endpoints and Agent tools
async with httpx.AsyncClient(base_url="https://api.example.com", timeout=10.0) as client:
    resp = await client.post("/chat/completions", json={...})
```

Key discipline: inside an `async def` endpoint you must **never use the synchronous Client** — it blocks the event loop, and every other request queues meanwhile. This is the number-one cause of FastAPI performance incidents. In Java terms: it is like doing blocking IO on Netty's EventLoop thread.

## 3. Timeouts: set them explicitly

httpx's default timeout is 5 seconds, but production code should configure it explicitly per scenario. Timeouts have four segments:

```python
timeout = httpx.Timeout(connect=5.0, read=60.0, write=10.0, pool=5.0)
```

- `connect`: waiting to establish the connection;
- `read`: waiting for the other side to return data — LLM generation is slow, so give read plenty (e.g. 60–120 seconds);
- `write`: waiting to send the request body;
- `pool`: waiting for a free connection from the pool.

Timeouts raise `httpx.TimeoutException`; catch it and decide whether to retry or degrade. **An external call with no timeout awareness hands your service's availability to the other side.**

## 4. Connection pooling and reuse

A Client maintains a connection pool internally: connections to the same host are reused, sparing repeated TCP+TLS handshakes. The correct usage is an application-level singleton:

```python
# Created at application startup, released at shutdown (with lifespan)
client = httpx.AsyncClient(timeout=httpx.Timeout(connect=5.0, read=60.0))
```

Creating a new Client per request is a common waste: handshake overhead is large, connections cannot be reused, and ports run out under high concurrency. Pool size can be tuned with `httpx.Limits(max_connections=100, max_keepalive_connections=20)`.

## 5. Layered error handling

```python
try:
    resp = await client.post(url, json=payload)
    resp.raise_for_status()
except httpx.TimeoutException:
    # Timeout: retry or degrade
    ...
except httpx.HTTPStatusError as e:
    # The other side returned 4xx/5xx: check e.response.status_code and content
    ...
except httpx.ConnectError:
    # Cannot connect: DNS, connection refused, etc.
    ...
```

Note the ordering: `HTTPStatusError` and network-class exceptions are two kinds of problem with different handling strategies. 4xx usually means your own request is at fault (retrying is useless); only 5xx/timeouts are worth retrying, and retries need backoff and a cap, lest you hammer the other side down and drag yourself down too.

## 6. Streaming responses

The LLM typewriter effect relies on streaming reads:

```python
async with client.stream("POST", url, json=payload) as resp:
    resp.raise_for_status()
    async for line in resp.aiter_lines():
        # parse SSE data line by line
        ...
```

Inside the `stream` context the connection stays open and is consumed chunk by chunk; without streaming, the response body is downloaded in full before returning, and in long-generation scenarios the user waits idly for dozens of seconds.

## 7. Testing: MockTransport

```python
def handler(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"ok": True})

transport = httpx.MockTransport(handler)
client = httpx.AsyncClient(transport=transport, base_url="http://test")
```

MockTransport intercepts requests at the transport layer, **without really connecting to the network** — a sharp tool for testing LLM call wrappers and error-handling branches: it can simulate timeouts, 500s, malformed JSON, and other situations hard to reproduce in a real environment.

## 8. Relation to this project

From week 2, the starter calls model APIs: whether via an official SDK or hand-written httpx, timeouts, retries, layered errors, and streaming reads must all be in place. The same goes for the Agent tool layer calling external APIs. Wrap httpx into a unified client module inside the project, manage configuration (base_url, Key, timeouts) centrally, and swap in MockTransport for tests.

## Common pitfalls

- **Using the synchronous Client in async endpoints**: blocks the event loop and slows the whole site.
- **Not setting / mis-setting timeouts**: read too short cuts off normal LLM generation; too long drags failures into avalanches.
- **Calling .json() without checking the status code**: error responses get parsed as successful data, and the error surfaces miles from the cause.
- **Creating a new Client per request**: no connection reuse; ports and latency both explode under high concurrency.
- **Mindless retries**: retrying 4xx too, retrying without backoff — self-amplifying traffic during failures.
- **Logging the Key**: request header logs must be redacted; Authorization never hits disk.

## Chapter self-check

- [ ] Can write both synchronous and asynchronous Client usage and explain the choice;
- [ ] Can explain each of the four timeout segments and how to set read for LLM scenarios;
- [ ] Can handle timeouts, HTTP status errors, and connection errors in layers;
- [ ] Knows the correct posture for connection pool reuse;
- [ ] Can write tests that never really connect to the network using MockTransport.
