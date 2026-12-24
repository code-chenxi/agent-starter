# 子依赖⭐

清单：[阶段1 30-dependencies-sub-dependencies](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/dependencies/sub-dependencies/

## 本节目标

- 会把依赖链式组装成分层结构（资源 → 身份 → 权限）。
- 理解同一请求内依赖结果缓存与 `use_cache=False` 的用途。
- 能区分 401/403 并在对应层抛出。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 子依赖写法与普通依赖相同：依赖函数的参数里写 `Annotated[dict, Depends(get_db)]`，框架递归先执行内层。
- 典型链：`get_db` 提供连接，`get_current_user` 依赖它 + token 头查用户，`require_admin` 再依赖当前用户查角色。
- **401 与 403 分工**：没认证/凭证无效 401，已认证但权限不足 403，子依赖链天然分层处理。
- **结果缓存**：同一请求内多处依赖同一函数，默认只执行一次、复用结果，不会重复查库开连接。
- `Depends(get_db, use_cache=False)` 强制每次重新执行，需要新鲜连接、随机值、时间戳时才用。
- 链中任一层抛 `HTTPException`，整条链短路，接口函数不执行。
- 依赖树在文档中合并展示：子依赖的查询/请求头参数都会出现在接口的 OpenAPI 描述里。
- 分层原则：底层依赖管资源（连接、配置），中层管身份（当前用户），上层管权限（角色、配额）。
- 类比 Spring：Bean 之间互相注入是同一思想，FastAPI 是按请求执行的函数链。

</details>

## 最小示例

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

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
def query_extractor(q: str | None = None):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return q<br>
<br>
def query_or_cookie_extractor(<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;q: Annotated[str, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Depends(query_extractor)</span>],<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;last_query: Annotated[str | None, Cookie()] = None):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">q or last_query</span><br>
<br>
@app.get(&quot;/items/&quot;)<br>
def read_items(final: Annotated[str,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Depends(query_or_cookie_extractor)</span>]): ...
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">子依赖</b>：官方：依赖的参数里再写 Depends，框架递归解析整棵依赖树</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">分层组合</b>：下层抽取、上层组合，鉴权链就是这么叠的</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">接口只声明顶层</b>：同一依赖一请求内默认只执行一次，结果缓存复用</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 将来链条：`get_settings → get_model_client → get_current_user → check_quota → /agent`，每层只管一件事。
- 工具执行权限按用户角色分层：普通用户只能用只读工具，管理员才能用写操作工具，靠子依赖拦截。
- 数据库连接依赖会被多层共用，缓存语义保证一请求一连接，不浪费也不串话。
- 测试时覆盖底层依赖（如假数据库），上层链自动用假数据，覆盖点选在最底层最省事。

## 增补：一问一答（自测题）

1. 同一请求两处依赖 `get_db`，执行几次？怎么强制每次执行？
   <details><summary>看答案</summary>
   默认一次、结果复用；`use_cache=False` 强制每次执行。
   </details>
2. 401 与 403 在子依赖链里各由哪层抛？
   <details><summary>看答案</summary>
   身份层（查不到用户）抛 401，权限层（角色不足）抛 403。
   </details>
3. 子依赖的参数会出现在接口文档里吗？
   <details><summary>看答案</summary>
   会，依赖树参数合并进接口的 OpenAPI 描述。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**依赖可以套依赖，框架递归解析**。同一依赖一请求只执行一次（use_cache 可关），分层做鉴权链。

## 延伸

下一节 31 讲装饰器中的依赖（只校验不要返回值）。
