# 直接返回响应

清单：[阶段2 04-response-directly](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/response-directly/（MIT 许可）

## 本节目标

- 能说清直接返回 Response 后框架不再做转换与校验
- 会用 jsonable_encoder 先把数据转成 JSON 兼容类型
- 能直接返回自定义 media_type 的 Response（如 XML）
- 知道响应模型序列化性能优于直接返回 JSONResponse
