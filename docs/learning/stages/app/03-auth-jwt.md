# 03 认证与权限（JWT）

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套参考：`app-lab/03-auth-jwt/main.py`（纯标准库 hmac/hashlib，`python app-lab/03-auth-jwt/main.py`）。动手对象：`app/core/auth.py`、`app/core/config.py`，用户表落在第 02 篇的 repository 上。

> 本篇是任务单，不讲概念：OAuth2 与 JWT 已在阶段 1 学完（回链见下）。项目现状是单共享 API Token（`app/core/auth.py` 的 `ApiTokenAuthMiddleware`，除 `/health` 外要求 `Authorization: Bearer <token>`，常数时间比较，审计只记指纹）；本篇的任务是把它演进成多用户 JWT：加用户表、登录发 token、依赖里验签、角色授权。

## 目标

- 给 `app/` 加上多用户认证：注册、登录、JWT 签发与验签全链路跑通；
- 密码只存加盐慢哈希，签名密钥只从环境变量进配置（第 01 篇的归口）；
- 401（未认证）与 403（无权限）分工明确，鉴权统一在中间件/依赖层执行；
- 与现有单 Token 模式共存或平滑切换，`/health` 仍为唯一公开路径。

## 动手任务

在 `app/` 自己的项目上做，按顺序执行：

1. **跑参考示例**：`python app-lab/03-auth-jwt/main.py`；把示例 token 的 payload 段单独 base64 解开看内容，再改掉 role 重拼，确认验签拒绝——先亲手验证「能看不能改」。
2. **加用户表**：按第 02 篇的流程加 `users` 表（用户名唯一、密码哈希列、角色列、创建时间）与 repository 方法；密码入库前用代码示例的 `hash_password` 形状处理（生产可换 bcrypt/argon2），明文不落库、不进日志。
3. **加登录接口**：`POST /auth/register` 与 `POST /auth/login`；登录校验通过后签发 JWT（`sub`=用户 id、`role`、短过期 `exp`），签名密钥从 `Settings` 读环境变量，缺失或太短时启动失败；用户名不存在与密码错误返回同一句错误，不泄露账号是否存在。
4. **加验签依赖**：写 `get_current_user` 依赖：拆三段、算法白名单只接受 HS256、常数时间比较签名、查 `exp`（参照代码示例 `verify_token` 四步）；任一失败抛 401。把现有受保护路由挂上这个依赖，路由只声明所需角色，不手抄验签。
5. **加角色授权**：至少一个接口要求 admin 角色（参照 `require_role`）：普通用户访问返回 403，没带/带坏 token 返回 401，两种情况客户端能分开处理。
6. **处理与单 Token 的关系**：决定共存方式并写进配置（如开关选择鉴权模式），审计主体从 token 指纹换成用户 id；确认 `/health` 精确匹配仍公开、`/health/` 不是，token 与密码不出现在日志和错误响应里。
7. **补测试**：在 `tests/` 覆盖正常登录访问、篡改 payload 被拒、过期 token 被拒、错密钥被拒、`alg=none` 被拒、普通用户访问 admin 接口得 403、无 token 得 401。

## 回链原文（阶段 1 为主）

卡住时回看原文，不在本篇重复讲：

- [安全总览](../stage1/34-security.md)、[安全第一步：OAuth2 密码模式的骨架](../stage1/35-security-first-steps.md)、[获取当前用户：从 token 到用户对象](../stage1/36-security-get-current-user.md)、[简单 OAuth2：把登录校验补真](../stage1/37-security-simple-oauth2.md)、[OAuth2 与 JWT](../stage1/38-security-oauth2-jwt.md)——阶段 1 安全章全程；
- [安全进阶](../stage2/11-security.md)、[OAuth2 作用域](../stage2/12-security-oauth2-scopes.md)——角色/scope 授权的进阶接法；
- [中间件](../stage1/39-middleware.md)——现有 `ApiTokenAuthMiddleware` 的位置与顺序。

## 代码示例（任务参考）

以下代码块保留自原文配套示例/项目代码，动手时对照着改。

配套示例 `app-lab/03-auth-jwt/main.py` 节选：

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

配套示例 `app-lab/03-auth-jwt/main.py` 节选：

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

配套示例 `app-lab/03-auth-jwt/main.py` 节选：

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

配套示例 `app-lab/03-auth-jwt/main.py` 节选：

```python
def require_role(payload: dict, role: str) -> None:
    """认证（你是谁）之后是授权（你能做什么）：401 与 403 的分界。"""
    if payload.get("role") != role:
        raise PermissionError(f"需要 {role} 角色")
```

## 验收标准

- [ ] 注册→登录→带 token 访问受保护接口全链路跑通，token 过期后被拒；
- [ ] 数据库里只有加盐慢哈希，grep 代码与日志搜不到明文密码和签名密钥；
- [ ] 篡改 payload、错密钥、`alg=none` 三种伪造都被拒绝，有测试证明；
- [ ] 401 与 403 分工明确：未认证 401、角色不够 403，各有测试；
- [ ] 鉴权统一在中间件/依赖层，公开路径只有精确匹配的 `/health`；
- [ ] 单 Token 与 JWT 的共存/切换方式写进配置并有说明；新增测试全绿，参考示例断言全过。

## 进阶任务

- 权限分级：加 `admin` / `user` 两级角色，管理员接口普通用户访问返回 403，并写测试。
- Token 刷新：access token 短期有效，refresh token 换新；刷新时旧 refresh token 作废。
- 登录限流：同一账号连续失败 5 次锁定一段时间，返回明确提示。

验收：越权访问被拒且有测试；过期 access token 能刷新续用；爆破登录被限流。

## 常见坑

- payload 放敏感数据：base64 不是加密，拿到 token 的人全能看。
- 不传算法白名单：接受 `alg=none` 或把 RS256 公钥当 HMAC 密钥，都是真实发生过的绕过。
- 密码存明文或快哈希：拖库即全军覆没；加盐慢哈希是底线。
- token 永不过期：泄露即永久有效；短过期 + refresh 是常态。
- 401/403 混用：客户端无法区分该重登还是该放弃。
- 鉴权写在每个路由里手抄：漏一个就是一个洞；中间件/依赖统一把关，公开路径显式白名单。
- 把 token 打进日志或错误响应：日志泄露等于凭证泄露；审计只记指纹/用户 id。
- 用普通 `==` 比较签名/token：计时侧信道可逐字节猜；一律 `hmac.compare_digest`。
