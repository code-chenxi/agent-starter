# 生命周期事件 lifespan ⭐

清单：[阶段2 21-lifespan](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/lifespan/（MIT 许可）

## 本节目标

- 能用 Depends(scope="lifespan") 在启动时创建共享资源
- 知道 yield 前是启动、yield 后是关闭清理
- 能把资源经依赖注入路径操作并在请求间共享
- 能用 FastAPI(lifespan=...) 传生命周期上下文管理器
- 知道 on_event 启动关闭事件已弃用
