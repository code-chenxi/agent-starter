# OAuth2 作用域

清单：[阶段2 12-security-oauth2-scopes](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/security/oauth2-scopes/（MIT 许可）

## 本节目标

- 能在 OAuth2PasswordBearer 里声明 scopes 及说明
- 能用 Security(..., scopes=[...]) 给依赖要求作用域
- 能用 SecurityScopes 在依赖里拿到所需作用域并校验 token
- 知道作用域只是表示权限的字符串并会进 OpenAPI 文档
