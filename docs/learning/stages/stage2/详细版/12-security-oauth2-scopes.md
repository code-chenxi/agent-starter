# OAuth2 作用域（清单 阶段2 12-security-oauth2-scopes）

> 官方：https://fastapi.tiangolo.com/advanced/security-oauth2-scopes/
> 提炼版：`docs/learning/stages/stage2/提炼版/12-security-oauth2-scopes.md`，示例：`examples/stage2/12_security_oauth2_scopes.py`

## 这节解决什么问题

Scope 是 token 的权限清单：登录时授予、接口处用 Security(..., scopes=[...]) 声明需要哪些，缺了就 403。

对照 agent-starter：普通用户 token 带 chat:use，管理员多带 admin:eval；评估接口声明 scopes=['admin:eval']，普通 token 调了直接 403。

## 核心要点展开

- **scope 是字符串权限名**：如 items:read、items:write，命名自定但要成体系。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **授予在发 token 时**：OAuth2PasswordRequestForm 的 scopes 字段带上用户申请的权限。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **校验在依赖里**：Security 声明所需 scope，依赖函数比对 token 里的 scopes。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **SecurityScopes 收集需求**：子依赖用 SecurityScopes 拿到全链路声明的 scope 集合。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **401 与 403 分工**：没登录 401，登录了但权限不够 403。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **scope 进 JWT**：把 scopes 写进 token 载荷，校验时不用查库。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. 声明与校验

接口用 Security(get_user, scopes=['items:write']) 声明；get_user 里用 SecurityScopes 拿到所需集合，与 token 载荷比对，缺一即 403 并带 WWW-Authenticate。

```python
def get_user(scopes: SecurityScopes, token=Depends(oauth2)):
    payload = decode(token)
    for s in scopes.scopes:
        if s not in payload['scopes']:
            raise HTTPException(403)
    return payload['sub']
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 发 token 时定 scope

登录接口校验账号后，把批准的 scopes 写进 JWT。用户申请的 scope 要与账号实际权限取交集，别申请什么给什么。

```python
token = jwt.encode({'sub': user, 'scopes': granted}, SECRET)
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. scope 粒度

太粗等于没分，太细维护爆炸。按资源+动作命名（chat:use、eval:run、admin:all）通常够用。

```python
# 好: items:read / items:write
# 坏: do_everything / perm1 / perm2
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **用户申请什么 scope 就给什么，不与账号权限取交集**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **权限不够返回 401，客户端误以为要重新登录**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **scope 只声明不校验**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **scope 命名随心所欲，后期无法治理**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：普通用户 token 带 chat:use，管理员多带 admin:eval；评估接口声明 scopes=['admin:eval']，普通 token 调了直接 403。

动手顺序：先跑通示例，再把同样的写法搬到 agent-starter 的一个真实接口上，跑现有测试确认不回归，最后在清单打勾。

## 与前后节的关系

本节不是孤立技巧：往前它复用阶段1的路径操作、依赖注入与响应模型，往后它会被安全、中间件、子应用与代理部署反复用到。学的时候把接口分层想清楚——装饰器管契约、依赖管前置、函数管业务、响应管输出——后面每一节都是在某一层上做文章。

如果本节与项目当前进度暂时无关，先理解概念与坑，示例跑通即可；等真正用到时回看详细版对应小节，不要提前把复杂写法塞进主干代码。

## 验收标准

1. 不看示例，能口头讲清本节解决的问题与不用它的代价。
2. 示例独立跑通，且能解释每条断言在验证什么。
3. 能指出本节写法搬进 agent-starter 时改哪个接口、影响哪些现有测试。
4. 常见坑至少能复述两条，并知道各自的排查入口。

## 本章自检

- [ ] 能写带 scopes 的 Security 依赖
- [ ] 分清 401/403
- [ ] 知道 scope 授予时要取交集
- [ ] 示例 `examples/stage2/12_security_oauth2_scopes.py` 能独立跑通并看懂每条断言
