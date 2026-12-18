# 异步测试 ⭐（清单 阶段2 26-async-tests）

官方：https://fastapi.tiangolo.com/advanced/async-tests/
示例：`examples/stage2/26_async_tests.py`

## 1. 为什么需要异步测试
同步 TestClient 内部自己跑事件循环，async 接口照样能测，大多数用例够用。但它把异步世界压成同步调用，测不了：多个请求并发时状态串不串、客户端断开后服务端任务有没有取消、流式响应逐块到达的时序、超时与重试的真实时间行为。这些正是 Agent 应用最容易出问题的地方，所以需要能在事件循环里直接发请求的异步客户端。

## 2. 基本写法
```python
import httpx

transport = httpx.ASGITransport(app=app)
async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
    r = await client.get("/slow")
    assert r.json() == {"reply": "done"}
```
- ASGITransport 把 httpx 请求翻译成 ASGI 调用，直接打进应用，不开端口、不走网络。
- base_url 必须给（没有真域名，用 http://test 占位），否则 httpx 不知道拼相对路径。
- 用 async with 管理客户端生命周期，退出时关连接池。
对照 Java：相当于不用起服务器的 MockMvc 异步版，只是这里是真事件循环、真并发。

## 3. 在 pytest 里跑
pytest 本身不直接跑 async def 测试函数，需要插件二选一：
- **anyio**（官方文档主推）：`@pytest.mark.anyio` 标记，再提供 anyio_backend fixture 返回 "asyncio"。好处是同一套测试也能跑 trio。
- **pytest-asyncio**：`@pytest.mark.asyncio`，社区常用，注意其模式配置（strict/auto）与版本差异。
本机环境 anyio 已装（Starlette 依赖带入）、pytest-asyncio 未装，示例为保证开箱可跑，用 `asyncio.run(fetch_all())` 包一层验证并发逻辑；正式进 pytest 时按上面二选一改造，断言部分不变。选型建议：跟官方文档走 anyio，少踩版本坑。

## 4. lifespan 不自动触发
AsyncClient 只发请求事件，不发 lifespan。接口若读 app.state 里的启动资源，异步测试会报属性不存在，症状和裸 TestClient 一样。解决：
```python
async with app.router.lifespan_context(app):
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        ...
```
或装 asgi-lifespan 的 LifespanManager 包住 app。把这层收进 fixture，测试函数只管发请求断言。

## 5. 并发与取消测试
并发：`await asyncio.gather(*(client.get("/slow") for _ in range(10)))`，断言结果互不串话、总耗时远小于串行。取消：创建请求任务后 cancel，断言服务端清理逻辑执行（如模型调用被取消、连接登记表清掉）——这类断言通常要配合假依赖记录状态（25 节）。流式：用 `client.stream(...)` 逐块读，断言块顺序与结束标记。时间相关断言留足余量，CI 机器慢，卡死阈值写太紧会 flaky。

## 6. 联系本项目（⭐ 落地清单）
第 2 周 /agent 改 async 后建议分层：
1. 普通用例（参数校验、工具分发、兜底状态码）继续 TestClient + dependency_overrides，快且稳。
2. 并发用例：AsyncClient 并发打 /agent，假模型故意 sleep，断言结果不串、耗时合理。
3. 取消用例：请求中途取消，断言假模型收到取消、无残留任务。
4. fixture 统一处理 lifespan 触发与覆盖清理，测试函数不重复样板。

## 7. 常见误区澄清
- 「async 接口必须异步测」：不对，TestClient 能测，只是测不了并发语义。
- 「异步测试更快」：单个用例未必，价值在语义覆盖不在速度。
- 在 async 测试里调 time.sleep 或同步 requests：阻塞事件循环，所有并发一起冻，表现为莫名超时。

## 8. 完整 pytest 形态（装 anyio 后）
```python
import httpx
import pytest

@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest.mark.anyio
async def test_slow():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/slow")
    assert r.json() == {"reply": "done"}
```
anyio_backend fixture 是官方文档要求的样板，漏了会报错。团队统一放 conftest.py，不要每个测试文件复制。示例文件用 asyncio.run 是为了本机开箱可跑，迁进 pytest 时换成上面形态，断言不变。

## 9. 流式响应的异步测法
SSE/流式 JSON 要逐块验证：
```python
async with client.stream("GET", "/stream") as r:
    chunks = [chunk async for chunk in r.aiter_text()]
assert "".join(chunks).endswith("[DONE]")
```
断言拼接全文与结束标记，再单独断言块数大于 1（证明真流式而非攒完一次发）。同步 TestClient 读流式会把内容读完才返回，测不出「逐块到达」，这正是异步测的价值。

## 10. 事件循环与 fixture 作用域
异步 fixture 默认每测试一个事件循环；把 AsyncClient 做成 session 级 fixture 跨循环复用会报 loop 相关错误。原则：客户端 fixture 跟随测试作用域，贵资源（假模型等）可 session 级但不能绑循环。报错信息出现 "attached to a different loop" 时先查 fixture 作用域。

## 常见坑
- 忘 base_url 或 transport 写错，请求发不出去。
- lifespan 没触发，state 属性不存在。
- 插件没装/没标记，async 测试被 pytest 跳过或警告当通过——要确认用例真跑了（看计数）。
- 时间断言太紧，CI 上 flaky。
- 异步 fixture 作用域配错，事件循环跨测试复用报错。

## 本章自检
- [ ] 能默写 AsyncClient+ASGITransport 骨架
- [ ] 知道 anyio 与 pytest-asyncio 二选一及本机现状
- [ ] 能设计本项目并发与取消两条异步用例
