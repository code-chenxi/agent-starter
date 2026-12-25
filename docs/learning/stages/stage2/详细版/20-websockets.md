# WebSockets 长连接

清单：[阶段2 20-websockets](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/websockets/（MIT 许可）

## 本节目标

- 能说清 accept、close(code)、WebSocketDisconnect 各在何时用
- 能独立写出带广播和断开清理的聊天室端点
- 能判断本项目流式输出该用 SSE 还是 WebSocket，并说出理由
