# 测试 lifespan

清单：[阶段2 24-testing-lifespan](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-lifespan/（MIT 许可）

## 本节目标

- 知道要用 with TestClient(app) 触发启动与清理逻辑
- 能覆盖共享的生命周期依赖做离线测试
- 知道覆盖要在进入 with 之前设置、finally 里移除
- 知道 FastAPI(lifespan=...) 的应用也用同样的 with 模式
