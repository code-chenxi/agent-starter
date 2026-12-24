# 类作为依赖

清单：[阶段1 29-dependencies-classes-as-dependencies](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-classes-as-dependencies/

## 本节目标

- 会用类本身作依赖，把一组参数打包成有类型提示的对象。
- 会用可调用类实例作带配置、带状态的依赖。
- 理解实例状态的作用域与多进程部署的限制。

## 核心要点速览

- 方式一类本身作依赖：`page: Annotated[Pagination, Depends(Pagination)]`，框架用查询参数构造实例注入。
- 简写 `Annotated[Pagination, Depends()]` 省略类名，框架按类型推断，签名更干净。
- `__init__` 里照样写 `Query(0, ge=0)` 等校验，失败 422，文档自动带上参数。
- 实例字段访问有类型提示：`page.skip/page.limit`，比上一节返回 dict 更稳、好重构。
- 方式二可调用实例：`limiter = RateLimiter(max_calls=2)` 后 `Depends(limiter)`，构造时带配置、`__call__` 处理每请求。
- 实例跨请求保持状态：限流计数就是靠它；但**状态在单进程内存里**，多 worker 部署时每进程一份，正式限流要用共享存储。
- 固定配置查询同理：`FixedContentQuery("open-sesame")` 把期望值在构造时定死，`__call__` 只收请求参数。
- 选型：参数打包成对象用方式一；带配置/状态的行为用方式二；无状态纯逻辑用普通函数依赖即可。
- 类比 Spring：方式一像请求作用域 Bean，方式二像带配置的单例组件。

## 1. 方式一：类本身作依赖

上一节分页依赖返回 dict，字段访问靠字符串键，拼错不报错。换成类：

```python
class Pagination:
    def __init__(self, skip: int = Query(0, ge=0),
                 limit: int = Query(5, ge=1, le=50)):
        self.skip = skip
        self.limit = limit

@app.get("/items/")
def list_items(page: Annotated[Pagination, Depends(Pagination)]):
    return {"skip": page.skip, "limit": page.limit}
```

- 框架把 `__init__` 当依赖函数：参数按 Query/Header 等规则解析校验，构造实例注入接口。
- 简写 `Annotated[Pagination, Depends()]` 省略重复的类名，框架按注解类型推断，推荐写法。
- 校验与文档与函数依赖一致：limit 超限 422，参数出现在 OpenAPI 描述里。
- 类里可加方法（如计算 offset、生成分页元信息），参数与行为打包在一起，比 dict 强。
- 也可用 Pydantic 模型达到类似效果（07 查询参数模型）；类依赖的优势是能写任意构造逻辑与方法。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class FixedContentQueryChecker:<br>
&nbsp;&nbsp;&nbsp;&nbsp;def __init__(self, fixed_content: str):<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;self.fixed_content = fixed_content<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">def __call__(self, q: str = &quot;&quot;):</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;return self.fixed_content in q<br>
<br>
<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">checker = FixedContentQueryChecker(&quot;bar&quot;)</span><br>
@app.get(&quot;/query-checker/&quot;)<br>
def read_query_check(fixed: Annotated[bool,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Depends(checker)</span>]): ...
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">__call__</b>：官方：类实例可调用就能作依赖，__init__ 收配置、__call__ 收请求参数</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">带配置的实例</b>：同一类不同配置造不同依赖，如限流器不同阈值</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Depends(实例)</b>：传实例不是类，状态跨请求共享要注意</span></div>
</div>
</div>

**问**：类作依赖时注入的是什么，参数从哪来？

<details><summary>看答案</summary>
注入类实例，`__init__` 参数按 Query/Header 等规则从请求解析。
</details>

## 2. 方式二：可调用实例作依赖

有些依赖需要预先配置，或要跨请求保持状态。这时构造一个带 `__call__` 的实例：

```python
class RateLimiter:
    def __init__(self, max_calls: int):
        self.max_calls = max_calls
        self.calls = 0

    def __call__(self, request: Request):
        self.calls += 1
        if self.calls > self.max_calls:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        return self.calls

limiter = RateLimiter(max_calls=2)

@app.get("/limited")
def limited(calls: Annotated[int, Depends(limiter)]):
    return {"calls": calls}
```

- `__init__` 收配置（max_calls），`__call__` 收每请求的参数（可声明 Query/Header/Request 等），返回值注入接口。
- 同一实例被所有请求共享，`self.calls` 跨请求累积——示例第 3 次调用被 429 拦下。
- 固定内容校验同理：`FixedContentQuery("open-sesame")` 构造时定死期望值，`__call__(q)` 只比对请求参数。不同接口可构造不同配置的实例复用同一类。
- 类比 Spring：方式一像请求作用域 Bean（每请求新建），方式二像带配置的单例组件（全局一份）。

**问**：可调用实例依赖比普通函数多什么能力？

<details><summary>看答案</summary>
构造时带配置、实例保持跨请求状态，`__call__` 处理每请求。
</details>

## 3. 状态作用域与部署限制

实例状态只活在当前进程内存里：

- 多 worker 部署时每进程一个实例，限流计数各算各的，总限额被放大数倍且分布不均。
- 进程重启计数清零；多机部署更谈不上共享。
- 正式限流/配额要把状态放 Redis、数据库等共享存储，并按用户/IP 维度计数；本节的内存版只适合演示与单机小工具。
- 测试隔离也要留意：计数跨用例残留会让用例互相影响，测试里重置状态或新建 app/实例。

**问**：内存限流器在多 worker 部署时有什么问题？

<details><summary>看答案</summary>
每进程一份计数，总限额被放大且不准确，正式版要用共享存储。
</details>

## 4. 选型速查

- 一组参数打包、要字段提示与方法：类本身作依赖（Pagination）。
- 带配置的行为、或需跨请求状态：可调用实例（RateLimiter、FixedContentQuery）。
- 无状态纯逻辑、简单校验：普通函数依赖（28 节）足够，别为用类而用类。
- 参数结构要进文档且字段多：也可考虑 Pydantic 参数模型（07/15/16/21 节同一思路）。

## 5. 落到 agent-starter

- 分页升级为 `Pagination` 类，会话、工具、历史记录列表共用。
- Agent 接口演示版限流用可调用类；正式版计数迁共享存储并按用户计，超限回 429 带 Retry-After（24 节）。
- 工具注册表、模型客户端这类带配置对象，构造时注入配置、作为依赖提供给接口，测试时替换成假实现。
- 状态类依赖写测试时注意隔离：每个用例新建实例或重置计数。

## 6. 常见坑

- **把请求级数据存进共享实例**：并发请求互相覆盖；共享实例只存配置与计数这类全局状态，请求数据走 `__call__` 参数与返回值。
- **内存限流上生产多 worker**：限额失真，见第 3 节。
- **`__call__` 参数忘写校验**：与函数依赖同规则，该写的 Query/Header 约束照写。
- **类依赖与模型混淆**：类依赖的 `__init__` 参数进文档，Pydantic 模型字段也进；选一即可，别叠两层。

## 总结

一句话：**类本身或可调用实例都能作依赖**。__init__ 固定配置、__call__ 处理请求，状态作用域要想清楚。

## 本章自检

- [ ] 能写 Pagination 类依赖并用 Depends() 简写注入。
- [ ] 能写带配置的可调用实例依赖并解释状态如何跨请求保持。
- [ ] 能说清内存状态在多 worker 下的问题与正式方案。
- [ ] 运行示例，确认分页、限流 429、固定查询三处断言通过。
