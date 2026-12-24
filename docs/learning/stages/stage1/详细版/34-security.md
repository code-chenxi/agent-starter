# 安全总览

清单：[阶段1 34-security](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/security/

## 本节目标

- 能区分认证与授权，以及 401/403 的分工。
- 认清 OAuth2 密码模式、HTTP Bearer、API Key 三种方案的形态与选型。
- 理解框架负责解析与文档、校验逻辑自己写的边界。

## 核心要点速览

- 认证（你是谁）与授权（你能干什么）分开：先验身份得当前用户，再判权限，401 与 403 分工同 30 节。
- **OAuth2 密码模式**：`OAuth2PasswordBearer(tokenUrl="login")`，登录接口收表单发 token，后续请求带 `Authorization: Bearer <token>`，文档出现 Authorize 按钮。
- **HTTP Bearer**：`HTTPBearer()` 只解析 Bearer 头、不绑定登录流程，注入的是凭证对象，token 在 `.credentials`。
- **API Key**：`APIKeyHeader(name="X-API-Key")` 自定义头，适合服务间调用，简单但无用户身份概念。
- 方案对象本身是依赖：`token: Annotated[str, Depends(oauth2_scheme)]`，无凭证时框架自动 401 并带 `WWW-Authenticate`。
- `Security()` 与 `Depends()` 相近，但可声明 `scopes` 权限范围，进阶章节展开。
- 方案登记进 OpenAPI 的 `securitySchemes`，文档据此生成授权 UI，调用方知道怎么带凭证。
- 框架只管解析与文档，**验 token 真伪、查用户、判权限仍是你的代码**（35–38 节）。
- 密码与 token 底线：密码存慢哈希、token 有过期、传输走 HTTPS、凭证不进日志。

## 1. 先分清认证与授权

- **认证**：你是谁。凭证（密码、token、key）换身份，失败 401。
- **授权**：你能干什么。已知身份判权限，失败 403。
FastAPI 的安全工具主要解决认证的「凭证怎么带、怎么解析、文档怎么展示」，授权靠依赖链分层（30 节 require_admin 就是授权层）。
类比 Spring Security：方案声明像过滤器链配置，当前用户注入像 `@AuthenticationPrincipal`，权限判断像 `@PreAuthorize`。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
oauth2_scheme = <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">OAuth2PasswordBearer(tokenUrl=&quot;token&quot;)</span><br>
<br>
@app.get(&quot;/admin&quot;)<br>
def admin(token: Annotated[str,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">Security(oauth2_scheme, scopes=[&quot;admin&quot;])</span>]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">check_token(token)</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">OAuth2PasswordBearer</b>：官方：声明 token 从登录接口来、放 Authorization 头</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">Security + scopes</b>：需要权限范围时用 Security 代替 Depends，scopes 声明所需权限</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">自己验</b>：框架管抽取和文档，验真假、查权限是你的代码</span></div>
</div>
</div>

**问**：OAuth2PasswordBearer 与 HTTPBearer 区别？

<details><summary>看答案</summary>
前者绑定登录流程（tokenUrl）并生成文档授权 UI，后者只解析 Bearer 头。
</details>

## 2. 三种方案形态

```python
from fastapi.security import APIKeyHeader, HTTPBearer, OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")
bearer_scheme = HTTPBearer()
api_key_scheme = APIKeyHeader(name="X-API-Key")
```

- **OAuth2PasswordBearer**：OAuth2 密码模式。`tokenUrl` 指向登录接口，客户端先表单登录拿 token，再带 `Authorization: Bearer <token>` 访问。文档生成 Authorize 按钮，可在 /docs 里登录调试。
- **HTTPBearer**：只解析 Bearer 头，不绑定登录流程。注入的是 `HTTPAuthorizationCredentials` 对象，token 在 `.credentials`，scheme 在 `.scheme`。适合 token 由外部系统签发的场景。
- **APIKeyHeader**：自定义请求头传 key，适合服务间调用。简单直接，但 key 代表的是应用不是用户，没有用户身份与细粒度权限。
三者都是依赖：声明在参数里，框架先解析凭证，无凭证或格式不对自动 401 并带 `WWW-Authenticate` 头，接口函数不执行。

**问**：无凭证时谁返回 401，带什么头？

<details><summary>看答案</summary>
框架按方案自动返回 401，带 `WWW-Authenticate: Bearer`。
</details>

## 3. 框架管什么、你管什么

框架管：凭证解析、缺凭证拦截、OpenAPI `securitySchemes` 登记与文档授权 UI。示例断言了三种方案都登记进文档。
你管：token 真伪校验（签名、过期、吊销）、查用户、判权限、密码哈希存储、登录接口实现。
这条边界很重要：**用了 OAuth2PasswordBearer 不等于安全了**，它只是把 token 字符串递到你手里，验不验、怎么验全看你的代码。后续四节就是补齐这部分：35 登录发 token、36 获取当前用户、37 简单 OAuth2、38 JWT。

**问**：API Key 适合什么场景、缺什么？

<details><summary>看答案</summary>
服务间调用；缺用户身份与细粒度权限概念。
</details>

## 4. Security 与 scopes

```python
@app.get("/admin")
def admin(token: Annotated[str, Security(oauth2_scheme, scopes=["admin"])]):
    return check_token(token)
```

`Security()` 与 `Depends()` 用法相近，区别是可声明 `scopes`（权限范围，如只读、管理员），并在文档里展示。scopes 的完整用法在进阶 security-oauth2-scopes，本节先知道有这个入口。

## 5. 选型速查

- 给人用的产品、要登录态与用户身份：OAuth2 密码模式 + JWT（本清单 35–38 路线）。
- token 由公司统一身份系统签发：HTTPBearer 解析 + 自己验签。
- 服务间调用、内部工具：API Key，配合 IP 白名单与轮换机制。
- 浏览器同站应用也可用 Cookie 会话方案（进阶主题），注意 CSRF 防护。
无论哪种：传输 HTTPS、凭证有过期、密码存慢哈希（argon2/bcrypt）、凭证不进日志与 URL。

## 6. 落到 agent-starter

- 当前 `/agent` 无鉴权，只适合本地演示；对外前按 OAuth2 + JWT 路线加登录与当前用户，配额与工具权限建在身份之上。
- 若 Agent 被其他服务调用，另开 API Key 通道并限权限范围，别把用户 token 当服务凭证混用。
- 工具授权分层：只读工具登录可用，写操作工具加权限层依赖（30 节），高危工具再加确认流程。
- 本节示例的 `check_token` 是演示校验，38 节换成 JWT 验签后才是正式形态。

## 7. 常见坑

- **以为声明方案就安全**：框架只解析不校验，check 逻辑必须自己写对。
- **token 放 URL 查询串**：进日志与浏览器历史，凭证只放请求头。
- **密码明文或快速哈希存储**：必须慢哈希，登录接口还要防爆破限流。
- **401/403 混用**：没认证 401、没权限 403，客户端靠它决定跳登录还是提示无权限。
- **API Key 当用户身份**：key 泄露等于全权限，服务间 key 要可轮换、可吊销、限范围。

## 8. 后续四节路线

- 35 安全第一步：实现 `POST /login` 表单登录、发 token（先用演示 token）。
- 36 获取当前用户：把 token 换成用户对象的依赖，接口直接拿当前用户。
- 37 简单 OAuth2：补齐密码哈希校验与完整登录流程。
- 38 OAuth2 与 JWT：token 换成带签名的 JWT，验签、过期、载荷一次讲清。
本节的三种方案形态会在这条路线里逐个落地，先认形态再写实现，不跳步。
学完 38 节后回看本节选型表，应能为新项目直接拍板用哪种方案。

## 总结

一句话：**先分清认证（你是谁）和授权（你能干什么）**。框架管 token 抽取与文档，校验逻辑自己写，scopes 表达权限范围。

## 本章自检

- [ ] 能说清认证/授权区别与 401/403 分工。
- [ ] 能对比三种方案的形态与适用场景。
- [ ] 能说清框架与自己代码的安全责任边界。
- [ ] 运行示例，确认三种方案带凭证 200、无凭证拦截、文档登记三组断言通过。
