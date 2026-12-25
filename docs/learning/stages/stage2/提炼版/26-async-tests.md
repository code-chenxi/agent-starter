# 异步测试 ⭐

清单：[阶段2 26-async-tests](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/async-tests/（MIT 许可）

## 本节目标

- 能默写 AsyncClient+ASGITransport 骨架
- 知道 anyio 与 pytest-asyncio 二选一及本机现状
- 能设计本项目并发与取消两条异步用例

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**测 async 接口用 `httpx.AsyncClient + ASGITransport`，不开端口、不起服务器，在事件循环里直接打应用。**

- 忘了 base_url 会报错；ASGITransport 没有真域名，写 http://test 占位。
- 异步测试没触发 lifespan 时症状同裸 TestClient：app.state 没东西。
