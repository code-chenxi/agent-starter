# 生命周期事件 lifespan ⭐

清单：[阶段2 21-lifespan](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/lifespan/（MIT 许可）

## 本节目标

- 能默写 lifespan 骨架并解释 yield 前后时机
- 能区分 lifespan 与 yield 依赖的粒度
- 能说出本项目接真模型时哪些东西进 lifespan、哪些不进

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 写法：`@asynccontextmanager` 包一个 async 函数，**`yield` 之前是启动逻辑，之后是关闭逻辑**，传给 `FastAPI(lifespan=...)`。
- 资源挂 `app.state.xxx`，接口里用 `request.app.state.xxx` 取；不要用全局变量硬扛（测试时难替换）。
- **旧的 `@app.on_event("startup")` 已弃用**，新代码一律 lifespan。
- 启动逻辑失败（连不上数据库）应用就不该起来——让异常往外抛，别吞掉假装健康。
- **TestClient 只有进 `with` 才触发 lifespan**，裸 `TestClient(app)` 不跑启动逻辑（详见 24-testing-lifespan）。

</details>

## 最小示例

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.llm = make_client()   # 启动
    yield
    await app.state.llm.aclose()    # 关闭

app = FastAPI(lifespan=lifespan)
```

## 项目对照（agent-starter）

第 2 周接真模型后，httpx 异步客户端应该在 lifespan 里建一个全局复用（连接池复用、统一超时），而不是 `/agent` 每次请求新建。工具注册表、提示词模板这类启动加载一次的东西也放这里。本项目现在 mock 模式无外部连接，所以还没用上——接真 API 时第一件事就是加 lifespan。

## 一问一答（自测题）

**问**：为什么模型客户端不该在每个请求里新建？
2. lifespan 里 yield 之后的代码什么时候执行？
3. 测试时接口报 `app.state` 没有某属性，先怀疑什么？

<details><summary>看答案</summary>
1. 每次新建等于每次重新建连/握手，无连接池复用，慢且容易耗尽连接。
2. 应用关闭时（服务器停机或 TestClient 退出 with）。
3. 测试没用 `with TestClient(app)`，lifespan 没跑，资源没建。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**应用启动时建一次、关闭时释放一次的资源（连接池、模型客户端、缓存），放在 lifespan 里，不要每次请求重建。**
