# HTTP 基本认证

清单：[阶段2 13-security-http-basic-auth](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/security/http-basic-auth/（MIT 许可）

## 本节目标

- 能用 HTTPBasic 依赖拿到 HTTPBasicCredentials
- 知道无凭证或凭证错误时返 401 并带 WWW-Authenticate: Basic
- 会用 secrets.compare_digest 校验用户名密码防时差攻击
- 知道非 ASCII 凭证要先 UTF-8 编码成 bytes 再比较
