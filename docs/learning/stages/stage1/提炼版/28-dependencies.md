# 依赖注入入门⭐

清单：[阶段1 28-dependencies](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/dependencies/

## 本节目标

- 理解依赖的执行时机：接口函数之前，返回值注入参数。
- 会写公共参数依赖、鉴权依赖、异步依赖，并用别名复用。
- 能规划 agent-starter 哪些横切逻辑该做成依赖。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 声明：`commons: Annotated[dict, Depends(common_params)]`，框架先跑 `common_params`，返回值填进 `commons`。
- 依赖函数的参数与接口参数同规则：可声明 `Query/Header/Path`、请求体模型、甚至其他依赖（30 节子依赖）。
- **依赖里的校验照常生效**：分页 `limit=Query(5, le=50)` 传 999 直接 422，不进接口函数。
- 鉴权依赖抛 `HTTPException(401)` 时接口函数根本不执行——拦截发生在进入业务代码之前。
- 复用靠别名：`Commons = Annotated[dict, Depends(common_params)]`，多个接口共用同一套参数定义，只写一遍。
- 依赖可以是 `async def`，内部能 await 查库、调服务；同步依赖会被放进线程池执行，不阻塞事件循环。
- 依赖的返回值类型就是注入参数类型，写清注解 IDE 才有提示；返回 dict 是演示，正式项目返回模型或对象更稳。
- 同一请求内同一依赖默认只执行一次、结果复用（30 节细讲缓存语义）。
- 类比 Spring：`@Autowired`/构造注入是容器装配，FastAPI 依赖是按请求执行的函数链，更轻、更显式。

</details>

## 最小示例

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

## 项目对照（agent-starter）

- 将来每个接口都要的「当前用户、配额检查、模型配置」都做成依赖，接口函数只写业务。
- 工具清单、会话列表的分页参数抽成公共依赖，避免每处复制 skip/limit 定义。
- 鉴权依赖是安全章节的地基：先学会注入，35 节起把 verify_token 换成 OAuth2 正式实现。
- 测试时可覆盖依赖（阶段2 testing-dependencies），把真实鉴权/模型换成假实现，接口测试不依赖外部服务。

## 增补：一问一答（自测题）

1. 依赖函数抛 HTTPException 时，接口函数还会执行吗？
   <details><summary>看答案</summary>
   不会，请求在进入接口函数前就被拦截返回错误。
   </details>
2. 依赖里的 Query 校验失败回什么？
   <details><summary>看答案</summary>
   422，与接口参数校验一致。
   </details>
3. 多个接口共用同一套分页参数，写法上怎么复用？
   <details><summary>看答案</summary>
   定义依赖函数 + Annotated 别名，各接口参数引用别名即可。
   </details>

## 增补：动手任务

1. 写一个公共查询参数依赖，挂到两个接口上验证复用。
2. 在依赖里故意抛 HTTPException，看接口是否还执行。

## 总结

一句话：**Depends 把公共逻辑抽成依赖函数，框架执行并注入返回值**。鉴权、分页、配置都适合做依赖。

## 延伸

下一节 29 讲类作为依赖，30 讲依赖套依赖。
