# OpenAPI Webhooks

清单：[阶段2 29-openapi-webhooks](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/openapi-webhooks/（MIT 许可）

## 本节目标

- 能写 webhooks 声明并在 schema 里找到事件目录
- 能区分 webhooks 与 callbacks 的适用场景
- 能列出真推送要自建的五件事

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**webhooks 是独立于具体接口的事件目录：声明「我会主动推这些事件给你」，同样只进文档、不真推。**

- 声明不等于推送；没写发送逻辑就什么都不会发生。
- 事件推送要签名（如 HMAC），否则订阅方无法分辨真假事件。
