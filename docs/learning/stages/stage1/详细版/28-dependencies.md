# 依赖注入入门⭐

清单：[阶段1 28-dependencies](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies/

## 本节目标

- 理解依赖的执行时机：接口函数之前，返回值注入参数。
- 会写公共参数依赖、鉴权依赖、异步依赖，并用别名复用。
- 能规划 agent-starter 哪些横切逻辑该做成依赖。

## 核心要点速览

- 声明：`commons: Annotated[dict, Depends(common_params)]`，框架先跑 `common_params`，返回值填进 `commons`。
- 依赖函数的参数与接口参数同规则：可声明 `Query/Header/Path`、请求体模型、甚至其他依赖（30 节子依赖）。
- **依赖里的校验照常生效**：分页 `limit=Query(5, le=50)` 传 999 直接 422，不进接口函数。
- 鉴权依赖抛 `HTTPException(401)` 时接口函数根本不执行——拦截发生在进入业务代码之前。
- 复用靠别名：`Commons = Annotated[dict, Depends(common_params)]`，多个接口共用同一套参数定义，只写一遍。
- 依赖可以是 `async def`，内部能 await 查库、调服务；同步依赖会被放进线程池执行，不阻塞事件循环。
- 依赖的返回值类型就是注入参数类型，写清注解 IDE 才有提示；返回 dict 是演示，正式项目返回模型或对象更稳。
- 同一请求内同一依赖默认只执行一次、结果复用（30 节细讲缓存语义）。
- 类比 Spring：`@Autowired`/构造注入是容器装配，FastAPI 依赖是按请求执行的函数链，更轻、更显式。

## 1. 依赖是什么

依赖注入在 FastAPI 里没有容器、没有配置文件，就是函数：

```python
def common_params(q: str | None = None,
                  skip: int = Query(0, ge=0),
                  limit: int = Query(5, ge=1, le=50)) -> dict:
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
def list_items(commons: Annotated[dict, Depends(common_params)]):
    return ITEMS[commons["skip"]: commons["skip"] + commons["limit"]]
```

请求进来时框架先解析 `common_params` 的参数（q/skip/limit 从查询串取并校验），执行它，再把返回值填进接口的 `commons` 参数，最后才调用接口函数。
类比 Spring：`@Autowired` 是容器在启动时装配单例；FastAPI 依赖是**每个请求执行一遍的函数链**，天然适合「当前用户、分页参数、请求级会话」这类随请求变化的东西。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">async def common_parameters</span>(q: str | None = None,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;skip: int = 0, limit: int = 100):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;q&quot;: q, &quot;skip&quot;: skip, &quot;limit&quot;: limit}<br>
<br>
@app.get(&quot;/items/&quot;)<br>
async def read_items(<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">commons: Annotated[dict,</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">Depends(common_parameters)</span>]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return commons
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">依赖函数</b>：官方：依赖就是普通函数，参数规则和接口参数一样</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">Depends</b>：声明依赖，框架先执行它、把返回值注入，约等于 Spring 依赖注入</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">注入结果</b>：接口拿到的是依赖的返回值，公共参数/鉴权都靠它复用</span></div>
</div>
</div>

![FastAPI 官方文档示意图](../assets/28-dependencies-image01.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/dependencies/)（MIT 许可）</small>

**问**：依赖函数抛 HTTPException 时，接口函数还会执行吗？

<details><summary>看答案</summary>
不会，请求在进入接口函数前就被拦截返回错误。
</details>

## 2. 依赖参数与接口参数同规则

依赖函数能声明的东西和接口函数一样：`Query/Path/Header/Cookie`、请求体模型、`Request` 对象，以及其他依赖（30 节子依赖）。
校验也一样：`limit` 上限 50，传 999 在依赖阶段就 422，接口函数不执行。文档生成也一样：依赖的查询参数会出现在该接口的 OpenAPI 描述里，调用方看得到。
这意味着公共参数抽成依赖后，校验、文档、默认值全部只维护一处。

**问**：依赖里的 Query 校验失败回什么？

<details><summary>看答案</summary>
422，与接口参数校验一致。
</details>

## 3. 复用：Annotated 别名

```python
Commons = Annotated[dict, Depends(common_params)]

@app.get("/items/")
def list_items(commons: Commons): ...

@app.get("/users/")
def list_users(commons: Commons): ...
```

别名把「类型 + 依赖」打包，接口签名只剩一个词。正式项目里返回值别用裸 dict，定义一个 `Pagination` 模型或类（29 节）作返回类型，字段访问有提示、重构有保障。

**问**：多个接口共用同一套分页参数，写法上怎么复用？

<details><summary>看答案</summary>
定义依赖函数 + Annotated 别名，各接口参数引用别名即可。
</details>

## 4. 鉴权依赖：拦截在业务之前

```python
def verify_token(x_token: Annotated[str | None, Header()] = None) -> str:
    if x_token != "secret-token":
        raise HTTPException(status_code=401, detail="invalid token")
    return x_token

@app.get("/private/items/")
def private_items(token: Annotated[str, Depends(verify_token)],
                  commons: Commons):
    return {"token_ok": True, "limit": commons["limit"]}
```

- 依赖抛 `HTTPException`，请求立即返回错误，接口函数根本不执行——鉴权、限流、配额都该拦在这里，而不是每个接口开头复制一段判断。
- 依赖返回值可注入使用（如当前用户对象），也可以纯为副作用不要返回值（31 节装饰器依赖）。
- 这里 token 校验是演示写法；正式 OAuth2/JWT 在 34–38 节，机制仍是依赖注入，只是校验逻辑换成标准方案。

## 5. 异步依赖与执行方式

```python
async def get_settings() -> dict:
    return {"model": "mock", "max_tokens": 512}

@app.get("/settings")
async def settings(cfg: Annotated[dict, Depends(get_settings)]):
    return cfg
```

- `async def` 依赖在事件循环里执行，内部可 await 查库、调 HTTP 服务。
- 普通 `def` 依赖被放进线程池执行，不阻塞事件循环；但里面若做长时间 CPU 计算仍会占线程，重活应拆到后台任务。
- 同一请求内同一依赖默认只执行一次、结果在多处复用（缓存语义 30 节细讲），不必担心重复查库。

## 6. 落到 agent-starter ⭐

当前 `app.py` 接口少、逻辑直写没问题。增长后按依赖拆分：

- `get_settings`：模型名、max_tokens、超时等配置统一注入，测试时可覆盖成假配置。
- `get_current_user`：鉴权依赖，接口拿到用户对象再做配额与权限判断（36 节正式形态）。
- `common_params`：会话列表、工具清单、历史记录的分页与搜索参数共用。
- 工具执行前的配额/限流检查做成依赖，拦截在 Agent 逻辑之前，超限回 429（24 节错误码分工）。
- 接口函数因此只剩业务：取参数、调模型、执行工具、拼响应，横切逻辑全在依赖里，测试可单独测依赖、也可覆盖依赖测接口。

## 7. 常见坑

- **依赖里写重逻辑却不缓存意识**：每请求执行一遍，查库要走连接池、配置要缓存，别每次读文件。
- **返回值用裸 dict 到处传**：字段名拼错不报错，正式项目用模型/类。
- **同步依赖里做阻塞 IO 又以为不影响**：线程池有限，高并发下仍是瓶颈，IO 型依赖优先 async。
- **鉴权写在接口函数开头复制粘贴**：漏一个接口就漏一处防线，收进依赖或装饰器（31/32 节）。
- **依赖参数与接口参数同名冲突**：查询参数会合并展示，同名要确认是同一语义，否则改名。

## 总结

一句话：**Depends 把公共逻辑抽成依赖函数，框架执行并注入返回值**。鉴权、分页、配置都适合做依赖。

## 本章自检

- [ ] 能说清依赖的执行时机与返回值注入方式。
- [ ] 能写公共分页依赖 + 别名复用到两个接口。
- [ ] 能写鉴权依赖并验证无 token 时接口不执行（401）。
- [ ] 能列出 agent-starter 至少三个适合做成依赖的横切逻辑。
- [ ] 运行示例，确认分页、校验 422、鉴权拦截、异步依赖四处断言通过。
