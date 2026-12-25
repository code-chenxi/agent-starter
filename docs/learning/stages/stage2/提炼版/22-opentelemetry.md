# OpenTelemetry 可观测性

清单：[阶段2 22-opentelemetry](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/opentelemetry/（MIT 许可）

## 本节目标

- 能解释 trace/span/traceparent 三者关系
- 能说清零代码与代码内两种接入的区别
- 能列出本项目该手动埋的 span 及各自属性（且不含敏感数据）

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>



</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**OpenTelemetry 给一次请求一条 trace_id，把它经过的每个环节串成 span 链，慢在哪、错在哪一眼可见。**

- 本机只有 opentelemetry-api、没有 sdk/exporter，示例是手动模拟 span，**没有真连 collector**，别把模拟输出当真实链路数据。
- 新版 FastAPI 有原生 `telemetry=` 配置入口，但概念仍是 OTel 的 trace/span/传播那一套。
- 先有 trace_id 回写响应头（x-trace-id），排障时用户报 id 就能查，不用复现问题。
