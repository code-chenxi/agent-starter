# 额外状态码

清单：[阶段2 03-additional-status-codes](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/additional-status-codes/（MIT 许可）

## 本节目标

- 能直接返回 JSONResponse 给出主状态码之外的状态码
- 能写 upsert 更新返 200、创建返 201
- 会用 status 常量写状态码
- 知道直接返回 Response 不经模型序列化
- 知道额外状态码默认不进 OpenAPI
