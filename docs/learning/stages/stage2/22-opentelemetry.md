# OpenTelemetry 可观测性

清单：[阶段2 22-opentelemetry](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/opentelemetry/（MIT 许可）

## 本节目标

- 能区分指标、追踪与日志三类遥测及 span 的含义
- 知道装 fastapi[standard] 后默认有 HTTP 追踪指标日志
- 能用 FASTAPI_OTEL_AUTO_CONFIGURE 与 OTLP 端点把数据发到监控服务
- 能用 telemetry 字典传 provider 并开关 tracing/metrics/logs
- 知道异常日志可能含敏感信息、可过滤或关 logs
