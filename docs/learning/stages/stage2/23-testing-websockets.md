# 测试 WebSockets

清单：[阶段2 23-testing-websockets](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-websockets/（MIT 许可）

## 本节目标

- 能用 TestClient 的 websocket_connect 连上端点测试
- 能在连接里 send_text 并断言 receive_text 的回复
- 知道 WebSocket 测试用 TestClient 即可、不必起真实服务器
