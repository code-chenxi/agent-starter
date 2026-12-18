# 安全总览（清单 阶段1 34-security）

提炼版。详细版见 `../详细版/34-security.md`。
配套代码：`examples/stage1/34_security.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/security/

## 一句话

**FastAPI 安全是「方案声明 + 依赖注入」：先声明用哪种认证方案，框架负责解析凭证与生成文档，校验逻辑仍是你写**；本节只认形态，后续四节落地。

## 要点

- 认证（你是谁）与授权（你能干什么）分开：先验身份得当前用户，再判权限，401 与 403 分工同 30 节。
- **OAuth2 密码模式**：`OAuth2PasswordBearer(tokenUrl="login")`，登录接口收表单发 token，后续请求带 `Authorization: Bearer <token>`，文档出现 Authorize 按钮。
- **HTTP Bearer**：`HTTPBearer()` 只解析 Bearer 头、不绑定登录流程，注入的是凭证对象，token 在 `.credentials`。
- **API Key**：`APIKeyHeader(name="X-API-Key")` 自定义头，适合服务间调用，简单但无用户身份概念。
- 方案对象本身是依赖：`token: Annotated[str, Depends(oauth2_scheme)]`，无凭证时框架自动 401 并带 `WWW-Authenticate`。
- `Security()` 与 `Depends()` 相近，但可声明 `scopes` 权限范围，进阶章节展开。
- 方案登记进 OpenAPI 的 `securitySchemes`，文档据此生成授权 UI，调用方知道怎么带凭证。
- 框架只管解析与文档，**验 token 真伪、查用户、判权限仍是你的代码**（35–38 节）。
- 密码与 token 底线：密码存慢哈希、token 有过期、传输走 HTTPS、凭证不进日志。

## 最小代码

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

## 项目对照（agent-starter）

- Agent 服务给人用选 OAuth2 密码模式 + JWT（35–38 节路线），给其他服务调用可加 API Key 通道。
- 当前 `/agent` 无鉴权，正式部署前必须加；先按本节选型，再逐节落地登录、当前用户、JWT。
- 工具权限（只读/写操作）是授权层，建在认证之上用子依赖实现（30 节）。
- 类比 Spring Security：方案声明像 `SecurityFilterChain` 配置，依赖注入像 `@AuthenticationPrincipal` 取当前用户。

## 自测题

1. OAuth2PasswordBearer 与 HTTPBearer 区别？
2. 无凭证时谁返回 401，带什么头？
3. API Key 适合什么场景、缺什么？

<details><summary>答案</summary>

1. 前者绑定登录流程（tokenUrl）并生成文档授权 UI，后者只解析 Bearer 头。
2. 框架按方案自动返回 401，带 `WWW-Authenticate: Bearer`。
3. 服务间调用；缺用户身份与细粒度权限概念。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/security/ 下一节 35 实现 OAuth2 登录发 token。
