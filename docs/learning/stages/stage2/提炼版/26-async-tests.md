# 异步测试 ⭐

清单：[阶段2 26-async-tests](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/async-tests/（MIT 许可）

## 本节目标

- 能默写 AsyncClient+ASGITransport 骨架
- 知道 anyio 与 pytest-asyncio 二选一及本机现状
- 能设计本项目并发与取消两条异步用例

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 写法：`transport = httpx.ASGITransport(app=app)`，`AsyncClient(transport=..., base_url="http://test")`，请求全程 await。
- pytest 里跑 async 测试需要插件：官方推荐 anyio（`@pytest.mark.anyio` + anyio_backend fixture）或 pytest-asyncio；**本机两个都没装好对应配置，示例用 `asyncio.run` 包一层等价验证**。
- **AsyncClient 不自动触发 lifespan**，依赖启动资源的测试要手动包 `app.router.lifespan_context(app)` 或用 asgi-lifespan。
- 同步 TestClient 也能测 async 接口（它内部跑事件循环），但测不了并发行为；要测并发/取消/流式时序才必须异步测。
- 异步测试里别混同步阻塞调用，会把事件循环卡住、假装成超时。

</details>

## 最小示例

```python
transport = httpx.ASGITransport(app=app)
async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
    r = await client.get("/slow")
```

## 项目对照（agent-starter）

第 2 周 `/agent` 改 async 调模型后，普通用例继续用 TestClient 就够；但「并发 10 个请求不串话」「客户端断开后取消模型调用」这类只能异步测。示例演示了并发 gather 三个请求。装 anyio 后把示例函数改成 `@pytest.mark.anyio async def test_...` 即可进 pytest。

## 一问一答（自测题）

**问**：TestClient 能测 async 接口，为什么还要 AsyncClient？
2. ASGITransport 是干什么的？
3. 异步测试里 lifespan 谁触发？

<details><summary>看答案</summary>
1. TestClient 同步驱动，测不了并发、取消、流式时序等异步行为。
2. 把 httpx 请求直接转成 ASGI 调用打进应用，不走网络。
3. 不自动触发，要手动 lifespan_context 或 asgi-lifespan 库。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**测 async 接口用 `httpx.AsyncClient + ASGITransport`，不开端口、不起服务器，在事件循环里直接打应用。**

- 忘了 base_url 会报错；ASGITransport 没有真域名，写 http://test 占位。
- 异步测试没触发 lifespan 时症状同裸 TestClient：app.state 没东西。
