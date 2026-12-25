# 响应头

清单：[阶段2 08-response-headers](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/response-headers/（MIT 许可）

## 本节目标

- 能用 Response 参数给响应设置自定义头并照常返回对象
- 知道临时 Response 的头会并入最终响应且 response_model 仍过滤
- 能直接返回带 headers 的 JSONResponse
- 知道自定义头要让浏览器客户端可见需配 CORS expose_headers
