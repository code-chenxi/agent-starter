# WebSockets 长连接

清单：[阶段2 20-websockets](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/websockets/（MIT 许可）

## 本节目标

- 能说清 accept、close(code)、WebSocketDisconnect 各在何时用
- 能独立写出带广播和断开清理的聊天室端点
- 能判断本项目流式输出该用 SSE 还是 WebSocket，并说出理由

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

HTTP 是一问一答就断，**WebSocket 是握手后保持长连接、双方随时互发消息**。
