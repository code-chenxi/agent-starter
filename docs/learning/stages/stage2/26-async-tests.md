# 异步测试 ⭐

清单：[阶段2 26-async-tests](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/async-tests/（MIT 许可）

## 本节目标

- 能默写 AsyncClient 加 ASGITransport 的异步测试骨架
- 会用 @pytest.mark.anyio 标记异步测试函数
- 知道异步测试里不能再用 TestClient、要 await 发请求
- 知道需要启动关闭逻辑时外层套 LifespanManager
