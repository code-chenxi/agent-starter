# 阶段 2 应用开发 · 03：认证与权限（JWT）

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套代码：`app-lab/03-auth-jwt/main.py`（纯标准库 hmac/hashlib，`python app-lab/03-auth-jwt/main.py`）。项目落点：`app/core/auth.py`；阶段 1 对应节：`../stage1/34-security.md` 至 `38-security-oauth2-jwt.md`。

> 先说清现状：本项目当前不是多用户 JWT，而是单共享 API Token——`app/core/auth.py` 的 `ApiTokenAuthMiddleware`：配置了 `AGENT_API_TOKEN` 时，除 `/health` 外所有接口要求 `Authorization: Bearer <token>`，比较用 `hmac.compare_digest` 常数时间完成，审计只记 token 指纹（`api_token_principal()`）。没有用户、角色、scope。这一节讲多用户场景的完整形态（密码哈希 + JWT + 角色授权），示例用标准库手写 HS256 JWT 理解 PyJWT 在做什么；项目要演进到多用户时，中间件位置与错误信封都不用变，换的是校验逻辑。

## 本节目标

- 分清认证（你是谁，401）与授权（你能做什么，403）；
- 密码只存加盐慢哈希，能说清为什么不能存明文/快哈希；
- 理解 JWT 三段式结构、签名防篡改、过期与算法降级攻击；
- 知道 JWT 的边界：无状态带来的撤销难、payload 不是加密；
- 能把鉴权放在中间件/依赖层统一执行，而不是每个路由手写。

## 这篇学什么

接口一旦不只自己用，就要回答两个问题：请求是谁发的（认证 authentication），这个人能不能做这件事（授权 authorization）。经典做法是登录时校验密码、发一张带签名的令牌（JWT），后续请求带令牌，服务端验签即知身份与角色，不必每次查库。FastAPI 阶段 1 的安全章讲了 OAuth2 密码模式与 JWT 的框架接法；这一节补原理与安全细节，并对照项目现有的单 Token 实现看演进路径。

| 知识点 | 要弄清的问题 | 落点 |
|---|---|---|
| 密码存储 | 为什么加盐+慢哈希，明文/ MD5 错在哪 | 示例 `hash_password/check_password`（pbkdf2）；生产用 bcrypt/argon2 |
| JWT 结构 | header.payload.signature 各装什么 | 示例 `issue_token/verify_token` ≈ PyJWT `encode/decode` |
| 验签细节 | 常数时间比较、alg 白名单、exp 检查 | 示例 `verify_token`；项目 `ApiTokenAuthMiddleware._is_authorized` |
| 401 vs 403 | 没登录与没权限为什么分开 | 示例 `require_role` 抛 `PermissionError` |
| 令牌撤销 | JWT 发出后怎样让它失效 | 短过期 + refresh token / 黑名单，见概念讲解 |
| 鉴权位置 | 中间件还是依赖，公开路径怎样处理 | 项目 `PUBLIC_PATHS = {"/health"}`、中间件顺序 |

## 概念讲解

### 密码：只存加盐慢哈希

数据库里永不存明文密码，也不能存 MD5/SHA256 这类快哈希——快意味着攻击者能每秒试几十亿次。正确做法是每用户随机盐 + 刻意慢的哈希（bcrypt、argon2，或标准库 `hashlib.pbkdf2_hmac` 高迭代次数）：盐让相同密码哈希不同、彩虹表失效，慢让暴力破解成本高到不划算。校验时用同样的盐重算并 `hmac.compare_digest` 常数时间比较，避免计时侧信道逐字节猜。示例的 `hash_password` 存 `salt.digest` 两段，`check_password` 重算比对，明文不落任何地方。

### JWT 三段式：签名防篡改，不是加密

JWT 长这样：`base64url(header).base64url(payload).base64url(signature)`。header 声明算法（`{"alg":"HS256","typ":"JWT"}`），payload 装声明（claims：`sub` 主体、`role` 角色、`iat` 签发时间、`exp` 过期时间），signature 是用服务端密钥对前两段做的 HMAC-SHA256。关键认知：payload 只是 base64 编码，任何人都能解开看——它防的是篡改（改一个字节签名就对不上），不防偷看。所以 payload 里只放身份与角色这类可公开声明，绝不放密码、密钥、敏感数据。

验签四步缺一不可（示例 `verify_token`）：拆三段并解码；算法白名单（只接受 HS256，拒绝 `alg=none` 等降级攻击——历史上真有库默认接受无签名 token）；用密钥重算签名并常数时间比较；查 `exp` 未过期。PyJWT 的 `jwt.decode(token, secret, algorithms=["HS256"])` 做的就是这四步，`algorithms` 参数必须显式传白名单，这正是防降级的关键。

### 401 与 403：认证和授权分开

没带 token、token 坏了/过期 → 401 Unauthorized（其实是「未认证」），客户端应去登录。身份确认了但角色不够 → 403 Forbidden，登录也没用。混用会让客户端写不出正确分支：401 时刷新/重登，403 时提示无权限。示例里 `verify_token` 失败对应 401，`require_role` 失败对应 403；项目单 Token 模式只有 401 一档（`app/core/errors.py` 的 `UNAUTHORIZED`），因为没有角色概念。

### 无状态的代价：撤销难

JWT 的好处是服务端不存会话、任意节点验签即可；代价是发出后难以撤销——用户改密码、被封禁，已发 token 在过期前仍然有效。常见折中：access token 短过期（分钟级）+ refresh token 长过期且可撤销（存库、可吊销）；或维护黑名单（但那就部分回到有状态了）。选型时先想清楚：你的场景需要多快的撤销？单机小应用用服务端会话（cookie + 存库）往往更简单；多服务/移动端才更需要 JWT。不要因为流行就上 JWT。

### 鉴权放哪：中间件统一把关

项目的做法值得学：`ApiTokenAuthMiddleware` 是纯 ASGI 中间件，装在限流与请求上下文之外、指标与 CORS 之内——未认证请求在读请求体之前就被拒、不消耗限流配额，CORS 预检不被拦。公开路径只有精确匹配的 `/health`（健康检查不能带 token，且它不泄露配置）。呈现的 token 与配置的 token 都不进日志；审计主体是 token 的 SHA-256 指纹截断（`api_token_principal()`），能区分轮换前后、不能反推原文。演进到 JWT 时，这套位置与纪律不变：中间件或 FastAPI 依赖里验签、把身份放进请求上下文、路由只声明所需角色。

密钥管理同理：签名密钥只从环境变量进配置（第 01 节的归口），长度足够随机，轮换时新旧密钥并行验签一段时间。密钥泄露等于任何人能伪造任意身份，这是 JWT 体系最要命的一点。

## 动手练习

1. 跑示例，把 token 的 payload 段单独 base64 解开看内容，确认「能看不能改」；再改 role 重拼，确认验签拒绝。
2. 给示例加 `aud`/`iss` 声明并在验签时校验，想清它们防什么（跨服务误用 token）。
3. 读 `app/core/auth.py` 全文，指出：公开路径、常数时间比较、指纹审计、中间件顺序各在哪，并解释为什么 `/health/`（带斜杠）不是公开路径。
4. 设计演进方案：项目从单 Token 迁到多用户 JWT，用户表放哪、登录接口形状、审批审计主体怎样从指纹换成用户 id——写成半页纸，不用写代码。

## 常见坑

- payload 放敏感数据：base64 不是加密，拿到 token 的人全能看。
- 不传算法白名单：接受 `alg=none` 或把 RS256 公钥当 HMAC 密钥，都是真实发生过的绕过。
- 密码存明文或快哈希：拖库即全军覆没；加盐慢哈希是底线。
- token 永不过期：泄露即永久有效；短过期 + refresh 是常态。
- 401/403 混用：客户端无法区分该重登还是该放弃。
- 鉴权写在每个路由里手抄：漏一个就是一个洞；中间件/依赖统一把关，公开路径显式白名单。
- 把 token 打进日志或错误响应：日志泄露等于凭证泄露；审计只记指纹/用户 id。
- 用普通 `==` 比较签名/token：计时侧信道可逐字节猜；一律 `hmac.compare_digest`。

## 验收

- [ ] 能手写并解释 JWT 三段、验签四步、算法白名单的必要性；
- [ ] 能演示篡改 payload、过期、错密钥三种拒绝；
- [ ] 密码只存加盐慢哈希，能说清盐与慢各自防什么；
- [ ] 401/403 分工明确，鉴权在中间件统一执行、公开路径最小化；
- [ ] 能说清项目当前单 Token 与多用户 JWT 的差距与演进路径；
- [ ] 示例断言全过。
