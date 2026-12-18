# 类作为依赖（清单 阶段1 29-dependencies-classes-as-dependencies）

详细版。提炼版见 `../提炼版/29-dependencies-classes-as-dependencies.md`。
配套代码：`examples/stage1/29_dependencies_classes_as_dependencies.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-classes-as-dependencies/

## 学习目标

- 会用类本身作依赖，把一组参数打包成有类型提示的对象。
- 会用可调用类实例作带配置、带状态的依赖。
- 理解实例状态的作用域与多进程部署的限制。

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

## 3. 状态作用域与部署限制

实例状态只活在当前进程内存里：

- 多 worker 部署时每进程一个实例，限流计数各算各的，总限额被放大数倍且分布不均。
- 进程重启计数清零；多机部署更谈不上共享。
- 正式限流/配额要把状态放 Redis、数据库等共享存储，并按用户/IP 维度计数；本节的内存版只适合演示与单机小工具。
- 测试隔离也要留意：计数跨用例残留会让用例互相影响，测试里重置状态或新建 app/实例。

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

## 本章自检

- [ ] 能写 Pagination 类依赖并用 Depends() 简写注入。
- [ ] 能写带配置的可调用实例依赖并解释状态如何跨请求保持。
- [ ] 能说清内存状态在多 worker 下的问题与正式方案。
- [ ] 运行示例，确认分页、限流 429、固定查询三处断言通过。

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-classes-as-dependencies/
