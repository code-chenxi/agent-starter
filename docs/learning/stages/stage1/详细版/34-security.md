# 安全总览

清单：[阶段1 34-security](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/security/

## 本节目标

- 能区分认证与授权，以及 401/403 的分工。
- 认清 OAuth2 密码模式、HTTP Bearer、API Key 三种方案的形态与选型。
- 理解框架负责解析与文档、校验逻辑自己写的边界。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 认证（你是谁）与授权（你能干什么）分开：先验身份得当前用户，再判权限，401 与 403 分工同 30 节。
- **OAuth2 密码模式**：`OAuth2PasswordBearer(tokenUrl="login")`，登录接口收表单发 token，后续请求带 `Authorization: Bearer <token>`，文档出现 Authorize 按钮。
- **HTTP Bearer**：`HTTPBearer()` 只解析 Bearer 头、不绑定登录流程，注入的是凭证对象，token 在 `.credentials`。
- **API Key**：`APIKeyHeader(name="X-API-Key")` 自定义头，适合服务间调用，简单但无用户身份概念。
- 方案对象本身是依赖：`token: Annotated[str, Depends(oauth2_scheme)]`，无凭证时框架自动 401 并带 `WWW-Authenticate`。
- `Security()` 与 `Depends()` 相近，但可声明 `scopes` 权限范围，进阶章节展开。
- 方案登记进 OpenAPI 的 `securitySchemes`，文档据此生成授权 UI，调用方知道怎么带凭证。
- 框架只管解析与文档，**验 token 真伪、查用户、判权限仍是你的代码**（35–38 节）。
- 密码与 token 底线：密码存慢哈希、token 有过期、传输走 HTTPS、凭证不进日志。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

有许多方法可以处理安全性、身份认证和授权等问题。

而且这通常是一个复杂而「困难」的话题。

在许多框架和系统中，仅处理安全性和身份认证就会花费大量的精力和代码（在许多情况下，可能占编写的所有代码的 50％ 或更多）。

**FastAPI** 提供了多种工具，可帮助你以标准的方式轻松、快速地处理**安全性**，而无需研究和学习所有的安全规范。

但首先，让我们来看一些小的概念。

### 赶时间 { #in-a-hurry }

如果你不关心这些术语，而只需要*立即*通过基于用户名和密码的身份认证来增加安全性，请跳转到接下来的章节。

### OAuth2 { #oauth2 }

OAuth2是一个规范，它定义了几种处理身份认证和授权的方法。

它是一个相当广泛的规范，涵盖了一些复杂的使用场景。

它包括了使用「第三方」进行身份认证的方法。

这就是所有带有「使用 Facebook，Google，X (Twitter)，GitHub 登录」的系统背后所使用的机制。

#### OAuth 1 { #oauth-1 }

有一个 OAuth 1，它与 OAuth2 完全不同，并且更为复杂，因为它直接包含了有关如何加密通信的规范。

如今它已经不是很流行，没有被广泛使用了。

OAuth2 没有指定如何加密通信，它期望你为应用程序使用 HTTPS 进行通信。

> **提示：提示**
>
>
> 在有关**部署**的章节中，你将了解如何使用 Traefik 和 Let's Encrypt 免费设置 HTTPS。
>

### OpenID Connect { #openid-connect }

OpenID Connect 是另一个基于 **OAuth2** 的规范。

它只是扩展了 OAuth2，并明确了一些在 OAuth2 中相对模糊的内容，以尝试使其更具互操作性。

例如，Google 登录使用 OpenID Connect（底层使用OAuth2）。

但是 Facebook 登录不支持 OpenID Connect。它具有自己的 OAuth2 风格。

#### OpenID（非「OpenID Connect」） { #openid-not-openid-connect }

还有一个「OpenID」规范。它试图解决与 **OpenID Connect** 相同的问题，但它不是基于 OAuth2。

因此，它是一个完整的附加系统。

如今它已经不是很流行，没有被广泛使用了。

### OpenAPI { #openapi }

OpenAPI（以前称为 Swagger）是用于构建 API 的开放规范（现已成为 Linux Foundation 的一部分）。

**FastAPI** 基于 **OpenAPI**。

这就是使多个自动交互式文档界面，代码生成等成为可能的原因。

OpenAPI 有一种定义多个安全「方案」的方法。

通过使用它们，你可以利用所有这些基于标准的工具，包括这些交互式文档系统。

OpenAPI 定义了以下安全方案：

* `apiKey`：一个特定于应用程序的密钥，可以来自：
    * 查询参数。
    * 请求头。
    * cookie。
* `http`：标准的 HTTP 身份认证系统，包括：
    * `bearer`: 一个值为 `Bearer ` 加令牌字符串的 `Authorization` 请求头。这是从 OAuth2 继承的。
    * HTTP Basic 认证方式。
    * HTTP Digest，等等。
* `oauth2`：所有的 OAuth2 处理安全性的方式（称为「流程」）。
    *以下几种流程适合构建 OAuth 2.0 身份认证的提供者（例如 Google，Facebook，X (Twitter)，GitHub 等）：
        * `implicit`
        * `clientCredentials`
        * `authorizationCode`
    * 但是有一个特定的「流程」可以完美地用于直接在同一应用程序中处理身份认证：
        * `password`：接下来的几章将介绍它的示例。
* `openIdConnect`：提供了一种定义如何自动发现 OAuth2 身份认证数据的方法。
    * 此自动发现机制是 OpenID Connect 规范中定义的内容。

> **提示：提示**
>
>
> 集成其他身份认证/授权提供者（例如Google，Facebook，X (Twitter)，GitHub等）也是可能的，而且较为容易。
>
> 最复杂的问题是创建一个像这样的身份认证/授权提供程序，但是 **FastAPI** 为你提供了轻松完成任务的工具，同时为你解决了重活。
>

### **FastAPI** 实用工具 { #fastapi-utilities }

FastAPI 在 `fastapi.security` 模块中为每个安全方案提供了几种工具，这些工具简化了这些安全机制的使用方法。

在接下来的章节中，你将看到如何使用 **FastAPI** 所提供的这些工具为你的 API 增加安全性。

而且你还将看到它如何自动地被集成到交互式文档系统中。

## 增补：标注图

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

## 增补：一问一答

**问**：OAuth2PasswordBearer 与 HTTPBearer 区别？

<details><summary>看答案</summary>
前者绑定登录流程（tokenUrl）并生成文档授权 UI，后者只解析 Bearer 头。
</details>

**问**：无凭证时谁返回 401，带什么头？

<details><summary>看答案</summary>
框架按方案自动返回 401，带 `WWW-Authenticate: Bearer`。
</details>

**问**：API Key 适合什么场景、缺什么？

<details><summary>看答案</summary>
服务间调用；缺用户身份与细粒度权限概念。
</details>

## 增补：项目对照（agent-starter）

- 当前 `/agent` 无鉴权，只适合本地演示；对外前按 OAuth2 + JWT 路线加登录与当前用户，配额与工具权限建在身份之上。
- 若 Agent 被其他服务调用，另开 API Key 通道并限权限范围，别把用户 token 当服务凭证混用。
- 工具授权分层：只读工具登录可用，写操作工具加权限层依赖（30 节），高危工具再加确认流程。
- 本节示例的 `check_token` 是演示校验，38 节换成 JWT 验签后才是正式形态。

## 增补：动手任务

1. 按官方路线图列出本节后面四节各解决什么问题。
2. 在 /docs 里找到 Authorize 按钮位置（先不用登录）。

## 总结

一句话：**先分清认证（你是谁）和授权（你能干什么）**。框架管 token 抽取与文档，校验逻辑自己写，scopes 表达权限范围。

## 本章自检

- [ ] 能说清认证/授权区别与 401/403 分工。
- [ ] 能对比三种方案的形态与适用场景。
- [ ] 能说清框架与自己代码的安全责任边界。
- [ ] 运行示例，确认三种方案带凭证 200、无凭证拦截、文档登记三组断言通过。
