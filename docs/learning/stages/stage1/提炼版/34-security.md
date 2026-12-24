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

## 最小示例

```python
from fastapi.security import APIKeyHeader, HTTPBearer, OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")
bearer_scheme = HTTPBearer()
api_key_scheme = APIKeyHeader(name="X-API-Key")

@app.get("/me/oauth2")
def me_oauth2(token: Annotated[str, Depends(oauth2_scheme)]):
    return check_token(token)   # 校验逻辑自己写，38 节换 JWT

@app.get("/me/api-key")
def me_api_key(key: Annotated[str, Depends(api_key_scheme)]):
    ...
```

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

## 项目对照（agent-starter）

- Agent 服务给人用选 OAuth2 密码模式 + JWT（35–38 节路线），给其他服务调用可加 API Key 通道。
- 当前 `/agent` 无鉴权，正式部署前必须加；先按本节选型，再逐节落地登录、当前用户、JWT。
- 工具权限（只读/写操作）是授权层，建在认证之上用子依赖实现（30 节）。
- 类比 Spring Security：方案声明像 `SecurityFilterChain` 配置，依赖注入像 `@AuthenticationPrincipal` 取当前用户。

## 增补：一问一答（自测题）

1. OAuth2PasswordBearer 与 HTTPBearer 区别？
   <details><summary>看答案</summary>
   前者绑定登录流程（tokenUrl）并生成文档授权 UI，后者只解析 Bearer 头。
   </details>
2. 无凭证时谁返回 401，带什么头？
   <details><summary>看答案</summary>
   框架按方案自动返回 401，带 `WWW-Authenticate: Bearer`。
   </details>
3. API Key 适合什么场景、缺什么？
   <details><summary>看答案</summary>
   服务间调用；缺用户身份与细粒度权限概念。
   </details>

## 增补：动手任务

1. 按官方路线图列出本节后面四节各解决什么问题。
2. 在 /docs 里找到 Authorize 按钮位置（先不用登录）。

## 总结

一句话：**先分清认证（你是谁）和授权（你能干什么）**。框架管 token 抽取与文档，校验逻辑自己写，scopes 表达权限范围。

## 延伸

下一节 35 实现 OAuth2 登录发 token。
