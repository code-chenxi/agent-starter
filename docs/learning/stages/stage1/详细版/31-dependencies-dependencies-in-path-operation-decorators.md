# 装饰器中的依赖

清单：[阶段1 31-dependencies-dependencies-in-path-operation-decorators](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-dependencies-in-path-operation-decorators/

## 本节目标

- 会把纯校验依赖放进装饰器 dependencies 列表。
- 理解执行顺序与短路语义，能与参数依赖正确分工。
- 会用路由器级 dependencies 给一组接口统一加校验。

## 核心要点速览

- 写法：`@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])`，列表里可放多个。
- 执行顺序：按列表顺序依次跑，任一抛 `HTTPException` 立即短路，后面的依赖与接口函数都不执行。
- 与参数依赖的区别：参数依赖把返回值注入接口；装饰器依赖返回值被丢弃，纯为副作用（校验、日志、限流）。
- **需要返回值就别放装饰器**：当前用户对象这类要用的数据，仍写参数依赖（28/30 节）。
- 依赖函数的参数规则不变：照样声明 `Header/Query`，校验失败回对应错误码，参数进 OpenAPI 文档。
- 路由器级同理：`APIRouter(prefix="/admin", dependencies=[...])`，组内接口共享校验，不必逐个声明。
- 三个层级别混：接口装饰器管单个、路由器管一组、应用全局管全部（32 节）。
- 典型用途：token/key 双头校验、IP 白名单、请求日志、维护模式开关。
- 类比 Spring：像方法上的 `@PreAuthorize` 注解，只管放行与否、不传数据。

## 1. 为什么需要装饰器依赖

有些依赖只负责放行判断：token 对不对、key 对不对、IP 在不在白名单。返回值没人用，若写成参数依赖，接口签名里会多出用不上的参数，还容易被误以为业务需要它。
装饰器写法把这类校验声明在接口头上：

```python
def verify_token(x_token: Annotated[str | None, Header()] = None):
    if x_token != "secret-token":
        raise HTTPException(status_code=403, detail="X-Token header invalid")

def verify_key(x_key: Annotated[str | None, Header()] = None):
    if x_key != "secret-key":
        raise HTTPException(status_code=403, detail="X-Key header invalid")

@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
def list_items():
    return [{"name": "item-1"}]
```

类比 Spring：像方法上的 `@PreAuthorize`，只管放行不传数据。接口签名只剩业务参数，一眼看清接口要什么。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
async def verify_token(<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">x_token: Annotated[str, Header()]</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;if x_token != &quot;fake-super-secret-token&quot;:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">raise HTTPException(status_code=400,</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;detail=&quot;X-Token header invalid&quot;)<br>
<br>
@app.get(&quot;/items/&quot;, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">dependencies=[Depends(verify_token)]</span>)<br>
async def read_items():<br>
&nbsp;&nbsp;&nbsp;&nbsp;return [{&quot;item&quot;: &quot;Foo&quot;}]
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">装饰器 dependencies</b>：官方：只执行不注入返回值，纯校验/拦截场景用它</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">抛异常短路</b>：校验不过直接抛，接口函数不执行</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">依赖参数</b>：依赖自己的参数照常从请求头取</span></div>
</div>
</div>

**问**：装饰器依赖与参数依赖的核心区别？

<details><summary>看答案</summary>
装饰器依赖返回值被丢弃、纯校验；参数依赖把返回值注入接口使用。
</details>

## 2. 执行顺序与短路

- 列表按顺序执行：先 verify_token 再 verify_key，示例验证只有 token 时被第二个依赖拦下并报 X-Key 错误。
- 任一依赖抛 `HTTPException` 立即短路：后续依赖与接口函数都不执行，错误直接返回。
- 依赖参数规则不变：Header/Query 声明、校验、进 OpenAPI 文档都照常，调用方在文档里能看到要带哪些头。
- 与参数依赖同接口并存时，框架统一解析依赖树；同一依赖多处出现仍走缓存只执行一次（30 节）。

**问**：列表里第一个依赖抛错，第二个还执行吗？

<details><summary>看答案</summary>
不执行，抛错即短路，接口函数也不执行。
</details>

## 3. 与参数依赖的分工

- **要数据**（当前用户、分页参数、数据库连接）：参数依赖，返回值注入使用。
- **只要放行**（校验、限流、日志、维护开关）：装饰器依赖，返回值丢弃。
- 拿不准时问一句：接口函数体里会用到这个值吗？会就参数，不会就装饰器。
- 反模式：装饰器依赖里把结果塞进全局变量给接口读——并发串话且隐蔽，要传数据就老老实实走参数。

**问**：路由器级 dependencies 管哪些接口？

<details><summary>看答案</summary>
该路由器下全部接口，共享同一组校验。
</details>

## 4. 路由器级依赖

一组接口共享校验时，声明在路由器上：

```python
router = APIRouter(prefix="/admin", dependencies=[Depends(verify_token)])

@router.get("/stats")
def stats():
    return {"users": 2}

app.include_router(router)
```

组内每个接口自动带上校验，新增接口不怕漏加。层级关系：应用全局（32 节）管全部，路由器管一组，接口装饰器管单个；三层可叠加，执行顺序自外向内。
这也是大型应用拆分（42 节 APIRouter）的基础：按域分路由器，每组带自己的校验与标签。

## 5. 落到 agent-starter

- 敏感操作接口（删除会话、改工具配置）加装饰器校验，业务签名不被污染。
- admin 组用路由器级依赖统一拦，配合 30 节的权限层子依赖做角色判断。
- `/agent` 若只需校验配额放行用装饰器；需要当前用户数据做个性化时用参数依赖，两者按需组合。
- 错误码保持分工一致：凭证无效与权限不足按 30 节规则，别每个依赖自创一套。

## 6. 常见坑

- **要返回值却放装饰器**：值被丢弃，接口里拿不到，改参数依赖。
- **顺序依赖没想清**：便宜的校验放前面先短路，贵的查库校验放后面，省资源。
- **路由器级与接口级重复声明同一依赖**：缓存会去重执行，但代码冗余，留一层即可。
- **把校验写成中间件硬拦所有路径**：粒度太粗，依赖分层更精确（中间件是 39 节主题）。

## 7. 文档里长什么样

装饰器依赖的参数会出现在接口的 OpenAPI 描述中：`/items/` 的文档里能看到 `X-Token` 与 `X-Key` 两个必填头，调用方照文档带头即可。
但依赖本身「为什么校验」文档不会自动说明，summary/description 里应写清所需凭证与失败码（25 节配置），避免调用方只看到头名不知道去哪拿。

## 总结

一句话：**不需要依赖返回值时，把 Depends 写进装饰器 dependencies 列表**。路由器级 dependencies 可整组接口共用校验。

## 本章自检

- [ ] 能写双头校验的装饰器依赖并验证短路顺序。
- [ ] 能说清装饰器依赖与参数依赖的分工标准。
- [ ] 能用路由器级 dependencies 保护一组接口。
- [ ] 运行示例，确认无头、单头、双头、路由器四组断言通过。
