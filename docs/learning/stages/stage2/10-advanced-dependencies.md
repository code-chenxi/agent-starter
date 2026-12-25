# 高级依赖

清单：[阶段2 10-advanced-dependencies](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/advanced-dependencies/（MIT 许可）

## 本节目标

- 能用可调用类实例写带参数的依赖
- 知道 __init__ 参数由自己传、__call__ 参数由 FastAPI 解析
- 能用 max_concurrency 限制依赖的并发数
- 知道复用同一 Depends 对象才共享并发限制
- 能区分 yield 依赖 scope 三种退出时机
