# 中间件进阶

清单：[阶段2 16-middleware](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/middleware/（MIT 许可）

## 本节目标

- 能用 app.add_middleware 添加任意 ASGI 中间件
- 知道中间件类作第一参数、其余参数传给中间件
- 能用 HTTPSRedirectMiddleware 强制 https/wss
- 能用 TrustedHostMiddleware 校验 Host 头防主机头攻击
- 能用 GZipMiddleware 并调 minimum_size 与 compresslevel
