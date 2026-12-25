# OAuth2 作用域

清单：[阶段2 12-security-oauth2-scopes](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/security/oauth2-scopes/（MIT 许可）

## 本节目标

- 能写带 scopes 的 Security 依赖
- 分清 401/403
- 知道 scope 授予时要取交集

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **scope 是字符串权限名**：如 items:read、items:write，命名自定但要成体系
- **授予在发 token 时**：OAuth2PasswordRequestForm 的 scopes 字段带上用户申请的权限
- **校验在依赖里**：Security 声明所需 scope，依赖函数比对 token 里的 scopes
- **SecurityScopes 收集需求**：子依赖用 SecurityScopes 拿到全链路声明的 scope 集合
- **401 与 403 分工**：没登录 401，登录了但权限不够 403
- **scope 进 JWT**：把 scopes 写进 token 载荷，校验时不用查库

</details>

## 最小示例

```python
def get_user(scopes: SecurityScopes, token=Depends(oauth2)):
    payload = decode(token)
    for s in scopes.scopes:
        if s not in payload['scopes']:
            raise HTTPException(403)
    return payload['sub']
```

完整可运行示例：`examples/stage2/12_security_oauth2_scopes.py`

## 项目对照（agent-starter）

对照 agent-starter：普通用户 token 带 chat:use，管理员多带 admin:eval；评估接口声明 scopes=['admin:eval']，普通 token 调了直接 403。

## 一问一答（自测题）

**问**：scope 在哪授予？

<details><summary>看答案</summary>
发 token 时写进载荷。
</details>

**问**：权限不够返回什么码？

<details><summary>看答案</summary>
403。
</details>

**问**：SecurityScopes 干什么？

<details><summary>看答案</summary>
收集依赖链声明的所需 scope。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

Scope 是 token 的权限清单：登录时授予、接口处用 Security(..., scopes=[...]) 声明需要哪些，缺了就 403。

- 用户申请什么 scope 就给什么，不与账号权限取交集
- 权限不够返回 401，客户端误以为要重新登录
