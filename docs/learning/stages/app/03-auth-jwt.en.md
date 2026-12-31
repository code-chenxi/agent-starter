# 03 Authentication and Authorization (JWT)

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion reference: `app-lab/03-auth-jwt/main.py` (pure standard library hmac/hashlib, `python app-lab/03-auth-jwt/main.py`). Hands-on targets: `app/core/auth.py`, `app/core/config.py`; the user table lands on the repository from article 02.

> This article is a task sheet, not a concept lesson: OAuth2 and JWT were already covered in Stage 1 (see links back below). The project's current state is a single shared API token (`ApiTokenAuthMiddleware` in `app/core/auth.py`, requiring `Authorization: Bearer <token>` except for `/health`, with constant-time comparison, and auditing that records only a fingerprint); this article's task is to evolve it into multi-user JWT: add a user table, issue tokens at login, verify signatures in a dependency, and role-based authorization.

## Goals

- Add multi-user authentication to `app/`: registration, login, and JWT issuance and signature verification all work end to end;
- Passwords are stored only as salted slow hashes, and the signing secret enters configuration only from environment variables (the consolidation from article 01);
- 401 (unauthenticated) and 403 (no permission) have a clear division of labor, and authentication/authorization is enforced uniformly in the middleware/dependency layer;
- Coexist with or smoothly switch from the existing single-token mode, with `/health` still the only public path.

## Hands-on Tasks

Do these on your own project in `app/`, in order:

1. **Run the reference example**: `python app-lab/03-auth-jwt/main.py`; base64-decode the payload segment of the example token on its own to see its contents, then change the role and reassemble it, and confirm signature verification rejects it — first verify with your own hands that it "can be read but not changed".
2. **Add a user table**: Following the process from article 02, add a `users` table (unique username, password hash column, role column, creation time) and repository methods; before passwords go into the database, process them with the `hash_password` shape from the code example (in production you can switch to bcrypt/argon2); plaintext never goes into the database or the logs.
3. **Add login endpoints**: `POST /auth/register` and `POST /auth/login`; after login validation passes, issue a JWT (`sub` = user id, `role`, short expiry `exp`); the signing secret is read from environment variables via `Settings`, and startup fails if it is missing or too short; a nonexistent username and a wrong password return the same error message, not revealing whether the account exists.
4. **Add a signature-verification dependency**: Write a `get_current_user` dependency: split into three segments, an algorithm allowlist that accepts only HS256, constant-time signature comparison, and check `exp` (refer to the four steps of `verify_token` in the code example); any failure throws a 401. Attach this dependency to the existing protected routes; routes only declare the required role and do not hand-copy signature verification.
5. **Add role authorization**: At least one endpoint requires the admin role (refer to `require_role`): a regular user accessing it gets a 403, and a missing/bad token gets a 401, so clients can handle the two situations separately.
6. **Handle the relationship with the single token**: Decide how they coexist and write it into configuration (for example, a switch selecting the authentication mode); the audit subject changes from a token fingerprint to the user id; confirm `/health` with exact matching is still public while `/health/` is not, and that tokens and passwords do not appear in logs or error responses.
7. **Add tests**: In `tests/`, cover normal login access, tampered payload rejected, expired token rejected, wrong secret rejected, `alg=none` rejected, a regular user accessing an admin endpoint getting 403, and no token getting 401.

## Links Back to the Original Text (Mainly Stage 1)

When stuck, review the original text; it is not repeated here:

- [Security Overview](../stage1/34-security.en.md), [Security First Steps: The Skeleton of the OAuth2 Password Flow](../stage1/35-security-first-steps.en.md), [Get the Current User: From Token to User Object](../stage1/36-security-get-current-user.en.md), [Simple OAuth2: Making Login Validation Real](../stage1/37-security-simple-oauth2.en.md), [OAuth2 and JWT](../stage1/38-security-oauth2-jwt.en.md) — the whole Stage 1 security chapter;
- [Advanced Security](../stage2/11-security.en.md), [OAuth2 Scopes](../stage2/12-security-oauth2-scopes.en.md) — the advanced wiring for role/scope authorization;
- [Middleware](../stage1/39-middleware.en.md) — the position and order of the existing `ApiTokenAuthMiddleware`.

## Code Examples (Task Reference)

The following code blocks are kept from the original companion examples / project code; refer to them while making your changes.

Excerpt from the companion example `app-lab/03-auth-jwt/main.py`:

```python
def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return f"{_b64url(salt)}.{_b64url(digest)}"  # 只存哈希，永不存明文


def check_password(password: str, stored: str) -> bool:
    salt_b64, digest_b64 = stored.split(".")
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), _b64url_decode(salt_b64), 100_000)
    return hmac.compare_digest(digest, _b64url_decode(digest_b64))
```

Excerpt from the companion example `app-lab/03-auth-jwt/main.py`:

```python
def issue_token(secret: str, subject: str, role: str, ttl: int = 3600,
                now: float | None = None) -> str:
    now = time.time() if now is None else now
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": subject, "role": role,
               "iat": int(now), "exp": int(now) + ttl}
    signing_input = ".".join(
        _b64url(json.dumps(part, separators=(",", ":")).encode())
        for part in (header, payload)
    )
    signature = hmac.new(
        secret.encode(), signing_input.encode(), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url(signature)}"
```

Excerpt from the companion example `app-lab/03-auth-jwt/main.py`:

```python
def verify_token(secret: str, token: str,
                 now: float | None = None) -> dict:
    """验签（常数时间比较）+ 查过期，任一失败抛 ValueError。"""
    now = time.time() if now is None else now
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
        header = json.loads(_b64url_decode(header_b64))
        payload = json.loads(_b64url_decode(payload_b64))
        signature = _b64url_decode(signature_b64)
    except Exception as exc:
        raise ValueError("token 格式不合法") from exc
    if header.get("alg") != "HS256":  # 不接受 alg=none 等降级
        raise ValueError("不支持的签名算法")
    expected = hmac.new(
        secret.encode(), f"{header_b64}.{payload_b64}".encode(),
        hashlib.sha256).digest()
    if not hmac.compare_digest(signature, expected):
        raise ValueError("签名不匹配")
    if payload.get("exp", 0) <= now:
        raise ValueError("token 已过期")
    return payload
```

Excerpt from the companion example `app-lab/03-auth-jwt/main.py`:

```python
def require_role(payload: dict, role: str) -> None:
    """认证（你是谁）之后是授权（你能做什么）：401 与 403 的分界。"""
    if payload.get("role") != role:
        raise PermissionError(f"需要 {role} 角色")
```

## Acceptance Criteria

- [ ] Register → log in → access a protected endpoint with the token works end to end, and the token is rejected after it expires;
- [ ] The database contains only salted slow hashes; grepping code and logs finds no plaintext passwords or signing secrets;
- [ ] All three forgeries — tampered payload, wrong secret, `alg=none` — are rejected, with tests proving it;
- [ ] The 401/403 division of labor is clear: unauthenticated gets 401, insufficient role gets 403, each with tests;
- [ ] Authentication/authorization is uniform in the middleware/dependency layer, and the only public path is the exactly-matched `/health`;
- [ ] How the single token and JWT coexist / switch is written into configuration with an explanation; the new tests are all green, and all assertions in the reference example pass.

## Advanced Tasks

- Permission levels: add two role levels, `admin` / `user`; a regular user accessing an admin endpoint gets a 403, with a test.
- Token refresh: the access token is short-lived, and a refresh token exchanges for a new one; when refreshing, the old refresh token is invalidated.
- Login rate limiting: the same account failing 5 times in a row is locked for a period of time, returning a clear message.

Acceptance: unauthorized access is rejected and has tests; an expired access token can be refreshed for continued use; brute-force login is rate-limited.

## Common Pitfalls

- Putting sensitive data in the payload: base64 is not encryption; anyone who gets the token can see it all.
- Not passing an algorithm allowlist: accepting `alg=none`, or using an RS256 public key as an HMAC secret, are both bypasses that have really happened.
- Storing passwords in plaintext or with a fast hash: a database dump means total defeat; a salted slow hash is the bottom line.
- Tokens that never expire: a leak means permanently valid; short expiry + refresh is the norm.
- Mixing up 401/403: clients cannot distinguish whether to log in again or give up.
- Hand-copying authentication/authorization into every route: miss one and it's a hole; the middleware/dependency layer guards uniformly, with public paths on an explicit allowlist.
- Logging tokens or putting them in error responses: a log leak equals a credential leak; auditing records only fingerprints / user ids.
- Comparing signatures/tokens with ordinary `==`: a timing side channel can guess byte by byte; always use `hmac.compare_digest`.
