# 依赖注入入门（清单 阶段1 28-dependencies）⭐

详细版。提炼版见 `../提炼版/28-dependencies.md`。
配套代码：`examples/stage1/28_dependencies.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/dependencies/

## 学习目标

- 理解依赖的执行时机：接口函数之前，返回值注入参数。
- 会写公共参数依赖、鉴权依赖、异步依赖，并用别名复用。
- 能规划 agent-starter 哪些横切逻辑该做成依赖。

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

## 2. 依赖参数与接口参数同规则

依赖函数能声明的东西和接口函数一样：`Query/Path/Header/Cookie`、请求体模型、`Request` 对象，以及其他依赖（30 节子依赖）。
校验也一样：`limit` 上限 50，传 999 在依赖阶段就 422，接口函数不执行。文档生成也一样：依赖的查询参数会出现在该接口的 OpenAPI 描述里，调用方看得到。
这意味着公共参数抽成依赖后，校验、文档、默认值全部只维护一处。

## 3. 复用：Annotated 别名

```python
Commons = Annotated[dict, Depends(common_params)]

@app.get("/items/")
def list_items(commons: Commons): ...

@app.get("/users/")
def list_users(commons: Commons): ...
```

别名把「类型 + 依赖」打包，接口签名只剩一个词。正式项目里返回值别用裸 dict，定义一个 `Pagination` 模型或类（29 节）作返回类型，字段访问有提示、重构有保障。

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

## 本章自检

- [ ] 能说清依赖的执行时机与返回值注入方式。
- [ ] 能写公共分页依赖 + 别名复用到两个接口。
- [ ] 能写鉴权依赖并验证无 token 时接口不执行（401）。
- [ ] 能列出 agent-starter 至少三个适合做成依赖的横切逻辑。
- [ ] 运行示例，确认分页、校验 422、鉴权拦截、异步依赖四处断言通过。

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies/
