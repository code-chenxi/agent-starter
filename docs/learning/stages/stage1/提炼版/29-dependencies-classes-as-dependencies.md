# 类作为依赖（清单 阶段1 29-dependencies-classes-as-dependencies）

提炼版。详细版见 `../详细版/29-dependencies-classes-as-dependencies.md`。
配套代码：`examples/stage1/29_dependencies_classes_as_dependencies.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-classes-as-dependencies/

## 一句话

**类也能作依赖：`__init__` 参数即依赖参数、注入的是实例；可调用类实例还能带配置与状态**，适合分页对象、限流器这类东西。

## 要点

- 方式一类本身作依赖：`page: Annotated[Pagination, Depends(Pagination)]`，框架用查询参数构造实例注入。
- 简写 `Annotated[Pagination, Depends()]` 省略类名，框架按类型推断，签名更干净。
- `__init__` 里照样写 `Query(0, ge=0)` 等校验，失败 422，文档自动带上参数。
- 实例字段访问有类型提示：`page.skip/page.limit`，比上一节返回 dict 更稳、好重构。
- 方式二可调用实例：`limiter = RateLimiter(max_calls=2)` 后 `Depends(limiter)`，构造时带配置、`__call__` 处理每请求。
- 实例跨请求保持状态：限流计数就是靠它；但**状态在单进程内存里**，多 worker 部署时每进程一份，正式限流要用共享存储。
- 固定配置查询同理：`FixedContentQuery("open-sesame")` 把期望值在构造时定死，`__call__` 只收请求参数。
- 选型：参数打包成对象用方式一；带配置/状态的行为用方式二；无状态纯逻辑用普通函数依赖即可。
- 类比 Spring：方式一像请求作用域 Bean，方式二像带配置的单例组件。

## 最小代码

```python
class Pagination:
    def __init__(self, skip: int = Query(0, ge=0),
                 limit: int = Query(5, ge=1, le=50)):
        self.skip = skip
        self.limit = limit

@app.get("/items/")
def list_items(page: Annotated[Pagination, Depends()]):
    return {"skip": page.skip, "limit": page.limit}

class RateLimiter:
    def __init__(self, max_calls: int):
        self.max_calls = max_calls
        self.calls = 0
    def __call__(self, request: Request):
        self.calls += 1
        if self.calls > self.max_calls:
            raise HTTPException(status_code=429, detail="rate limit exceeded")
        return self.calls
```

## 项目对照（agent-starter）

- 分页参数升级为 `Pagination` 类，会话/工具/历史列表共用，字段访问有提示。
- Agent 接口限流可用可调用类做演示版；正式版计数要放 Redis 等共享存储并按用户维度。
- 模型配置、工具注册表这类带配置的对象，适合构造时注入配置、调用时处理请求。
- 注意状态类依赖的测试隔离：计数跨用例残留，测试里要重置或新建实例。

## 自测题

1. 类作依赖时注入的是什么，参数从哪来？
2. 可调用实例依赖比普通函数多什么能力？
3. 内存限流器在多 worker 部署时有什么问题？

<details><summary>答案</summary>

1. 注入类实例，`__init__` 参数按 Query/Header 等规则从请求解析。
2. 构造时带配置、实例保持跨请求状态，`__call__` 处理每请求。
3. 每进程一份计数，总限额被放大且不准确，正式版要用共享存储。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/dependencies-classes-as-dependencies/ 下一节 30 讲子依赖与结果缓存。
