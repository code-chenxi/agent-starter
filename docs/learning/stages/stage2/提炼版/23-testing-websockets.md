# 测试 WebSockets

清单：[阶段2 23-testing-websockets](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-websockets/（MIT 许可）

## 本节目标

- 能写回声往返、拒绝连接、多连接广播三类测试
- 知道 receive 阻塞的后果及防挂死手段
- 能列出本项目流式通道上线前要测的四种情况

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**`client.websocket_connect(url)` 当上下文管理器用，在里面 send/receive 做断言，和测 HTTP 一样不开真端口。**

- receive 是阻塞的：顺序错位时测试不是失败而是挂死，给 pytest 加超时把挂死变失败。
- 服务端若先发 welcome/心跳，测试要先消费掉，否则后续断言整体错位。
- 测试能带自定义头、浏览器不能，鉴权测试方式要贴近真实客户端。
