# OpenAPI 回调

清单：[阶段2 28-openapi-callbacks](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/openapi-callbacks/（MIT 许可）

## 本节目标

- 能写 callbacks 声明并在 /openapi.json 里找到它
- 能说清框架做与不做的事
- 知道真发回调的 SSRF 防护与重试要求

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**callbacks 是写进 OpenAPI 文档的契约：声明「任务完成后我会回调你这个地址」，框架不会替你真发。**

- 以为声明了 callbacks 框架会自动回调——不会，文档与实现是两回事。
- callback_url 是用户输入，真发时要防 SSRF（别让它指向内网地址）。
