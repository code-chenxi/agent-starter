# 架构

Agent Starter 是一个单进程 FastAPI 服务，SQLite 持久化，Agent 运行时与模型
供应商无关。手动循环与可选的 LangGraph 编排器（依赖随包安装，可选的只是
编排方式）共用同一套模型、工具、审批、持久化与公开错误边界。

## 请求流程

```mermaid
flowchart TB
    Client[HTTP 或 SSE 客户端] --> Metrics[MetricsMiddleware]
    Metrics --> Auth[可选 API Token 认证]
    Auth --> Rate[可选限流]
    Rate --> Context[RequestContextMiddleware：请求 id + 64 KiB 请求体上限]
    Context --> API[FastAPI 路由]
    API --> Probes[GET /health、/ready、/metrics]
    API --> Conversations[对话、任务、审批]
    API --> Execution[AgentExecutionStore]
    Execution --> Persistence[(SQLite)]
    Execution --> Service[AgentService]
    Service --> Manual[手动 AgentLoop]
    Service --> Graph[可选 LangGraph 适配器]
    Manual --> Model[ModelClient]
    Graph --> Model
    Manual --> Runtime[共享工具运行时]
    Graph --> Runtime
    Runtime --> Registry[类型化 ToolRegistry]
    Registry --> Approval[人工审批门]
    Approval --> Idempotency[(持久化幂等声明)]
    Registry --> Tools[安全工具与副作用工具]
    Model --> Provider[Mock 或 OpenAI 兼容供应商]
    API --> RAG[Markdown BM25 RAG]
    RAG --> Model
    API --> Trace[任务轨迹与成本估算]
    Trace --> Persistence
    Context --> Logs[结构化 JSON 日志]
```

中间件按图中顺序由外到内运行：指标先统计每个响应（包括 `401`/`429`/`413`
拒绝与 `/health`），然后是可选的共享 Token 门、可选的按客户端限流，最后是
请求上下文/请求体上限。认证与限流默认关闭，除非配置了 `AGENT_API_TOKEN` /
`AGENT_RATE_LIMIT_PER_MINUTE`；认证开启时 `/health` 是唯一公开路径，其他所有
路由——包括 `/ready`、`/metrics` 与 OpenAPI 文档——都需要 Bearer Token。

## 请求生命周期

1. `MetricsMiddleware` 计时并统计响应；可选的 `ApiTokenAuthMiddleware` 在
   读取请求体之前拒绝未认证请求，可选的 `RateLimitMiddleware` 在缓冲请求体
   之前拒绝超限客户端。`RequestContextMiddleware` 校验或生成
   `X-Request-ID`，把请求体限制在 64 KiB，并把 id 附到响应头与结构化日志。
   Agent 运行/模型/工具与审批日志还带持久化的 `task_id`，按轮次或决策绑定，
   整个任务链可关联。
2. FastAPI 校验输入，在 SQLite 中创建或复用对话与待处理任务。同一对话的轮次
   串行执行（按对话加锁，另有数据库防护，防止第二个进程在活跃轮次期间准备
   新轮次）；不同对话并行。
3. `AgentService` 选择手动循环或 `AGENT_ORCHESTRATOR=langgraph`。
4. 两种编排都调用同一个与供应商无关的 `ModelClient`，用 Pydantic 校验响应，
   在最终回答、审批暂停、步数上限（`AGENT_AGENT_MAX_STEPS`）或单轮工具调用
   上限（`AGENT_MAX_TOOL_CALLS_PER_TURN`）时停止。工具结果与模型内容在记录
   或回喂模型之前都有大小上限。
5. 工具调用依次经过注册表查找、白名单校验、参数校验、超时，以及需要时的
   审批门。副作用工具还使用持久化操作键，重复审批不会重复执行；待审批在
   `AGENT_APPROVAL_TTL_SECONDS` 后过期（读取时惰性过期 + 启动时清理），终态
   幂等记录在 `AGENT_IDEMPOTENCY_RETENTION_SECONDS` 后清理，这就是去重窗口。
   终态任务/审批与闲置对话消息默认永久保留，除非运维开启保留期清理
   （`AGENT_RETENTION_DAYS` 启动清理或 `prune` CLI，默认关闭；活跃/待处理
   工作、对话与幂等记录永不清理）。
6. 成功输出、失败状态、步数、用量与请求关联都会持久化。
   `GET /tasks/{id}/trace` 重建重启安全的执行轨迹与成本估算；`GET /tasks`
   与 `GET /approvals` 列出跨对话摘要，支持精确状态过滤；
   `GET /conversations/{id}/export` 返回脱敏 JSON 归档（只有结果摘要——原始
   工具参数/结果与 `decided_by` 永不导出）。
7. SSE 执行发送类型化帧（`status`、`tool_call`、`tool_result`、`token`、
   `error`、`done`），客户端断开时取消正在进行的手动或 LangGraph 工作。
8. 关机优雅且有序：lifespan 关机先拒绝新的 Agent 工作
   （`503 SERVICE_SHUTTING_DOWN`），等待配置的宽限期
   （`AGENT_SHUTDOWN_TIMEOUT_SECONDS`，默认 30s）让在途轮次/流/审批执行/
   知识查询完成，取消并终结其余工作（`SERVICE_SHUTTING_DOWN`，与客户端断开
   区分），然后关闭工具注册表的关机钩子（MCP 子进程连接）、模型客户端连接池
   与内部持有的仓库——每次关闭失败隔离，只按类型记录日志。注入的仓库仍归
   调用方所有；传给 `create_app` 的模型客户端与注册表可关闭对象归关机所有，
   因此一个应用实例只有一个生命周期。
9. 探针按用途拆分：`GET /health` 只做存活检查（公开、无依赖检查，供容器
   健康检查），`GET /ready` 报告数据库可写性、模型模式合理性、知识库状态与
   关机状态（优雅关机开始后不再就绪，存活仍保持），任一失败返回
   `503 NOT_READY`，`GET /metrics` 返回进程内请求/运行/模型/工具/审批计数。

## 模块职责

| 区域 | 模块 | 职责 |
| --- | --- | --- |
| API | `app/main.py`、`app/api/` | 校验、路由、SSE 帧与断开处理 |
| 核心 | `app/core/` | 配置、可选 Token 认证、限流、CORS、优雅关机跟踪、稳定 HTTP 错误、有界 JSON |
| Agent | `app/agent/` | 手动循环、共享运行时、任务生命周期、响应整形 |
| 框架适配 | `app/frameworks/` | 可选 LangGraph 图与对等基准 |
| 模型 | `app/models/` | Mock/供应商契约、结构化输出、重试 |
| 工具 | `app/tools/` | 类型化 schema、校验、超时、注册处理器 |
| 审批 | `app/approvals/` | 人工决策与至多一次副作用声明 |
| 持久化 | `app/persistence/` | SQLite schema、迁移、仓库、记录、备份/恢复/清理 CLI |
| RAG | `app/rag/` | Markdown 加载、切分、BM25、引用、拒答、检索评估 |
| MCP | `app/mcp/` | stdio server/client、schema 转换、注册表桥接 |
| 评估 | `app/evaluation/`、`evaluation/` | 固定离线任务集与报告生成 |
| 可观测性 | `app/observability/` | 请求/任务关联上下文、脱敏结构化日志、指标、轨迹、失败分类、成本 |
| 部署 | `app/deployment/`、`Dockerfile`、`compose.yaml` | 镜像/Compose 不变量与冒烟探针 |
| 工作台 | `app/workbench/`、`docs/workbench/` | 项目进度 schema、静态页面生成、Pages 部署 |

## 信任与数据边界

- API Key 与可选 API Token 只从运行时环境变量读取，不通过 API、任务轨迹、
  指标或日志返回；审批审计记录只存 Token 指纹（`decided_by`）。真实模式下
  发送 Key 前先校验供应商 base URL（远程主机必须是 `https`；拒绝内嵌凭据与
  query/fragment）。
- 模型输出、工具参数、工具结果与任务记录使用显式 Pydantic 契约，记录的
  参数、工具结果、模型内容、供应商响应与请求体都有大小上限。
- SQLite 访问集中在仓库层。对话、消息、任务、审批与幂等声明在进程重启后
  保留。列表/导出摘要查询从不读取原始参数/结果列，那里的数据损坏不会阻塞
  它们，而详情读取会失败关闭。
- 审批端点由人工操作；模型不能批准自己的高风险工具调用。MCP 桥接工具需要
  审批，除非显式标注只读且非破坏性。
- 公开错误包含 `code`、`message` 与 `request_id`；原始供应商响应永不到达
  客户端或日志。Agent/工具/审批/模型日志只记录 id、代码、计数与异常类型——
  永不记录工具参数名或值、处理器异常消息或凭据（敏感日志字段名由日志适配器
  脱敏）。指标只记录聚合计数——永不记录请求参数、工具参数、Token 或客户端 IP。
- Docker Compose 默认绑定 `127.0.0.1`，从 shell 环境透传已文档化的设置。
  内置认证是单个共享 Token（不是用户/角色系统），限流器与指标是内存单进程；
  生产暴露仍需要在本 starter 之外做 TLS 终止与密钥管理。

## 刻意的边界

本项目是可测试的单 Agent 服务，不是多租户平台。它没有用户/角色系统、后台
队列、Redis、向量数据库、多 Agent 交接系统或托管轨迹后端。每处省略都是
刻意的；只在出现具体需求时再重新考虑。
