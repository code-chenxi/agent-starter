# 子依赖⭐

清单：[阶段1 30-dependencies-sub-dependencies](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-sub-dependencies/

## 本节目标

- 会把依赖链式组装成分层结构（资源 → 身份 → 权限）。
- 理解同一请求内依赖结果缓存与 `use_cache=False` 的用途。
- 能区分 401/403 并在对应层抛出。

## 核心要点速览

- 子依赖写法与普通依赖相同：依赖函数的参数里写 `Annotated[dict, Depends(get_db)]`，框架递归先执行内层。
- 典型链：`get_db` 提供连接，`get_current_user` 依赖它 + token 头查用户，`require_admin` 再依赖当前用户查角色。
- **401 与 403 分工**：没认证/凭证无效 401，已认证但权限不足 403，子依赖链天然分层处理。
- **结果缓存**：同一请求内多处依赖同一函数，默认只执行一次、复用结果，不会重复查库开连接。
- `Depends(get_db, use_cache=False)` 强制每次重新执行，需要新鲜连接、随机值、时间戳时才用。
- 链中任一层抛 `HTTPException`，整条链短路，接口函数不执行。
- 依赖树在文档中合并展示：子依赖的查询/请求头参数都会出现在接口的 OpenAPI 描述里。
- 分层原则：底层依赖管资源（连接、配置），中层管身份（当前用户），上层管权限（角色、配额）。
- 类比 Spring：Bean 之间互相注入是同一思想，FastAPI 是按请求执行的函数链。

## 1. 依赖套依赖

依赖函数的参数同样可以是依赖，框架递归解析整棵依赖树，自底向上执行：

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

接口只声明最上层 `require_admin`，框架自动先跑 `get_db`、再 `get_current_user`、最后 `require_admin`。
类比 Spring：Bean 互相注入组装对象图；FastAPI 是按请求执行的函数链，每层可抛错短路整条链。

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

**问**：同一请求两处依赖 `get_db`，执行几次？怎么强制每次执行？

<details><summary>看答案</summary>
默认一次、结果复用；`use_cache=False` 强制每次执行。
</details>

## 2. 分层原则与 401/403

- **资源层**（`get_db`、配置、模型客户端）：提供基础设施，不关心谁在调用。
- **身份层**（`get_current_user`）：凭证换用户，查不到抛 **401**（不知道你是谁）。
- **权限层**（`require_admin`、配额检查）：已知身份判资格，不足抛 **403**（知道你是谁但不许）。
示例验证：lin 访问 `/admin` 得 403，无 token 访问 `/me` 得 401。分层让错误码语义天然正确，不必在接口里写嵌套判断。
每层只依赖下一层、不跨层乱抓，链才好测：测权限层时覆盖身份层返回假用户即可。

**问**：401 与 403 在子依赖链里各由哪层抛？

<details><summary>看答案</summary>
身份层（查不到用户）抛 401，权限层（角色不足）抛 403。
</details>

## 3. 结果缓存：一请求一执行

同一请求内多处依赖同一函数，框架默认只执行一次并复用结果。示例用计数器验证：`/both` 同时依赖 `get_db` 与 `get_current_user`（内部也依赖 `get_db`），`get_db` 只跑了一次。
这对开连接、查用户这类操作至关重要：不必担心声明处多了就重复查库。
需要每次新鲜结果时显式关缓存：

```python
@app.get("/fresh")
def fresh(a: Annotated[dict, Depends(get_db, use_cache=False)],
          b: Annotated[dict, Depends(get_db, use_cache=False)]):
    return {"a": a["conn_id"], "b": b["conn_id"]}  # 两次执行，id 不同
```

适用：随机值、时间戳、必须独立的连接。默认开缓存是正确选择，关缓存要有明确理由。

**问**：子依赖的参数会出现在接口文档里吗？

<details><summary>看答案</summary>
会，依赖树参数合并进接口的 OpenAPI 描述。
</details>

## 4. 文档与参数合并

依赖树的参数（查询、请求头等）合并进接口的 OpenAPI 描述：`/admin` 文档里能看到 `X-Token` 头，尽管接口函数签名里没有它。
好处是调用方看文档就知道要带什么；代价是依赖链深时参数来源不直观，命名要自解释，冲突的同名参数要确认语义一致。

## 5. 落到 agent-starter ⭐

规划中的依赖链：

- `get_settings`（资源层）：模型名、超时、配额上限等配置。
- `get_model_client` 依赖 settings：构造模型客户端，测试时覆盖成 mock。
- `get_current_user` 依赖数据库 + token：身份层，36 节正式形态。
- `check_quota` 依赖当前用户：权限层，超限 429 拦在调用模型之前，省钱也省时。
- 工具权限分层：只读工具普通用户可用，写操作工具走 `require_admin` 同类依赖，Agent 执行前先过权限层。
接口函数最终只声明最上层依赖，业务代码拿到的是已校验的用户与客户端，不再重复样板判断。

## 6. 常见坑

- **链太深**：五六层以上排查困难，能合并的相邻层合并，保持资源/身份/权限三层左右。
- **底层依赖做重活又关缓存**：每请求重复查库开连接，性能悄悄崩。
- **401/403 混抛**：身份问题抛 403 会让客户端误判，严格按层分工。
- **依赖里存请求级状态到全局**：并发串话，状态走返回值传递。
- **同名参数语义不同**：依赖树合并参数时冲突，改名区分。

## 总结

一句话：**依赖可以套依赖，框架递归解析**。同一依赖一请求只执行一次（use_cache 可关），分层做鉴权链。

## 本章自检

- [ ] 能默写 get_db → get_current_user → require_admin 三层链。
- [ ] 能用计数器验证缓存只执行一次，并说清 use_cache=False 的适用场景。
- [ ] 能说清 401/403 各在哪层抛。
- [ ] 运行示例，确认身份、权限、缓存、关缓存四组断言通过。
