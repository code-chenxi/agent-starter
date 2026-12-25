# 响应 Cookie

清单：[阶段2 07-response-cookies](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/response-cookies/（MIT 许可）

## 本节目标

- 能用 Response 参数的 set_cookie 种 Cookie 并照常返回对象
- 知道临时 Response 的 Cookie 会并入最终响应且 response_model 仍过滤
- 能在依赖项里声明 Response 参数设置 Cookie
- 能直接返回带 Cookie 的 JSONResponse 并自担数据正确性
