# OpenTelemetry 可观测性

清单：[阶段2 22-opentelemetry](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/opentelemetry/（MIT 许可）

## 本节目标

- 能解释 trace/span/traceparent 三者关系
- 能说清零代码与代码内两种接入的区别
- 能列出本项目该手动埋的 span 及各自属性（且不含敏感数据）

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 三个词：**trace**（一次完整请求）、**span**（其中一段，如一次模型调用）、**trace_id**（贯穿全程的编号，跨服务靠 `traceparent` 头传播）。
- 接入两条路：`opentelemetry-instrument` 命令零代码启动，或代码里 `FastAPIInstrumentor().instrument_app(app)`。
- 数据要发到 collector/后端（Jaeger、Tempo 等）才看得到；**只装 api 包不装 sdk/exporter，span 产生后无处去**。
- 自动埋点覆盖框架层（路由、状态码、耗时）；业务关键段（调模型、调工具）要自己加手动 span 才有细节。
- **别把 prompt 全文、密钥写进 span 属性**，可观测性系统往往多人可见。

</details>

## 最小示例

```python
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
FastAPIInstrumentor().instrument_app(app)
# 启动前配好 TracerProvider + OTLP exporter 指向 collector
```

## 项目对照（agent-starter）

Agent 一次请求里有模型调用+多次工具调用，慢或错时光看日志很难定位是哪一跳。以后给 `/agent` 加 trace：外层请求 span，内层「模型调用」「工具 calc」各一个子 span，带 token 数和耗时。示例用中间件手动模拟了 trace_id 传播与 span 收集，因为本机只有 opentelemetry-api、没有 sdk，没真连任何后端。

## 一问一答（自测题）

**问**：trace 和 span 是什么关系？
2. 跨服务时 trace_id 靠什么传过去？
3. 只装了 opentelemetry-api 会怎样？

<details><summary>看答案</summary>
1. 一条 trace 由多个 span 组成，span 是其中一段带起止时间和属性的操作。
2. HTTP 头 `traceparent`（W3C Trace Context 标准）。
3. API 只是接口，没有 sdk/exporter 时 span 不会被真正记录和导出，等于没埋。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

**OpenTelemetry 给一次请求一条 trace_id，把它经过的每个环节串成 span 链，慢在哪、错在哪一眼可见。**

- 本机只有 opentelemetry-api、没有 sdk/exporter，示例是手动模拟 span，**没有真连 collector**，别把模拟输出当真实链路数据。
- 新版 FastAPI 有原生 `telemetry=` 配置入口，但概念仍是 OTel 的 trace/span/传播那一套。
- 先有 trace_id 回写响应头（x-trace-id），排障时用户报 id 就能查，不用复现问题。
