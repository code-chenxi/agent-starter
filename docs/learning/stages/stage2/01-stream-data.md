# 流式数据 ⭐

清单：[阶段2 01-stream-data](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/stream-data/（MIT 许可）

## 本节目标

- 能用 response_class=StreamingResponse 加 yield 流式发送字符串
- 能流式发送 bytes 且知道注解可省略
- 能写自定义 StreamingResponse 子类设置 media_type
- 知道结构化 JSON 数据应改用 JSON Lines 流
