# 12 API Versioning and Error Code Standards

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/12-api-versioning-errors/main.py` (pure standard library, `python app-lab/12-api-versioning-errors/main.py`). Project targets: `app/core/errors.py` and `app/core/error_handlers.py` already sketch an error envelope; this article formalizes it. Version prefixes are unified on the routers in `app/api/`.

> Once clients depend on an API, it stops being "code" and becomes a "contract": renaming a field or changing the error format breaks clients. Version management and error code standards are about evolving that contract without breaking it: which changes are breaking, how old versions retire, and how errors let clients program against them instead of parsing prose. This article turns both into executable rules.

## Goals

- Judge whether an API change is breaking, and know what can change in place versus what needs a new version;
- Fix the versioning strategy: URL prefix versions, deprecation notices, and the retirement process for old versions;
- Unify the error envelope: success and failure share one shape, one client parsing path;
- Manage error codes through a registry: stable codes never reused, mutable messages, registration before use;
- Fall back safely on unknown exceptions without leaking internals, with request_id threading logs and responses.

## Essential Concepts

### What counts as a breaking change

One criterion: **would a deployed client break without changing its code?** Classified accordingly:

| Change | Breaking | Notes |
| --- | --- | --- |
| Adding a response field | No | Clients ignore unknown fields (assuming they actually do) |
| Adding an optional request parameter | No | Old clients omit it and get the default |
| Adding an endpoint/error code | No | Old clients never call it |
| Removing/renaming a field | **Yes** | Clients cannot read it, or read the wrong thing |
| Field type change (string→int) | **Yes** | Parsing fails outright |
| Adding a required parameter | **Yes** | Old clients' requests get rejected |
| Semantic change (same field, new meaning) | **Yes** | The most insidious: no error, wrong results |
| Error code redefined/removed | **Yes** | Client branching logic silently breaks |
| New enum value | Depends | Clients with a switch and no default branch crash |

Non-breaking changes happen in place; breaking changes open a new version. One more discipline: build the **"response fields only grow"** mindset from day one, and think field naming through once (`created_at` vs `create_time`, ISO strings vs timestamps for time). These details are free before clients exist and each costs a version cycle afterwards.

### Versioning strategy: URL prefix and retirement

Versions can live in three mainstream places: the URL path (`/api/v1/...`), a header (`Accept: application/vnd.xxx.v2+json`), or a query parameter. URL prefixes are the most legible: visible in routes, easy to count in logs, cache-friendly, and natively supported by FastAPI's `APIRouter(prefix="/api/v1")` — this project's choice. Header versioning is more "REST-pure" but awkward to debug and measure; query parameters get forgotten by clients.

A new version does not mean copying the whole API: only resources with breaking changes get a v2, the rest stay on v1, and the routing layer dispatches by version (the lab's `dispatch` demonstrates (version, path) dispatch). Old versions retire in three steps:

1. **Mark deprecated**: old-version responses carry `Deprecation: true` and `Sunset: <retirement date>` headers (the lab's v1 responses carry both), and the docs say so;
2. **Watch traffic**: count calls per version; confirm old-version traffic is zero or down to notifiable clients;
3. **Retire**: remove the old routes at the deadline; requests land in the unified error envelope (`VERSION_NOT_SUPPORTED`), not the framework's default HTML 404.

Version management without a retirement process becomes a version museum: v1 through v7 all alive, every bug fixed seven times. State the support window when fixing the policy (e.g. an old version is supported six more months after its successor ships).

### The error envelope: one shape for success and failure

Every response has one shape, so clients write one parser:

```json
// success
{"data": {...}, "request_id": "req-..."}
// failure
{"error": {"code": "CONVERSATION_NOT_FOUND", "message": "会话不存在", "details": {...}}, "request_id": "req-..."}
```

Each field has its job: `code` is for programmatic branching (the stable contract), `message` is for humans (rewordable, localizable; clients must **never** branch on parsing it), `details` carries structured extras (which field failed validation, the conflicting resource id). `request_id` appears on success and failure alike; when a user reports a problem, it locates the full trace in logs.

HTTP status and error code are two layers: status tells generic infrastructure (gateways, monitoring, retry policies) the broad category; the code tells business clients the specific reason. One 404 can carry both `CONVERSATION_NOT_FOUND` and `VERSION_NOT_SUPPORTED`; the same business error must not return different statuses from different endpoints.

### The error code registry

Error codes spiral like this: every developer improvises strings, and six months later `NOT_FOUND`, `not_found`, `ERR_404`, and `CONVERSATION_NOT_EXIST` all mean the same thing and clients give up. The countermeasure is a registry: one project-wide source registering each code's identifier, HTTP status, and default message, with business code allowed to reference only registered codes — the lab's `ApiError` raises on unregistered codes at construction, encoding the discipline in code rather than relying on good intentions.

Four registry rules:

1. **Naming**: upper snake case in `NOUN_PROBLEM` shape (`CONVERSATION_NOT_FOUND`, `RATE_LIMITED`, `IDEMPOTENCY_CONFLICT`), no numeric codes (poor readability, easy collisions);
2. **Stability**: once shipped, a code is never redefined, deleted, or reused for a different error; deprecate by marking, keep the registration;
3. **Granularity**: separate codes only where clients branch; human-only distinctions belong in the message — do not mint a code per sentence;
4. **Addition process**: register first (code/status/message), then use; review checks new codes against existing ones for duplicates.

### The exception translation layer and fallback

Business code raises business exceptions carrying error codes (the lab's `ApiError`); a global exception handler translates them into the envelope — FastAPI's `@app.exception_handler`, in this project `app/core/error_handlers.py`. Routes do not hand-assemble error responses in try/except blocks, business code does not know HTTP statuses, and the error code decouples the two.

Unknown exceptions (bugs, database locks, null dereferences) always fall back to 500 + `INTERNAL_ERROR` + a generic message, and **internal details never enter the response**: stack traces, SQL, file paths, and connection strings in responses are information-disclosure incidents (the lab asserts the database path from the exception message does not appear in the response). Details go to logs with the request_id for investigation. Validation failures (FastAPI/Pydantic 422) must also be translated into the same envelope with field-level errors in details; do not let the framework's default format become a second error shape.

### Comparison with Spring

| Concept | FastAPI (this project) | Spring |
| --- | --- | --- |
| Unified response body | Envelope dict / Pydantic model | `Result<T>` generic wrapper |
| Global exception handling | `@app.exception_handler` | `@RestControllerAdvice` + `@ExceptionHandler` (GlobalExceptionHandler) |
| Error codes | Registry dict + `ApiError` | Error code enum (code/message/httpStatus) |
| Validation errors | `RequestValidationError` handler translates | `MethodArgumentNotValidException` handler translates |
| Version routing | `APIRouter(prefix="/api/v1")` | `@RequestMapping("/api/v1")`, or Spring 6 API versioning support |
| Deprecation notices | Deprecation/Sunset headers added by hand | Also by hand (unified in an interceptor) |

In Java projects, GlobalExceptionHandler + Result<T> + error code enum is the standard trio; this article's registry + envelope + exception translation maps onto it exactly. The difference is framework defaults: Spring's default error response (BasicErrorController) and FastAPI's default 422 format both need overriding by your own handlers, so default formats never leak to clients.

<details class="fold-quote"><summary>Supplement: do internal APIs need version management?</summary>

> For internal APIs called only by your own frontend, version management yields little and costs real effort: when frontend and backend share a repo and deploy together, breaking changes land on both sides in the same release without maintaining dual versions. The error envelope and code standards still pay off, because frontend branching logic depends on them just the same. The dividing line is "do clients release independently of the server": independent release (mobile apps, third-party integrations) demands version management; same-batch release can travel light, as long as you know the catch-up cost the day an independent client arrives.

</details>

<details class="fold-quote"><summary>Supplement: the combined interface shape from articles 08/11/12</summary>

> The conventions from articles 08, 11, and 12 assemble into a complete API standard: list responses carry items plus pagination metadata (08); rate-limited responses are 429 + Retry-After + `RATE_LIMITED` (11); write endpoints support Idempotency-Key with same-key-different-body returning 409 `IDEMPOTENCY_CONFLICT` (11); all responses share one envelope plus request_id, error codes come from the registry (12); breaking changes open a new version and old versions retire with Sunset headers (12). Write this summary as the project's API standards document; new endpoints follow it, reviews check against it.

</details>

## Hands-on Tasks

Do these on your own project in `app/`, in order:

1. **Run the reference example**: `python app-lab/12-api-versioning-errors/main.py`, confirm the four assertion groups — v1/v2 coexistence with deprecation headers, unified error envelope, unknown-exception fallback without leakage, unregistered code rejection — all pass.
2. **Inventory current error shapes**: read `app/core/errors.py` and `app/core/error_handlers.py`; list what every error response in the project looks like today, whether any framework default formats (404/422) leak through, and align with this article's envelope.
3. **Build the error code registry**: collect existing error codes into the registry (code/status/default message), validate registration at business-exception construction; grep the project to confirm no error code strings exist outside the registry.
4. **Unify exception translation**: business exceptions, validation failures (422), and unknown exceptions all exit through the global handler as envelopes; unknown exceptions return only the generic `INTERNAL_ERROR` message, details to logs with request_id.
5. **Fix the version prefix**: confirm routes in `app/api/` uniformly use the `/api/v1` prefix; rehearse with one field — pretend it must be renamed, and write the minimal v2 route coexisting with v1, v1 carrying Deprecation/Sunset headers (verifying in tests is enough; it need not ship).
6. **Write the API standards document**: one page in the repo summarizing envelope shape, the error code table, versioning and retirement rules, and the pagination/rate-limit/idempotency conventions, noting that new endpoints follow it and reviews check against it.
7. **Add tests**: in `tests/`, cover: business error envelope completeness, validation failures entering the envelope, unknown exceptions returning 500 without leaking internals, nonexistent versions returning `VERSION_NOT_SUPPORTED`, old-version responses carrying deprecation headers.

## Code Examples

Excerpt from the companion example `app-lab/12-api-versioning-errors/main.py` — the error code registry and business exception:

```python
ERRORS: dict[str, ErrorSpec] = {
    spec.code: spec for spec in [
        ErrorSpec("VALIDATION_ERROR", 422, "请求参数不合法"),
        ErrorSpec("UNAUTHORIZED", 401, "未登录或令牌失效"),
        ErrorSpec("CONVERSATION_NOT_FOUND", 404, "会话不存在"),
        ErrorSpec("RATE_LIMITED", 429, "请求过于频繁，请稍后再试"),
        ErrorSpec("VERSION_NOT_SUPPORTED", 404, "接口版本不存在或已下线"),
        ErrorSpec("INTERNAL_ERROR", 500, "服务器内部错误"),
    ]
}


class ApiError(Exception):
    """业务异常：只带错误码与可选细节，HTTP 翻译在信封层做。"""

    def __init__(self, code: str, message: str | None = None,
                 details: dict | None = None):
        if code not in ERRORS:
            raise ValueError(f"未注册的错误码：{code}（先去注册表登记）")
        self.spec = ERRORS[code]
        self.message = message or self.spec.message
        self.details = details or {}
        super().__init__(self.message)
```

Version dispatch with deprecation headers:

```python
def dispatch(version: str, path: str, params: dict,
             request_id: str) -> tuple[int, dict, dict]:
    """按 (版本, 路径) 分发，返回 (状态码, 信封, 响应头)。"""
    headers: dict[str, str] = {}
    if version in DEPRECATED:
        headers["Deprecation"] = "true"
        headers["Sunset"] = DEPRECATED[version]
    handler = ROUTES.get((version, path))
    try:
        if handler is None:
            raise ApiError("VERSION_NOT_SUPPORTED",
                           details={"version": version, "path": path})
        return 200, success_envelope(handler(params), request_id), headers
    except Exception as exc:
        status, body = error_envelope(exc, request_id)
        return status, body, headers
```

## Acceptance Criteria

- [ ] The reference example's assertions all pass, and you can judge whether a given change is breaking (field removal/type change/semantic change/new optional parameter, etc.);
- [ ] The error envelope is uniform project-wide: one shape for success and failure, request_id always present, no framework default error formats leaking;
- [ ] The error code registry is in place: all project error codes come from it, unregistered codes fail at construction;
- [ ] Unknown exceptions fall back to 500 + generic message; responses contain no stack traces/SQL/paths; logs carry request_id for tracing;
- [ ] Routes use a uniform version prefix; old-version deprecation headers and the retirement process are rehearsed or documented;
- [ ] The API standards document exists: envelope, error code table, versioning rules, pagination/rate-limit/idempotency conventions on one page;
- [ ] Tests cover business error envelopes, validation failures, unknown-exception non-leakage, unknown versions, and deprecation headers, all passing.

## Common Pitfalls

- **Clients branching on message text**: rewording breaks clients; branch only on code, message is for humans.
- **Improvised error code strings**: synonymous codes everywhere, clients helpless; one registry, validated at construction.
- **Redefining or reusing error codes**: old clients' branching silently breaks; shipped codes only grow, deprecations stay registered.
- **Returning stack traces to clients**: information disclosure; generic fallback message, details in logs found via request_id.
- **Framework default error formats leaking**: two shapes (422/404) force two client parsers; cover everything in the global handler.
- **Breaking changes in place**: renaming a field straight to production breaks old clients; open a new version and retire the old through the process.
- **Copying the whole API for a new version**: maintenance cost doubles; only resources with breaking changes get the new version.
- **Old versions never retiring**: a version museum where every bug is fixed many times; fix support windows and Sunset dates up front.
- **Same error, different status codes**: monitoring and retry policies get misled; status binds to the code in the registry.
- **Semantic changes not counted as changes**: same field name, new meaning is the most insidious; route it through the versioning process as breaking.
