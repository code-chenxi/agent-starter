# 依赖注入入门（清单 阶段1 28-dependencies）⭐

提炼版。详细版见 `../详细版/28-dependencies.md`。
配套代码：`examples/stage1/28_dependencies.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/dependencies/

## 一句话

**依赖就是一个普通函数，框架在调用接口前先执行它、把返回值注入参数**；公共参数、鉴权、配置都靠它复用。

## 要点

- 声明：`commons: Annotated[dict, Depends(common_params)]`，框架先跑 `common_params`，返回值填进 `commons`。
- 依赖函数的参数与接口参数同规则：可声明 `Query/Header/Path`、请求体模型、甚至其他依赖（30 节子依赖）。
- **依赖里的校验照常生效**：分页 `limit=Query(5, le=50)` 传 999 直接 422，不进接口函数。
- 鉴权依赖抛 `HTTPException(401)` 时接口函数根本不执行——拦截发生在进入业务代码之前。
- 复用靠别名：`Commons = Annotated[dict, Depends(common_params)]`，多个接口共用同一套参数定义，只写一遍。
- 依赖可以是 `async def`，内部能 await 查库、调服务；同步依赖会被放进线程池执行，不阻塞事件循环。
- 依赖的返回值类型就是注入参数类型，写清注解 IDE 才有提示；返回 dict 是演示，正式项目返回模型或对象更稳。
- 同一请求内同一依赖默认只执行一次、结果复用（30 节细讲缓存语义）。
- 类比 Spring：`@Autowired`/构造注入是容器装配，FastAPI 依赖是按请求执行的函数链，更轻、更显式。

## 最小代码

```python
def common_params(q: str | None = None,
                  skip: int = Query(0, ge=0),
                  limit: int = Query(5, ge=1, le=50)) -> dict:
    return {"q": q, "skip": skip, "limit": limit}

Commons = Annotated[dict, Depends(common_params)]

@app.get("/items/")
def list_items(commons: Commons):
    return ITEMS[commons["skip"]: commons["skip"] + commons["limit"]]

def verify_token(x_token: Annotated[str | None, Header()] = None):
    if x_token != "secret-token":
        raise HTTPException(status_code=401, detail="invalid token")
    return x_token
```

## 项目对照（agent-starter）

- 将来每个接口都要的「当前用户、配额检查、模型配置」都做成依赖，接口函数只写业务。
- 工具清单、会话列表的分页参数抽成公共依赖，避免每处复制 skip/limit 定义。
- 鉴权依赖是安全章节的地基：先学会注入，35 节起把 verify_token 换成 OAuth2 正式实现。
- 测试时可覆盖依赖（阶段2 testing-dependencies），把真实鉴权/模型换成假实现，接口测试不依赖外部服务。

## 自测题

1. 依赖函数抛 HTTPException 时，接口函数还会执行吗？
2. 依赖里的 Query 校验失败回什么？
3. 多个接口共用同一套分页参数，写法上怎么复用？

<details><summary>答案</summary>

1. 不会，请求在进入接口函数前就被拦截返回错误。
2. 422，与接口参数校验一致。
3. 定义依赖函数 + Annotated 别名，各接口参数引用别名即可。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies/
下一节 29 讲类作为依赖，30 讲依赖套依赖。
