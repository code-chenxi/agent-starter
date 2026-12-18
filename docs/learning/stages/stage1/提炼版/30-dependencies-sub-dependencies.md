# 子依赖（清单 阶段1 30-dependencies-sub-dependencies）⭐

提炼版。详细版见 `../详细版/30-dependencies-sub-dependencies.md`。
配套代码：`examples/stage1/30_dependencies_sub_dependencies.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-sub-dependencies/

## 一句话

**依赖可以依赖其他依赖，链式组装出「数据库 → 当前用户 → 管理员」这类分层**；同一请求内同一依赖默认只执行一次。

## 要点

- 子依赖写法与普通依赖相同：依赖函数的参数里写 `Annotated[dict, Depends(get_db)]`，框架递归先执行内层。
- 典型链：`get_db` 提供连接，`get_current_user` 依赖它 + token 头查用户，`require_admin` 再依赖当前用户查角色。
- **401 与 403 分工**：没认证/凭证无效 401，已认证但权限不足 403，子依赖链天然分层处理。
- **结果缓存**：同一请求内多处依赖同一函数，默认只执行一次、复用结果，不会重复查库开连接。
- `Depends(get_db, use_cache=False)` 强制每次重新执行，需要新鲜连接、随机值、时间戳时才用。
- 链中任一层抛 `HTTPException`，整条链短路，接口函数不执行。
- 依赖树在文档中合并展示：子依赖的查询/请求头参数都会出现在接口的 OpenAPI 描述里。
- 分层原则：底层依赖管资源（连接、配置），中层管身份（当前用户），上层管权限（角色、配额）。
- 类比 Spring：Bean 之间互相注入是同一思想，FastAPI 是按请求执行的函数链。

## 最小代码

```python
def get_db() -> dict:
    return {"users": USERS}

def get_current_user(db: Annotated[dict, Depends(get_db)],
                     x_token: Annotated[str | None, Header()] = None) -> dict:
    user = db["users"].get(x_token or "")
    if user is None:
        raise HTTPException(status_code=401, detail="invalid token")
    return user

def require_admin(user: Annotated[dict, Depends(get_current_user)]) -> dict:
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="admin only")
    return user

@app.get("/admin")
def admin(user: Annotated[dict, Depends(require_admin)]):
    return {"hello": user["name"]}
```

## 项目对照（agent-starter）

- 将来链条：`get_settings → get_model_client → get_current_user → check_quota → /agent`，每层只管一件事。
- 工具执行权限按用户角色分层：普通用户只能用只读工具，管理员才能用写操作工具，靠子依赖拦截。
- 数据库连接依赖会被多层共用，缓存语义保证一请求一连接，不浪费也不串话。
- 测试时覆盖底层依赖（如假数据库），上层链自动用假数据，覆盖点选在最底层最省事。

## 自测题

1. 同一请求两处依赖 `get_db`，执行几次？怎么强制每次执行？
2. 401 与 403 在子依赖链里各由哪层抛？
3. 子依赖的参数会出现在接口文档里吗？

<details><summary>答案</summary>

1. 默认一次、结果复用；`use_cache=False` 强制每次执行。
2. 身份层（查不到用户）抛 401，权限层（角色不足）抛 403。
3. 会，依赖树参数合并进接口的 OpenAPI 描述。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-sub-dependencies/ 下一节 31 讲装饰器中的依赖（只校验不要返回值）。
