# 11 Rate Limiting and Idempotency

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/11-rate-limit-idempotency/main.py` (pure standard library, `python app-lab/11-rate-limit-idempotency/main.py`). Project targets: `app/core/rate_limit.py` already has in-process rate limiting; this article explains it thoroughly and adds idempotency. Idempotency keys are stored via `app/persistence/`; rate-limit state moves to Redis when scaling to multiple instances.

> Rate limiting and idempotency are often conflated but solve different problems: rate limiting prevents "too many times" (endpoint abuse, downstream overload), idempotency prevents "the same request executed multiple times" (retries causing duplicate orders or charges). This article covers how the token bucket works and how to set its parameters, plus the complete idempotency-key state machine, both in directly implementable form.

## Goals

- State what rate limiting and idempotency each prevent, and why neither substitutes for the other;
- Understand the token bucket (capacity = burst ceiling, refill rate = long-term average) versus fixed window, sliding window, and leaky bucket;
- Design limiting dimensions and granularity: by user/IP/API key, where state lives, what changes across instances;
- Implement the full idempotency-key state machine: first execution, result replay, same-key-different-body conflict, in-progress, expiry reuse;
- Return 429 + Retry-After when limited, with client retry strategy cooperating with idempotency keys.

## Essential Concepts

### Two mechanisms, two classes of incident

|  | Rate limiting | Idempotency |
| --- | --- | --- |
| Prevents | Excessive request volume: abuse, scrapers, retry storms overwhelming the service | The same request executing repeatedly: timeout retries, double-clicks, duplicate message delivery |
| Decided by | Request count within a time window | Whether the request's unique key has been seen |
| On trigger | Reject (429), retry later | Replay the first result, do not re-execute |
| Typical scenarios | Login brute-force defense, AI endpoint quota protection | Orders, payments, sending messages, creating resources |

Without rate limiting, the idempotency store itself gets flooded; without idempotency, rate limiting cannot stop "duplicate execution at a perfectly legal rate" — a user double-clicking the order button is well within limits, yet two orders appear. You need both.

### Four rate-limiting algorithms

**Fixed window**: one counter per minute, reject over the limit. Simplest to implement; the flaw is double bursts at window boundaries — maxing out at second 59 and again at second 01 passes twice the limit within two seconds.

**Sliding window**: record each request's timestamp (or bucketed approximation) and count the last N seconds. Smooth and accurate, at higher storage/compute cost; Redis implements it with sorted sets.

**Token bucket**: tokens refill at a fixed rate up to a capacity cap; a request proceeds only if it can take a token. Capacity expresses the **burst ceiling** (how much can fire at once from a full bucket), refill rate the **long-term average**. It is the most common choice because it expresses both real requirements at once: "X per second normally" and "occasional bursts of Y". The lab's `TokenBucket` uses lazy refill: no timer thread; each token request first tops up based on elapsed time. The Redis version does the same, storing `(tokens, updated_at)` and computing atomically in a Lua script.

**Leaky bucket**: requests queue and drain at a fixed rate; output is perfectly smooth but bursts wait in line. Suits protecting a downstream that consumes at a steady rate, not API limiting (clients wait too long).

Selection guidance: token bucket by default for API limiting; sliding window when exact window counts matter; fixed window only for coarse backstops.

### Limiting dimensions and where state lives

What you limit by decides whom you defend against:

- **By IP**: unauthenticated abuse (login, registration, verification codes); shared egress IPs (corporate NAT) cause collateral damage;
- **By user/API key**: the main dimension after login; quota binds to the account, stopping single-account abuse;
- **By endpoint**: expensive endpoints (AI generation, exports) get small buckets, cheap ones large;
- **Global**: protects total service capacity as an avalanche backstop.

Combine them: login limited by IP + account, AI endpoints by user concurrency and rate. Where state lives decides multi-instance validity: an in-process dict only covers its own instance, so two instances mean double the limit (`app/core/rate_limit.py` is in that state today, fine for single-instance personal use). Multiple instances require Redis state with Lua-script atomic deduction — a non-atomic "read count, decide, write back" over-admits under concurrency. Fix the limited response shape: HTTP 429 with a `Retry-After` header telling the client when to retry (the lab's `retry_after()` computes it), body in article 12's unified error envelope with code `RATE_LIMITED`. Clients receiving 429 must back off rather than retry immediately, or limiting amplifies traffic instead.

### Idempotency: why retries are inevitable

Network timeouts carry a fundamental uncertainty: the request may never have arrived, or it arrived and succeeded and only the response was lost. The client cannot distinguish and must retry; if the server treats the retry as a new request, the side effect happens twice. Idempotency moves "distinguishing first attempt from retry" into the protocol: the client generates a unique key per business intent (a UUID) and reuses it on retries (the `Idempotency-Key` header; Stripe's design is the industry template), and the server recognizes it.

Note the key is generated by the **client** and corresponds to a **business intent**: one click on "place order" is one key, network retries reuse it; genuinely placing a second order generates a new key. Server-generated keys cannot identify retries and defeat the purpose.

### The idempotency-key state machine

The server keeps an idempotency-key table: key, request fingerprint (hash of the body), status, result, expiry. The flow is the lab's `IdempotencyStore`:

| Situation | Server action | Client sees |
| --- | --- | --- |
| Key never seen | Claim as processing, execute, store result | Normal response |
| Same key, same body, completed | Do not execute; replay stored result | Identical response to the first |
| Same key, different body | Reject (409 conflict) | Explicit error exposing the client bug |
| Same key, first still processing | Reject or wait | 409/429, retry shortly |
| Key expired | Execute as a new request | Normal response (idempotency window passed) |

Design details:

- **Request fingerprint**: same-key-different-body must be rejected, not replayed, or a client using the wrong key silently receives someone else's result. Fingerprint with a hash of canonicalized JSON (the lab's `fingerprint`; sorted keys make field order irrelevant).
- **Concurrent claiming via unique constraint**: when two identical requests arrive together, whoever INSERTs the claim first executes; the other hits the constraint conflict and reads the status to decide replay vs wait. A non-atomic check-then-write lets both execute under concurrency and breaks idempotency.
- **Whether failure releases the key**: execution failure (downstream timeout) releases the key for same-key retry; an explicit business rejection (insufficient balance) should store and replay its result — retrying will always be insufficient balance. Distinguish "never executed" from "executed, result is rejection".
- **Expiry**: the idempotency guarantee has a time window (24 hours is common); after expiry the same key is a new request. Document the window; client retry strategies must fit inside it.
- **Replay scope**: store and replay the response status and body verbatim; volatile fields like timestamps replay as first issued — that is precisely the definition of idempotency.

Naturally idempotent operations (GET, full-replacement PUT by id, DELETE) need no key. Keys belong on POST-create, charging, message-sending — endpoints where each execution adds a side effect. Adding keys to every POST is over-design; first identify endpoints with side effects that will be retried.

### Comparison with Spring / Redis

| Concept | This project's route | Java world |
| --- | --- | --- |
| Limiting component | Hand-written token bucket / slowapi; state to Redis + Lua | Sentinel, Resilience4j RateLimiter, gateway layer (Spring Cloud Gateway Redis limiter) |
| Limit state | In-process dict → Redis | Same: single-node memory or Redis |
| Idempotency storage | Database table + unique constraint | Database table + unique constraint, or Redis SET NX |
| Idempotency interception point | FastAPI dependency/middleware | Spring interceptor/AOP annotation |
| Limited response | 429 + Retry-After + error envelope | Also 429 + Retry-After |

The mechanisms are isomorphic across both ecosystems; the difference is component maturity: Java has Sentinel-style suites with dashboards, circuit breaking, and degradation, while Python assembles from hand-written code or lightweight libraries. Once the principles are clear, components are just skins.

### Rate limiting vs circuit breaking and degradation

Rate limiting is often mentioned alongside circuit breaking and degradation, but they defend in different directions: rate limiting guards against **excessive inbound traffic** (protecting yourself and downstream), circuit breaking guards against **downstream failures dragging you down** (fail fast when downstream error rates spike instead of waiting out timeouts), and degradation **deliberately drops non-core features** to save the core (disabling recommendations during a sale, keeping only checkout). This project needs only rate limiting for now; circuit breaking enters the picture once an unstable external dependency exists — a third-party model API is the classic case: when it times out repeatedly, fail fast with an error envelope instead of letting every request wait out the full timeout and exhaust the connection pool. Know the boundaries so you do not treat downstream failure with rate limiting — traffic can be well within limits while a dying downstream still takes you with it.

<details class="fold-quote"><summary>Supplement: how to set rate-limit parameters</summary>

> Parameters are not guesses: start from the endpoint's normal traffic shape (how many requests per second a normal user generates), set burst capacity at a multiple of the normal peak, and cap refill at a level where sustained maxing-out does not hurt downstream. AI generation endpoints also need concurrency limits (requests in flight), not just rate — one user opening 100 concurrent long requests slips past rate limiting. Login endpoints should limit by failure count, not total count; a normal user mistyping a password twice must not get locked out. After setting parameters, keep observability: count limited requests so collateral damage to normal users is visible.

</details>

<details class="fold-quote"><summary>Supplement: idempotency plus database unique constraints</summary>

> Beyond the idempotency-key table, a unique constraint on the business table is the second line of defense: a unique index on (user_id, idempotency_key) in the orders table means even a buggy idempotency layer cannot persist two orders. Conversely, a unique constraint without the idempotency layer makes retries receive conflict errors instead of the first result — poor client experience. Layer them: the idempotency layer provides replay experience, the unique constraint guarantees final correctness.

</details>

## Hands-on Tasks

Do these on your own project in `app/`, in order:

1. **Run the reference example**: `python app-lab/11-rate-limit-idempotency/main.py`, confirm the five assertion groups — token bucket burst/refill/isolation/Retry-After, idempotent replay, same-key-different-body conflict, in-progress rejection, TTL reuse — all pass.
2. **Inventory the existing limiter**: read `app/core/rate_limit.py` and state its algorithm, dimension, and state location; set parameters (capacity, refill rate) for the login or AI generation endpoint with written justification.
3. **Fix the limited response**: uniform 429 + `Retry-After` header + error envelope (code `RATE_LIMITED`, aligned with article 12); add tests asserting status code and header.
4. **Create the idempotency-key table**: following article 07's migration discipline, create `idempotency_keys`: unique key constraint, request fingerprint, status, result JSON, expiry; document the expiry cleanup strategy (scheduled deletion or check-on-read).
5. **Add idempotency to one POST endpoint**: pick send-message or create-conversation, support the `Idempotency-Key` header: no header executes as before (old-client compatibility), with header runs the state machine; same-key-different-body returns 409, in-progress returns 409 with retry guidance.
6. **Add tests**: in `tests/`, cover: same-key retry produces one side effect with identical responses, same-key-different-body 409, concurrent same-key executes once (simulate via unique-constraint conflict), key reusable after expiry, over-limit 429 with sane Retry-After, different users unaffected by each other.

## Code Examples

Excerpt from the companion example `app-lab/11-rate-limit-idempotency/main.py` — lazy-refill token bucket:

```python
class TokenBucket:
    """令牌桶：容量决定突发上限，补充速率决定长期平均速率。"""

    def allow(self, now: float, cost: float = 1.0) -> bool:
        if self._updated_at is None:
            self._updated_at = now
        elapsed = max(0.0, now - self._updated_at)
        self._tokens = min(self.capacity,
                           self._tokens + elapsed * self.refill)
        self._updated_at = now
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False
```

The idempotency state machine entry (first execution / replay / conflict / in-progress):

```python
def begin(self, key: str, payload: dict, now: float) -> dict | None:
    """返回 None 表示首次执行；返回 dict 表示回放已存结果。"""
    record = self._records.get(key)
    if record is not None and record["expires_at"] <= now:
        del self._records[key]             # 过期后键可复用
        record = None
    if record is None:
        self._records[key] = {
            "fingerprint": fingerprint(payload),
            "status": "processing", "result": None,
            "expires_at": now + self._ttl,
        }
        return None
    if record["fingerprint"] != fingerprint(payload):
        raise IdempotencyConflict("同一幂等键对应了不同请求体")
    if record["status"] == "processing":
        raise IdempotencyInProgress("首次请求尚未完成")
    return record["result"]
```

## Acceptance Criteria

- [ ] The reference example's assertions all pass, and you can explain what rate limiting and idempotency each prevent and why neither substitutes for the other;
- [ ] You can compare the four limiting algorithms and justify the token bucket (burst and long-term rate expressed separately);
- [ ] The existing limiter's algorithm, dimension, and state location are inventoried; at least one endpoint's parameters have written justification;
- [ ] Limited requests return 429 + Retry-After + unified error envelope, asserted by tests;
- [ ] The idempotency-key table is in place: unique-constraint claiming, request fingerprint, all five state-machine situations handled;
- [ ] The target POST endpoint executes once per key with replayed responses; same-key-different-body returns 409;
- [ ] Tests cover idempotent replay/conflict/concurrency/expiry and limit overage/user isolation, all passing.

## Common Pitfalls

- **Using rate limiting as idempotency**: duplicate execution at legal rates sails through limiting; order-style endpoints require idempotency keys.
- **Server-generated idempotency keys**: retries become unrecognizable and the mechanism is void; keys are client-generated per business intent.
- **Silently replaying same-key-different-body**: a wrong key returns someone else's result; fingerprint mismatch must be an explicit 409.
- **Non-atomic check-then-write claiming**: concurrent same-key requests both execute; claim via unique-constraint INSERT.
- **Always releasing or always storing on failure**: never-executed must release for retry, business rejection must store and replay; keep them separate.
- **Undocumented idempotency window**: retries outside the window execute as new requests; put the TTL in the API docs.
- **In-process limiting across instances**: the limit silently multiplies; move state to Redis with Lua atomic deduction when scaling out.
- **429 without Retry-After**: clients retry immediately and amplify traffic; the retry interval is mandatory.
- **Rate limits without concurrency limits**: long requests saturate downstream in parallel; AI generation endpoints need both.
- **Fixed-window boundary double bursts**: acceptable as a coarse backstop; precise limiting wants token bucket or sliding window.
