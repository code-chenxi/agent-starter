# Agent Starter

A single-agent FastAPI service built across a 12-week engineering plan, paired
with a complete FastAPI learning curriculum and a static learning workbench.
It covers Mock/real model switching, multi-step tool calling, SSE streaming,
SQLite persistence, human approval for risky tools, evaluation, local Markdown
RAG, MCP, an optional LangGraph orchestrator, reliability, observability, and
container deployment. Without an API key it defaults to an offline Mock model,
and the test suite needs no API key.

**[Learning workbench](https://code-chenxi.github.io/agent-starter/)** ·
[Mindmap](https://code-chenxi.github.io/agent-starter/mindmap/) ·
[Project board](https://code-chenxi.github.io/agent-starter/board/) ·
[Learning notes](https://code-chenxi.github.io/agent-starter/docs/learning/README.html) ·
[Architecture](https://code-chenxi.github.io/agent-starter/docs/architecture.html) ·
[Releases](https://github.com/code-chenxi/agent-starter/releases)

Status: the 12-week plan is complete (latest release `v0.12.0`); the full
offline test suite currently passes **1183 tests**.

## Learning workbench

The GitHub Pages site is the main entry point for studying this repository:

- **[Learning hub](https://code-chenxi.github.io/agent-starter/)** — today's
  tasks, real checklist progress, stage entries, and full-text search over the
  checklist, knowledge points, and documents.
- **[Mindmap](https://code-chenxi.github.io/agent-starter/mindmap/)** — three
  views: the full 123-item map, per-stage maps (Stages 0-4), and a per-week
  map of the 12-week plan (62 tasks).
- **[Project board](https://code-chenxi.github.io/agent-starter/board/)** —
  the 12 weekly milestone cards with status filtering and search.
- **In-site documentation** — all 309 repository Markdown documents render
  inside the site (no jumping back to GitHub), with left navigation, a page
  table of contents, syntax-highlighted code blocks with copy buttons,
  in-browser Python examples, reading progress with resume, Chinese/English
  UI switching, dark mode, and mobile layout.

## Learning curriculum (123 items)

The [FastAPI prerequisites checklist](docs/learning/fastapi-prerequisites.md)
tracks 123 items across five stages. Every item has a concise version, a
detailed version, and a runnable example (learning materials are in Chinese).
Start from the [learning index](docs/learning/README.md).

| Stage | Focus | Items | Examples | Release |
|---|---|---:|---:|---|
| Stage 0 | Python foundations before FastAPI | 15 | 20 | [stage0-v1.0.0](https://github.com/code-chenxi/agent-starter/releases/tag/stage0-v1.0.0) |
| Stage 1 | FastAPI tutorial | 52 | 52 | [stage1-v1.0.0](https://github.com/code-chenxi/agent-starter/releases/tag/stage1-v1.0.0) |
| Stage 2 | Advanced topics | 39 | 39 | [stage2-v1.0.0](https://github.com/code-chenxi/agent-starter/releases/tag/stage2-v1.0.0) |
| Stage 3 | Deployment | 9 | 9 | [stage3-v1.0.0](https://github.com/code-chenxi/agent-starter/releases/tag/stage3-v1.0.0) |
| Stage 4 | Companion topics | 8 | 8 | [stage4-v1.0.0](https://github.com/code-chenxi/agent-starter/releases/tag/stage4-v1.0.0) |

Materials live in `docs/learning/stages/stage0` … `stage4`; examples live in
`examples/stage0` … `stage4`. The project itself is released as
[v0.12.0](https://github.com/code-chenxi/agent-starter/releases/tag/v0.12.0).

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m uvicorn app:app --reload
curl -s http://127.0.0.1:8000/health
```

On Windows, use `.venv\Scripts\python.exe` instead of `.venv/bin/python`.
Open `http://127.0.0.1:8000/docs` for the OpenAPI documentation, or run one
multi-step agent call:

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> review plan"}'
```

No key is configured by default, so the service runs fully offline in Mock
mode. To use a real OpenAI-compatible model, inject `AGENT_MODEL_MODE=real`
and `AGENT_MODEL_API_KEY` through the runtime environment (never commit keys).
Docker Compose is also supported: `docker compose up -d` binds
`127.0.0.1:8000` only and persists SQLite in a named volume.

Run the tests (offline, no API key needed):

```bash
.venv/bin/python -m pytest -q   # 1183 passed
```

## What's inside

- Provider-neutral model interface with an OpenAI-compatible implementation,
  a hand-written multi-step agent loop, and an optional LangGraph comparison.
- Typed tools with human approval, timeouts, and side-effect idempotency.
- SSE streaming, cancellation propagation, unified errors, request IDs.
- SQLite persistence for conversations, messages, tasks, approvals,
  idempotency records, and traces, with verified backup/restore tooling.
- Local Markdown RAG (BM25, citation checks, refusal without evidence) and
  MCP stdio server/client tool bridging.
- Fixed evaluation sets, health/readiness probes, metrics, structured logs,
  optional shared-token auth, rate limiting, and a CORS allowlist.
- Non-root container image, Compose setup, and deployment smoke checks.

Out of scope for now: multi-agent orchestration, a multi-user/organization
permission system, Redis/task queues, and a vector database.

## Repository layout

```text
app/                 FastAPI service (agent loop, tools, persistence, RAG, MCP, workbench builder)
docs/learning/       123-item checklist and Stage 0-4 materials
docs/weekly/         12 weekly task and acceptance records
docs/workbench/      Learning workbench source data and static pages
examples/            Runnable examples per learning stage
evaluation/          Fixed evaluation tasks and question sets
knowledge/           Default local Markdown corpus
tests/               Offline pytest suite (1183 tests)
```

## Detailed reference

The sections below are the detailed operational reference (configuration,
auth, backup/restore, retention, API overview, limitations, and weekly
progress), currently maintained in Chinese.

## 项目范围

这是一个可测试、可持久化、可评估、可部署的单 Agent 工程，重点展示：

- provider-neutral 模型接口与 OpenAI 兼容实现；
- 手写多步 Agent Loop 及可选 LangGraph 编排器对照（依赖随包安装）；
- 类型化工具、人工审批、超时与副作用幂等；
- SSE 流式响应、取消传播、统一错误与请求关联；
- 可选共享 Token 鉴权、单进程请求限流、CORS 精确 Origin 白名单、
  运行指标与就绪探针；
- SQLite 会话、消息、任务、审批、幂等声明和任务轨迹，带经校验的
  备份/恢复 CLI（见下「数据库备份与恢复」）；
- 固定评估集、检索评估、框架一致性基准；
- 本地 Markdown RAG 与 MCP stdio 工具调用；
- 非 root 容器镜像、Compose、健康检查和部署冒烟。

暂不包含多 Agent 编排平台、用户/组织权限系统、Redis/任务队列、向量数据库或
托管监控。引入条件见
[12 周执行计划](docs/roadmap/03-python_agent_12_week_execution_plan.md)。

## 技术栈

Python 3.11+、FastAPI、Pydantic 2、httpx、SQLite、pytest、MCP Python SDK、
LangGraph 0.2（可选编排器，依赖随包安装）、Docker/Compose。静态工作台使用仓库内 HTML/CSS/JS，
无后端和外部 CDN。

## 当前能力

- `GET /health`：存活（liveness）探针，返回有效模型模式、编排器和工具名，
  不泄露配置值，保持开放供容器健康检查。
- `GET /ready`：就绪（readiness）探针，检查数据库可写、模型模式与知识库
  状态，任一失败返回 `503 NOT_READY`，见下「健康与就绪」。
- `GET /metrics`：进程内运行指标 JSON（请求数/状态码、平均延迟、Agent
  运行成败、模型/工具调用、审批计数），重启清零，见下「运行指标」。
- `POST /agent`：执行有界多步工具循环，返回步骤关联、模型调用数与 Token 用量。
- `POST /agent/stream`：以 SSE 推送 `status`、`tool_call`、`tool_result`、
  `token`、`error`、`done`。
- 会话与任务 API：创建、列出、按标题搜索、重命名、查看、导出与删除会话，
  查询任务和重启安全的轨迹；`GET /tasks` 可跨会话按状态列出任务摘要
  （见下「任务列表」）。
- 审批 API：高风险工具在人工批准前暂停；重复批准不会重复执行副作用；
  `GET /approvals` 可按状态列出审批摘要（见下「审批列表」）。
- 工具 API：`GET /tools` 列出全部已注册工具（名称、描述、参数 Schema
  摘要、是否需审批、是否副作用），MCP 桥接工具同样列出（见下「工具列表」）。
- 知识 API：Markdown 加载、中文友好 BM25、引用校验与无证据拒答。
- 评估：25 条固定任务、10 条 RAG 问题与 6 个手动/LangGraph 对照场景。
- MCP：独立 stdio Server、异步 Client、动态 Schema 与工具注册表桥接。桥接时
  透传工具 annotations：只有明确标注 `readOnlyHint`（且非 destructive）的
  工具可直接执行；destructive、非 read-only 或无 annotations 的工具保守
  默认需要人工审批并按副作用走幂等记录。
- 可靠性：有限模型重试、模型/工具超时、持久化幂等、取消清理、失败分类和
  可配置 Token 成本估算。
- 优雅停机：lifespan 关闭时先拒绝新 Agent 工作，再等在途运行在宽限期内
  完成、超时取消并终态落盘，随后依次关闭 MCP 连接、模型客户端连接池与
  自有数据库，见下「优雅停机」。
- 部署：非 root 镜像、只读根文件系统、SQLite 命名卷、localhost-only 绑定、
  离线配置校验与 HTTP 冒烟。
- 计划工作台：从结构化进度数据生成的静态页面，展示 12 周里程碑、62 个任务、
  Issue/PR、测试状态与筛选，不需要后端或外部 CDN。
- 鉴权、限流与 CORS：可选单个共享 API Token（除 `/health` 外全覆盖）、
  单客户端滑动窗口限流与浏览器跨源访问的精确 Origin 白名单，默认均
  关闭，见下「API 鉴权与审批审计」「请求限流」与「CORS」。
- OpenAPI 文档：`/docs`（Swagger UI）、`/redoc` 与 `/openapi.json` 完整描述
  全部端点（分组、摘要、参数与错误响应模型）；配置 Token 时声明 Bearer
  安全方案，Swagger UI 的 Authorize 可直接带 Token 调试（见下「本地启动」）。
- 测试：1183 个离线 pytest 用例，使用注入模型和 Mock HTTP transport。

## 目录结构

```text
app/
  main.py                  FastAPI 接口与依赖装配
  core/                    环境配置、鉴权/限流/CORS、稳定错误、错误处理与 OpenAPI 元数据
  agent/                   手写循环、共享执行原语、任务生命周期
  api/                     SSE 格式与断开感知适配器
  models/                  模型契约、Mock、OpenAI 兼容客户端与重试
  tools/                   内置工具、类型化 Schema、超时与注册表
  approvals/               人工审批与副作用幂等
  persistence/             SQLite 迁移、仓库、记录与备份/恢复 CLI
  rag/                     Markdown、BM25、引用与检索评估
  mcp/                     MCP Server/Client、Schema 桥接与冒烟
  frameworks/              LangGraph 适配器与一致性基准
  evaluation/              固定任务 Runner 与报告生成
  observability/           请求上下文、日志、指标、轨迹、失败分类与成本
  deployment/              容器配置检查与 HTTP 冒烟
  workbench/               12 周进度 Schema、HTML 生成器与 CLI
knowledge/                 默认本地 Markdown 语料
evaluation/                固定任务、RAG 语料与问题集
tests/                     离线 pytest 测试
docs/roadmap/              12 周计划与定稿依据
docs/weekly/               每周任务、验收、运行与限制
docs/reports/              可复现评估与基准报告
docs/architecture.md       架构、请求流与信任边界
docs/demo.md               3–5 分钟演示脚本
docs/workbench/            结构化进度数据、静态页面、样式与筛选脚本
.github/workflows/pages.yml  Pages 测试、构建、校验与部署
examples/                  仅保留自学示例，不属于应用实现
Dockerfile                 非 root 生产容器镜像
compose.yaml               本地安全绑定、健康检查与持久化卷
```

## 环境与安装

需要 Python 3.11+；运行容器时需要 Docker Engine 与 Compose 插件。

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

Windows 使用 `.venv\Scripts\python.exe`。

## 配置

默认 `AGENT_MODEL_MODE=auto`；未配置 Key 时自动回退 Mock。

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `AGENT_MODEL_MODE` | `auto` | `auto`、`mock`、`real` |
| `AGENT_MODEL_API_KEY` | 无 | 仅从运行环境读取，不写入仓库、镜像或响应 |
| `AGENT_MODEL_BASE_URL` | `https://open.cdn01.cn/v1` | OpenAI 兼容接口地址；配 Key 进 real 模式前校验：远程必须 `https`（明文 `http` 仅限 localhost/回环地址），拒绝内嵌凭据、无 host、query/fragment |
| `AGENT_MODEL_NAME` | `deepseek-v4.1-flash-1214` | 模型名称 |
| `AGENT_MODEL_TIMEOUT_SECONDS` | `30` | 单次模型请求超时 |
| `AGENT_MODEL_MAX_ATTEMPTS` | `3` | 模型最大尝试次数（1–5） |
| `AGENT_MODEL_RETRY_BACKOFF_SECONDS` | `0.25` | 可重试错误的基础退避；供应商 `Retry-After`（秒数或 HTTP-date）为等待下限，超过 30 秒则不重试、直接报错 |
| `AGENT_TOOL_TIMEOUT_SECONDS` | `10` | 工具执行超时（最大 300）；同步 handler 在线程中运行、超时不能强制终止，副作用超时记为结果未知（`TOOL_OPERATION_OUTCOME_UNKNOWN`）、勿直接重试 |
| `AGENT_PROMPT_COST_PER_MILLION` | `0.50` | 每百万提示 Token 的估算价格（USD） |
| `AGENT_COMPLETION_COST_PER_MILLION` | `1.50` | 每百万完成 Token 的估算价格（USD） |
| `AGENT_AGENT_MAX_STEPS` | `6` | Agent Loop 最大步数（1–20） |
| `AGENT_MAX_TOOL_CALLS_PER_TURN` | `8` | 单轮模型回复最多执行的 tool_calls 数（1–32）；超出的丢弃不执行、回告模型并记入 `truncated_tool_calls` |
| `AGENT_MAX_TOOL_RESULT_CHARS` | `20000` | 工具结果与模型 content 的字符上限（512–1000000）；超出截断并附原始长度标记，落盘与回喂模型一致 |
| `AGENT_MAX_TOOL_ARGUMENT_CHARS` | `20000` | 记录的工具参数序列化字符上限（512–1000000）；超出的记录副本（步骤、流事件、历史、幂等记录）只存摘要标记。合法的非审批工具仍以完整参数执行；审批工具参数超限不停车、报 `TOOL_ARGUMENTS_TOO_LARGE` 让模型缩减，停车的审批参数完整保存并按批准内容原样执行 |
| `AGENT_APPROVAL_TTL_SECONDS` | `86400` | 待审批工具动作的有效期（1–2592000 秒，默认 24 小时）；创建时落盘 `expires_at`，过期后 approve/reject 不执行工具、审批与任务以 `TOOL_APPROVAL_EXPIRED` 终态失败；启动对账清扫过期 pending，长驻进程中读取审批/任务时也会惰性过期，无需等重启或决策尝试 |
| `AGENT_IDEMPOTENCY_RETENTION_SECONDS` | `2592000` | 副作用工具幂等记录（终态 `completed`/`failed`）的保留期（1–31536000 秒，默认 30 天）；启动对账时清扫超期终态记录，`in_progress` 记录永不被清扫。**安全边界：保留期就是去重窗口**——记录被清扫后，相同工具+相同参数的审批不再被识别为重放、会再次执行；不要把保留期调到短于你的重试/重放周期 |
| `AGENT_RETENTION_DAYS` | `0` | 可选的终态历史保留期（天，0–3650，见下「数据保留清扫」）；`0`/未配置=不启用、历史永不自动删除，正整数时启动对账后清扫严格超期的终态任务/审批与空闲会话消息；活跃/待审批工作、会话本身与幂等记录永不被清扫 |
| `AGENT_ORCHESTRATOR` | `manual` | `manual` 或 `langgraph` |
| `AGENT_API_TOKEN` | 无 | 可选的单个共享 API Token（见下「API 鉴权与审批审计」）；未配置/空白=不鉴权，配置后除 `/health` 外所有端点（含 `/ready`、`/metrics`）要求 `Authorization: Bearer <token>` |
| `AGENT_RATE_LIMIT_PER_MINUTE` | `0` | 可选的单客户端请求限流（见下「请求限流」）；`0`/未配置=不启用，正整数（1–100000）为每客户端每 60 秒滑动窗口的请求上限，超限返回 `429 RATE_LIMITED` + `Retry-After` |
| `AGENT_CORS_ORIGINS` | 无 | 可选的浏览器跨源访问白名单（见下「CORS」）；未配置/空白=不启用、不返回任何 `Access-Control-*` 头，配置为逗号分隔的精确 Origin（如 `https://app.example.com,http://localhost:5173`，至多 32 个），通配符 `*` 一律拒绝 |
| `AGENT_SHUTDOWN_TIMEOUT_SECONDS` | `30` | 优雅停机宽限期（秒，0–300，见下「优雅停机」）；关闭时在途 Agent 运行先等这么久自行完成、超时取消，`0`=立即取消 |
| `AGENT_DATABASE_PATH` | `data/agent.db` | SQLite 文件路径（备份/恢复/清扫 CLI 的默认数据库，见下「数据库备份与恢复」与「数据保留清扫」） |
| `AGENT_KNOWLEDGE_DIR` | `knowledge` | Markdown 知识库目录 |

`real` 模式缺少 Key 时仍回退 Mock；`mock` 始终离线。`/health` 只返回最终生效
模式。真实模型 Key 只通过 operator shell 或部署平台的运行时环境注入。

### API 鉴权与审批审计

默认不鉴权（零配置本地流程不变）。设置 `AGENT_API_TOKEN` 后开启单个共享
Token 鉴权：除 `GET /health` 外所有端点（包括 `/ready`、`/metrics`、
`/docs`、`/openapi.json`）都要求请求头 `Authorization: Bearer <token>`，
缺失/错误/格式不对统一返回 `401 UNAUTHORIZED` 信封（不回显任何凭据）；
`/health` 是唯一保持开放的路径，供容器健康检查，且不返回 Token 或鉴权
配置。就绪探针 `/ready` 报告依赖状态且会加载知识库索引，因此与普通端点
同级鉴权：编排系统探针需带上 Token 请求头（见下「健康与就绪」）；未配置
Token 时它与本地零配置流程一致、保持开放。Token 只能是无空白的可见 ASCII，建议用
长随机串生成（例如 `openssl rand -hex 32`），只通过运行时环境注入，不要
写入仓库或镜像；轮换即改环境变量并重启。

```bash
export AGENT_API_TOKEN="<redacted>"
curl -s http://127.0.0.1:8000/conversations \
  -H "Authorization: Bearer $AGENT_API_TOKEN"
```

**边界：这是单个共享 Token，不是多用户系统**——没有 per-user 凭据、角色
或权限范围，拿到 Token 的人拥有全部 API 权限（包括审批高风险工具调用）；
对外暴露时仍应放在 HTTPS / 反向代理之后，不要明文传输 Token。审批决策
会记录审计字段 `decided_by` + `decided_at`（`GET /approvals/{id}` 与
审批列表 `GET /approvals` 可见）：
鉴权开启时 `decided_by` 是 Token 的 SHA-256 指纹前缀
（`api-token:<12 位十六进制>`，轮换后随之变化，绝不存明文 Token），未开启
时记 `anonymous`；待审批、过期/中断等系统终态、以及升级前已决策的历史
审批 `decided_by` 为 `null`。


### 请求限流

默认不启用（零配置本地流程不变）。设置 `AGENT_RATE_LIMIT_PER_MINUTE`
为正整数后开启限流：每个客户端在 60 秒滑动窗口内最多发出该数量的请求，
超限统一返回 `429 RATE_LIMITED` 信封并带 `Retry-After`（距窗口内最旧
请求过期的秒数）；被拒绝的请求不计入窗口，提前重试不会延长等待。
精确路径 `/health` 豁免，容器健康检查不受影响；其余路径（含 `/ready`、
未知路径、`/docs`）都计数，被放行后无论最终成功还是报错都占额度——
就绪探针的频率需计入限流额度（例如每 15 秒探一次即每分钟 4 次），
额度设得过低会让探针自己收到 `429` 而误报未就绪。

客户端身份 = 连接的客户端地址 + 已配置 API Token 的指纹（未启用鉴权时
为匿名标记），哈希后存储；日志与响应不记录 IP 或 Token 明文。未配置
鉴权时请求自带的 `Authorization` 不参与身份，轮换它不能重置额度；
`X-Forwarded-For` 不被信任（无可信代理链时可伪造），因此放在反向代理
之后时所有调用方共享代理地址、共用一份额度，需要按真实来源限流时应
在代理层做。

中间件顺序：指标 → CORS（如启用）→ 鉴权 → 限流 → 请求体读取 →
路由。未授权请求返回 `401` 且不消耗限流额度；限流在请求体读取
之前执行，超限请求不缓冲 body；CORS 预检在鉴权与限流之前应答、
不消耗额度（见下「CORS」）。

**边界：内存实现、单进程计数**——计数在进程重启后清零，多个
worker/副本之间不共享，有效上限会随进程数倍增；需要全局限流时在
反向代理或共享存储层实现。被追踪的客户端数量有上限（淘汰最久未
活跃者），地址轮换不会让内存无界增长。

### CORS（浏览器跨源访问）

默认不启用（零配置本地流程不变，响应不带任何 `Access-Control-*`
头）。前端与 API 不同源时（如开发服务器 `http://localhost:5173`
调 `http://127.0.0.1:8000`），设置逗号分隔的精确 Origin 白名单：

```bash
export AGENT_CORS_ORIGINS="https://app.example.com,http://localhost:5173"
```

每项必须是精确 Origin `scheme://host[:port]`：仅 `http`/`https`，
必须有 host，不接受内嵌凭据、路径（单独的 `/` 会被去掉）、query
或 fragment，端口须合法，空项（如尾随逗号）报错，至多 32 个；
大小写、默认端口（80/443）与国际化域名会归一化为浏览器实际发送
的序列化 Origin，重复项去重。配置错误在启动时报错且不回显配置值。

**通配符一律拒绝**：`*`、`https://*.example.com` 与不透明来源
`null` 都不能配置。原因是响应带凭据
（`Access-Control-Allow-Credentials: true`，且精确回显请求 Origin、
永不回 `*`），通配符与带凭据响应不能组合——这里没有可误配的
通配模式，要放行哪个前端就逐个写明。非本机的 `http` Origin 意味
着页面本身明文传输，除本地开发外应使用 `https` 前端。

预检（`OPTIONS` + `Origin` + `Access-Control-Request-Method`）
放行的方法是 API 实际提供的方法（`GET`/`HEAD`/`POST`/`PATCH`/
`DELETE`），请求头放行 `Authorization`、`Content-Type`、
`X-Request-ID`，预检结果缓存 600 秒；响应头中浏览器 JS 可读
`X-Request-ID`、`Retry-After` 与导出下载的 `Content-Disposition`。
不在白名单的 Origin 预检失败且不带
`Access-Control-Allow-Origin`；方法/请求头不在放行清单内同样
预检失败、浏览器拦截。

中间件顺序为指标 → CORS → 鉴权 → 限流 → 请求体读取 → 路由，
由此：预检不需要 Token（浏览器预检本就不带 `Authorization`）、
不消耗限流额度，但仍被运行指标计数；实际请求照常过鉴权与限流，
其 `401`/`429` 响应也带 CORS 头，浏览器客户端能读到统一错误
信封而不是不透明的网络失败。

**边界：CORS 不是鉴权。** 不在白名单的 Origin 发出的实际请求仍
会在服务端执行（包括副作用），只是浏览器不把响应暴露给页面；
非浏览器客户端不受 CORS 影响。访问控制仍靠 `AGENT_API_TOKEN`
与网络边界。反过来，白名单内的 Origin 一旦拿到 Token，其页面
JS 就能读全部 API 响应（包括审批接口），所以只填你信任的前端。

### 优雅停机

进程收到终止信号（或 ASGI lifespan 关闭）时按固定顺序收尾，不再把数据库
关在正在运行的回合底下：

1. **拒绝新工作**：`POST /agent`、`POST /agent/stream`、审批批准/拒绝与
   `POST /knowledge/query` 一旦停机开始就返回统一信封
   `503 SERVICE_SHUTTING_DOWN`（流式若已开始则以 SSE `error` 事件报告
   同一代码），且不落盘任何新任务。只读端点不受影响。
2. **等待在途运行**：已开始的回合/流/审批执行/知识查询最多等
   `AGENT_SHUTDOWN_TIMEOUT_SECONDS`（默认 30 秒，0–300）自行完成；
   `0` 表示立即取消。超时仍未结束的运行被取消，流式响应以 SSE
   `error`（`SERVICE_SHUTTING_DOWN`）+ `done`
   （`reason: service_shutting_down`）终局事件收尾而不是直接断流，
   任务以 `SERVICE_SHUTTING_DOWN` 终态落盘（与客户端断开的
   `CLIENT_DISCONNECTED` 区分，轨迹失败分类为 `service_shutdown`），
   不留 `running` 任务等下次启动对账。忽略取消的工作只再等数秒即
   放弃并记 `shutdown.abandoned` 日志，不会挂住停机；同步工具的
   工作线程无法强制终止，其副作用结果未知，语义同工具超时。
3. **依次关闭资源**：工具注册表关闭钩子（MCP 桥接工具背后的 MCP
   子进程连接，同一客户端桥接多次只关一次）→ 模型客户端
   （OpenAI 兼容客户端自有共享连接池；注入的 `httpx` 客户端归
   调用方所有、不代关）→ 内部自有 SQLite 仓库（注入的仓库仍归
   调用方所有，不代关）。每一步失败只记
   `shutdown.resource_close_failed`（资源名+异常类型）并继续，
   不跳过后续关闭。

停机全程有结构化日志：`shutdown.started` / `shutdown.cancelling` /
`shutdown.drained` / `shutdown.complete`，只带在途/取消/放弃计数与
宽限期，不带内容。注意所有权边界：传给 `create_app` 的模型客户端与
工具注册表关闭钩子归应用停机所有，一个应用实例只经历一次生命周期，
停机后不要复用同一实例继续服务。容器编排的终止宽限期应大于
`AGENT_SHUTDOWN_TIMEOUT_SECONDS`，否则进程会在收尾完成前被强杀。

### 运行指标

`GET /metrics` 返回当前进程的聚合计数快照：

```json
{
  "requests": {"total": 12, "by_status": {"200": 10, "404": 2},
               "average_latency_ms": 3.21},
  "agent_runs": {"total": 3, "succeeded": 2, "failed": 0,
                 "awaiting_approval": 1},
  "model_calls": {"total": 5},
  "tool_calls": {"total": 3},
  "approvals": {"created": 1, "approved": 0, "rejected": 0}
}
```

计数口径：

- **请求**：每个产生响应的 HTTP 请求都计数，包括 `401`/`429`/`413`
  拒绝和 `/health`；`by_status` 按状态码分桶，`average_latency_ms`
  是已计数请求的平均延迟（流式响应计到流结束或断开）。本次
  `/metrics` 请求在快照生成后才计数，出现在下一次快照里；未产生
  响应就断开的请求不计数。
- **Agent 运行**：每轮已准备（落盘任务）的同步/流式运行恰好计数
  一次：正常完成为 `succeeded`，工具失败、超步数、模型错误、取消
  为 `failed`，停车待审批为 `awaiting_approval`。`succeeded` 与
  `awaiting_approval` 只在完成/停车落盘成功后计数；落盘失败（接口
  返回 `503 PERSISTENCE_ERROR`）的运行计 `failed`（模型/工具计数
  保留），不会出现接口报错而指标报成功、或 `awaiting_approval`
  与审批 `created` 对不上的情况。未通过准备的请求
  （会话不存在、会话忙、排队中取消）不算运行。
- **模型/工具调用**：与任务记录一致，取运行结果的 `model_calls`
  与记录的工具步骤数（失败且未报告 usage 的模型尝试不计入
  `model_calls`；待审批、被拒的工具步骤是已记录的调用、计入
  `tool_calls`，批准执行不重复计数）。取消且无结果的运行只计
  `failed`，其模型调用数未知、不计数。知识查询的模型调用不属于
  Agent 运行、不计入。
- **审批**：`created` 为停车创建的审批数；`approved`/`rejected`
  只在决策真正生效的那一次计数，重复批准/拒绝不重复计数；过期
  审批只计入 `created`。

存储有界：只有标量计数、状态码分桶（至多 100–599）和延迟的
总和/计数，不保存逐请求样本，也没有按客户端、路径或工具的
分项；请求参数、工具参数、Token 和客户端 IP 从不记录、也不会
出现在响应里。鉴权开启时 `/metrics` 与除 `/health` 外的端点一样
要求 Token（`/health` 保持开放），限流开启时同样受限流覆盖。

**边界：单进程内存计数**——计数只在当前进程内累积，重启后清零，
多个 worker/副本之间不共享，每个进程只报告自己的流量；需要
全集群数字时在外部聚合各进程快照（或结构化日志），不要把单进程
快照当作全局总量。

### 结构化日志

Agent 运行链路的日志是单行 JSON（`event` + 字段），用两个关联 id
串起整条链：`request_id` 标识一次 HTTP 请求（或一次编程式运行，
与响应头 `X-Request-ID`、错误信封里的 `request_id` 相同），
`task_id` 标识落盘的 Agent 任务。手写循环与 LangGraph 两种编排、
同步与流式两种传输口径一致：

- **运行/模型/工具**：`agent.run.finished`、`agent.run.cancelled`、
  `agent.model.failed`、模型重试（`model.request.retrying` /
  `model.request.retry_after_too_long`）、`agent.tool.executed`、
  `agent.tool.failed` / `agent.tool.timeout`、截断与丢弃类事件都带
  本轮的 `request_id` 与 `task_id`——编程式调用显式传 `request_id`
  时同样成立，不依赖 HTTP 中间件。同步工具 handler 超时后在后台
  线程迟到完成时，`tool.handler.late_completion` 仍带原运行的两个
  id（超时那一刻捕获，请求上下文恢复后也不丢）。
- **审批**：停车落盘后记 `approval.parked`（原运行的
  `request_id`）；批准/拒绝真正生效的那一次记
  `approval.decided`（决策请求的 `request_id`，`task_id` 指回停车
  的任务，重复决策不重复记）；审批工具执行失败记
  `approval.tool.failed`，取消记 `approval.execution.cancelled`。
  三者都带 `approval_id`、工具名与结果状态。
- **不记参数内容**：日志只记参数个数（`argument_count`），不记
  参数名与参数值；handler 异常只记异常类型与错误码，不记异常
  消息与堆栈（消息可能嵌着参数值）；`decided_by`、Token、API Key
  等凭据字段即使被误传进日志字段也会被脱敏为 `[redacted]`，
  无法 JSON 序列化的字段值替换为类型占位而不是让日志调用崩掉。

按 `task_id` 过滤可还原一轮运行的模型重试、工具执行与审批全过程；
按 `request_id` 过滤可还原一次请求（含审批决策请求）的全部日志。

### 健康与就绪

两个探针分工不同，不要混用：

- `GET /health`（liveness）：进程活着且能路由就返回 `200`，不查依赖。
  它是唯一开放路径，Dockerfile/Compose 的容器健康检查打它——依赖坏了
  重启容器也修不好，不该让存活检查把容器打进重启循环。
- `GET /ready`（readiness）：实例现在能不能接流量。全部检查通过返回
  `200`，任一失败返回 `503`，编排系统/负载均衡据此摘流量而不重启。

```json
{"status": "ready", "mode": "mock",
 "checks": {"database": "ok", "model": "ok", "knowledge": "ready",
            "shutdown": "ok"}}
```

失败时是统一错误信封加逐项检查状态（探针只看状态码，运维看 `checks`）：

```json
{"status": "not_ready", "mode": "mock",
 "checks": {"database": "error", "model": "ok", "knowledge": "ready",
            "shutdown": "ok"},
 "error": {"code": "NOT_READY", "message": "服务尚未就绪",
           "request_id": "..."}}
```

四项检查的口径：

- **database**：在必然回滚的事务里插入一行探针记录，验证真实写路径
  （写锁、Schema、页分配），成功不落任何数据、列表里永远看不到探针行；
  数据库只读、损坏、Schema 缺失或写锁被占用超过忙等待超时（5 秒，
  探针超时建议设得比这长）都会失败。
- **model**：只验配置、不联系供应商（无费用，供应商故障不会让就绪状态
  抖动，它以逐请求的模型错误呈现）。显式 `AGENT_MODEL_MODE=real` 却因
  缺 Key 实际在跑 Mock 时判未就绪——运维要的是真模型；刻意 `mock` 与
  `auto` 回退 Mock 都是就绪。
- **knowledge**：复用知识库状态。`ready` 与 `empty` 都算通过（空库时聊天
  仍可服务，也可能是刻意清空，`checks` 里如实报 `empty` 供单独告警）；
  `unavailable`（文档存在但加载不了）判未就绪。知识索引在进程内缓存：
  每次状态/查询先按文件签名（相对路径、inode、大小、mtime/ctime）核对
  语料，未变则复用已建索引、不重读文档，编辑/增删/改名后下一次调用
  自动重建；加载失败不缓存，修好后无需重启即可恢复。

- **shutdown**：优雅停机一旦开始（排空在途运行期间），新 Agent 工作已被
  `503 SERVICE_SHUTTING_DOWN` 拒绝，就绪立即失败（`shutdown: "error"`），
  编排系统据此摘流量；`/health` 存活探针仍返回 `200`，不会把正在排空的
  容器打进重启循环。

响应只含检查名与状态词：不含数据库/知识库路径、模型名、供应商地址、
Key、Token 或文档计数，检查异常的内部细节只进日志、不进响应。

**鉴权策略**：`/ready` 与 `/metrics` 同级——开启 `AGENT_API_TOKEN` 后
探针必须带 Token，开启限流后探针频率计入额度；未配置 Token 时开放，
与本地零配置流程一致。编排探针示例：

```bash
curl -s http://127.0.0.1:8000/ready \
  -H "Authorization: Bearer $AGENT_API_TOKEN"
```

## 本地启动

```bash
.venv/bin/python -m uvicorn app:app --reload
curl -s http://127.0.0.1:8000/health
```

打开 `http://127.0.0.1:8000/docs` 查看 OpenAPI 文档（`/redoc` 为只读版，
`/openapi.json` 为机器可读 Schema）。全部 21 个端点按 operations / agent /
conversations / knowledge / tasks / approvals / tools 分组，每端点有摘要、
说明、参数描述与按实际返回标注的错误响应：错误统一为
`{"error": {"code", "message", "request_id"}}` 信封（校验失败 `422` 另带
`error.details`），不是 FastAPI 默认的 `HTTPValidationError` 形状；流式端点
标注 `text/event-stream`、导出端点标注附件下载。未配置 Token 时文档开放、
Try it out 可直接调用；配置 `AGENT_API_TOKEN` 后 `/docs` 与 `/openapi.json`
本身也要求 Token（浏览器需经带请求头的工具或反向代理打开），Schema 会声明
`ApiToken` Bearer 安全方案并标在除 `GET /health` 外的全部端点上，Swagger UI
点 Authorize 填入 Token 后 Try it out 即带 `Authorization: Bearer <token>`
调用。文档声明不改变任何运行时行为。一次多步调用：

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> review plan"}'
```

流式调用：

```bash
curl -N -X POST http://127.0.0.1:8000/agent/stream \
  -H "content-type: application/json" \
  -d '{"text":"multi 7*6 -> stream plan"}'
```

使用真实 OpenAI 兼容模型：

```bash
AGENT_MODEL_MODE=real AGENT_MODEL_API_KEY="<your-key>" \
.venv/bin/python -m uvicorn app:app --reload
```

## Docker Compose

Compose 默认只绑定 `127.0.0.1:8000`，SQLite 位于命名卷 `agent-data:/data`，
根文件系统只读并移除全部 Linux capabilities。镜像与 Compose 的容器健康
检查打开放的存活探针 `/health`；就绪判断用 `/ready`（开启鉴权时带 Token，
见上「健康与就绪」），不要把容器健康检查改到 `/ready`，否则依赖故障会
把容器打进重启循环而不是摘流量。

```bash
docker compose build
docker compose up -d
docker compose ps
curl -s http://127.0.0.1:8000/health
```

配置从当前 shell 传入，不写入镜像或 Compose：上表全部环境变量（除固定为
命名卷的 `AGENT_DATABASE_PATH` 与镜像内 `AGENT_KNOWLEDGE_DIR`）都经
Compose 透传，shell 里没设的变量保持空值、应用按默认值处理。真实模型示例：

```bash
export AGENT_MODEL_MODE=real
export AGENT_MODEL_API_KEY="<your-key>"
docker compose up -d --force-recreate
```

```bash
.venv/bin/python -m app.deployment --files-only --root .
.venv/bin/python -m app.deployment --base-url http://127.0.0.1:8000
```

`docker compose down` 保留数据卷；只有显式使用 `--volumes` 才会删除数据库。
默认未开启鉴权时 API 不应由该 Compose 文件直接暴露到公网；对外暴露前先
设置 `AGENT_API_TOKEN`（与按需的限流；CORS 白名单只填可信前端），
并在反向代理层终止 TLS。

## 数据库备份与恢复

会话、消息、任务、审批与幂等记录都在单个 SQLite 文件里
（`AGENT_DATABASE_PATH`，默认 `data/agent.db`）。不要在服务运行时直接
复制这个文件：WAL 模式下最新提交可能只在 `-wal` 旁路文件里，手拷会漏
数据或拷到撕裂状态。用内置 CLI：

```bash
# 备份（服务运行中也可执行，在线备份 API 取一致快照）
.venv/bin/python -m app.persistence backup backups/agent-2026-12-20.db

# 校验一个备份文件（不修改它）
.venv/bin/python -m app.persistence verify backups/agent-2026-12-20.db

# 恢复（先停服务，再覆盖；目标已存在必须显式 --force）
.venv/bin/python -m app.persistence restore backups/agent-2026-12-20.db --force
```

`backup`/`restore` 的 `--database` 默认为 `$AGENT_DATABASE_PATH` 或
`data/agent.db`，成功时输出一行 JSON（动作、源/目标路径、字节数、
完整性与表清单），失败时退出码为 1 并在 stderr 说明原因。

策略（全部 fail closed）：

- **备份**：经 SQLite 在线备份 API 写到目标目录的临时文件，校验通过
  （`integrity_check` + `foreign_key_check` + 必需表齐全）后才原子落位，
  文件权限 `0600`（含完整会话与工具参数）；校验失败不留下任何文件。
  源库已损坏时备份会失败报错，不会把损坏副本当作备份交付——它不是
  取证抢救工具。目标已存在时拒绝覆盖，`--force` 才原子替换。
- **校验**：只接受独立备份文件。旁边带 `-wal`/`-journal` 的文件说明是
  从运行中数据库手拷的、可能缺未落盘提交，一律拒绝；用上面的 `backup`
  重新生成。损坏、截断、外键违规或缺表（不是本服务的数据库）同样拒绝。
- **恢复**：先校验备份、再动目标，恢复结果落位前再校验一次。目标已
  存在时无 `--force` 拒绝；即使有 `--force`，目标带
  `-wal`/`-shm`/`-journal` 旁路文件（服务还在运行或未干净关闭）或被
  其他连接持有写锁时也拒绝——**恢复前必须先停服务**，干净关闭会
  checkpoint 并移除旁路文件。若进程崩溃留下了旁路文件且确定要丢弃
  当前库，先把数据库连同旁路文件一起移走，再恢复到空缺的目标路径。
  目标文件已损坏时 `--force` 恢复正是为此设计的，可直接覆盖。
- **路径安全**：`:memory:`、目录、不存在的源、非 SQLite 文件、目标与
  源是同一文件（含硬链接）、目标是符号链接，一律拒绝且不改动任何
  现有文件；失败不留临时文件。

Compose 部署时数据库在命名卷里，在容器内执行同样的命令并把备份写到
挂载出去的目录，或先停容器再对卷内文件操作；不要在容器运行时从宿主机
直接拷贝卷内文件。

## 数据保留清扫

终态任务、已决策审批与消息会长期增长。保留清扫是**默认不启用**的
可选策略：不配置 `AGENT_RETENTION_DAYS`（或为 `0`）时历史永不自动
删除；设为正整数（1–3650 天）后，每次启动在中断工作对账之后清扫一次
严格超期（早于 `now - 天数`）的终态历史。也可以随时用 CLI 手动清扫，
`--days` 必须显式给出、不会读 `AGENT_RETENTION_DAYS`：

```bash
# 先看计数：dry-run 报告此刻真实清扫会删的精确计数，什么都不删
.venv/bin/python -m app.persistence prune --days 90 --dry-run

# 确认后真实清扫（服务运行中也可执行）
.venv/bin/python -m app.persistence prune --days 90
```

`--database` 默认为 `$AGENT_DATABASE_PATH` 或 `data/agent.db`。成功时
输出一行 JSON：`action`、`database`、`retention_days`、`cutoff`、
`dry_run` 与 `counts`（`approvals`/`tasks`/`messages` 三类计数；dry-run
时是「将要删除」的计数）。参数错误退出码为 2，数据库不可用退出码为 1
并在 stderr 说明原因。

清扫范围（全部严格超期才删）：

- **终态任务**（`completed`/`failed`，按 `finished_at`，旧行缺失时按
  `updated_at`），连同其全部审批一并删除并计数；
- **终态审批**（`approved`/`rejected`/`failed`，按 `updated_at`），仅当
  其任务也已终态或不存在时——任务还在 `awaiting_approval` 的审批保存着
  待落地的执行结果，再旧也不删；
- **消息**（按 `created_at`），仅限没有活跃任务、也没有待审批/执行中
  审批的会话，活轮次不会被抽走历史。

安全边界：

- `pending`/`running`/`awaiting_approval` 任务与 `pending`/`executing`
  审批**永不删除**；终态任务若还挂着这类审批，整行保留。
- **会话本身永不删除**：清扫只清空超期历史，会话标题与保留期内的
  消息/任务仍在；删整个会话走 `DELETE /conversations/{id}`。
- **幂等记录不归清扫管**：它们是副作用工具的去重窗口，只按
  `AGENT_IDEMPOTENCY_RETENTION_SECONDS` 在启动对账时清扫。
- 时间戳无法解析、无时区或在未来的行一律保留（fail closed），不会按
  猜测的日期删历史。
- 选择与删除在单个事务内完成：服务运行中执行 CLI 也安全，失败整体
  回滚、不会删一半。`:memory:`、目录、不存在的文件、非 SQLite 文件、
  缺必需表的数据库一律拒绝且不创建/不改动任何文件。
- **删除不可恢复**，也没有回收站；已执行的工具副作用不会因此撤销。
  清扫前先跑 `--dry-run` 核对计数，历史可能还要用时先按上一节备份。

## 计划工作台

在线地址：<https://code-chenxi.github.io/agent-starter/>

页面由 `docs/workbench/progress.json` 生成，包含 12 个里程碑、62 个任务的
状态、Issue/PR 链接和每周测试数；支持标题搜索与状态筛选，无后端、无 CDN。

本地重新生成并预览：

```bash
.venv/bin/python -m app.workbench \
  --data docs/workbench/progress.json \
  --output docs/workbench/index.html
.venv/bin/python -m http.server 8080 --directory docs/workbench
```

打开 `http://127.0.0.1:8080/`。GitHub Actions 在 `main` 上与工作台相关的
路径（`app/workbench/`、`docs/workbench/`、工作台测试、`pyproject.toml`、
workflow 本身）变更时运行全量测试、重新生成并校验页面，再部署
`docs/workbench`；其他路径的合并不会触发 Pages 部署。

## API 速览

| 方法与路径 | 用途 |
|---|---|
| `GET /health` | 存活探针：模式、编排器与工具（开放） |
| `GET /ready` | 就绪探针：数据库可写/模型模式/知识库状态，失败 `503 NOT_READY`（见上「健康与就绪」） |
| `GET /metrics` | 进程内运行指标快照（见上「运行指标」） |
| `POST /agent` | 同步执行 Agent 任务 |
| `POST /agent/stream` | SSE 流式执行与取消 |
| `POST/GET /conversations` | 创建或列出会话（`GET` 支持 `q` 按标题子串搜索，见下） |
| `GET /conversations/{id}` | 会话、消息与任务历史（`messages_limit/offset`、`tasks_limit/offset` 分页，默认各 500，响应含 `*_total` 与 `*_truncated` 标记） |
| `PATCH /conversations/{id}` | 重命名会话（见下） |
| `GET /conversations/{id}/export` | 导出会话 JSON 归档（脱敏摘要，见下） |
| `DELETE /conversations/{id}` | 删除会话及其消息、任务与审批（不可恢复，见下） |
| `GET /tasks` | 跨会话按状态列出任务摘要（分页，见下「任务列表」） |
| `GET /tasks/{id}` | 任务状态、步骤、用量和时间戳 |
| `GET /tasks/{id}/trace` | 生命周期、工具事件、失败分类与成本 |
| `GET /approvals` | 按状态列出审批摘要（分页，见下「审批列表」） |
| `GET /approvals/{id}` | 查看高风险工具审批详情 |
| `POST /approvals/{id}/approve` | 批准并执行高风险工具（重复批准不重复执行） |
| `POST /approvals/{id}/reject` | 拒绝高风险工具 |
| `GET /tools` | 列出已注册工具及审批/副作用标记（见下「工具列表」） |
| `GET /knowledge/status` | 知识库状态 |
| `POST /knowledge/query` | 带引用回答或明确拒答 |

### 会话重命名与搜索

`PATCH /conversations/{id}` 用 `{"title": "..."}` 重命名会话，成功返回
更新后的会话记录。标题会去掉首尾空白，去空白后不能为空、最长 200
字符（与创建一致），不合规返回 `422 VALIDATION_ERROR` 且不改动原标题；
会话不存在返回统一的 `404 CONVERSATION_NOT_FOUND` 信封。重命名会刷新
`updated_at`，该会话随即排到列表最前。

```bash
curl -s -X PATCH http://127.0.0.1:8000/conversations/<conversation-id> \
  -H 'Content-Type: application/json' \
  -d '{"title": "新的标题"}'
```

`GET /conversations?q=<关键词>` 按标题子串过滤列表：关键词去掉首尾
空白后最长 200 字符，空白或不传等于不过滤；ASCII 字母不区分大小写，
其他文字按原文匹配。关键词以参数绑定方式进入 SQL，`%`、`_`、反斜杠
等通配符按字面匹配，注入式输入只会匹配标题里真有这段文字的会话。
`limit`/`offset` 分页与按 `updated_at` 倒序的排序和未过滤列表完全一致。

```bash
curl -s 'http://127.0.0.1:8000/conversations?q=标题&limit=20&offset=0'
```

鉴权与限流对重命名和搜索同样生效（与除 `/health` 外的所有端点一致）。

### 会话导出

`GET /conversations/{id}/export` 返回版本化的 JSON 归档
（`export_version: 1`、`exported_at`、会话元数据、完整消息、任务摘要与
审批摘要），并以附件形式下载（`conversation-<id>.json`）；会话不存在返回
统一的 `404 CONVERSATION_NOT_FOUND` 信封。

```bash
curl -s -OJ http://127.0.0.1:8000/conversations/<conversation-id>/export
```

消息、任务、审批三组集合都可分页：`messages_limit/offset`、
`tasks_limit/offset`、`approvals_limit/offset`（默认各 500、最大 2000，
偏移上限与详情端点一致），响应含对应的 `*_total` 与 `*_truncated`
标记，分页结果不会被误认为完整导出；单个任务的步骤最多导出 500 条，
同样有 `steps_total`/`steps_truncated` 标记。元数据、三组分页与总数来自
同一次快照读（会话详情端点同样如此）：并发改名、追加或删除不会让分页与
总数对不上，删除并发发生时要么导出删除前的完整归档、要么返回 404，
不会导出删了一半的混合结果；导出触发的审批惰性过期也会反映在元数据里。

**脱敏策略：**消息与任务的输入/输出全文导出（那就是会话本身），但工具
原始参数、超限参数摘要里的预览、工具结果、步骤与审批的错误消息、审批
参数与结果、以及审批决策人 `decided_by` 一律不导出——步骤与审批只以
结果摘要出现（工具、状态、耗时、错误码、参数个数、时间戳等），响应里的
`redaction` 字段逐项标明。需要看原始参数时走任务/审批详情端点，不要把
导出文件当作完整审计记录。鉴权与限流对导出同样生效（与除 `/health`
外的所有端点一致）。

### 会话删除

`DELETE /conversations/{id}` 在单个事务内删除该会话及其全部消息、任务与
审批记录，成功返回 `{"deleted": true, "conversation_id": "...",
"deleted_counts": {"approvals": n, "tasks": n, "messages": n}}`；删除后
`GET /conversations/{id}` 返回 `404 CONVERSATION_NOT_FOUND`，重复删除同样
返回该 404 信封。**删除不可恢复**，也没有回收站；已执行的工具副作用不会
因删除会话而撤销。

**活跃守卫：**会话内只要还有未完成的任务（`pending`/`running`/
`awaiting_approval`，即正在执行或有待审批操作），删除一律返回
`409 CONVERSATION_BUSY` 且什么都不删——先等任务结束、批准或拒绝待审批
操作再删。待审批操作超过 `AGENT_APPROVAL_TTL_SECONDS` 后会在删除时被
惰性过期，不会永久挡住删除。

副作用工具的幂等记录**不随会话删除**：它们是全局去重窗口、不挂在某个
会话下，删掉会让相同工具+相同参数的审批被当作新操作再次执行；它们只
按 `AGENT_IDEMPOTENCY_RETENTION_SECONDS` 的保留期清扫。鉴权与限流对
删除端点同样生效（与除 `/health` 外的所有端点一致）。

```bash
curl -s -X DELETE http://127.0.0.1:8000/conversations/<conversation-id>
```

### 任务列表

`GET /tasks` 跨会话列出任务摘要（最新在前），不用先知道会话或任务 id
就能发现进行中、待审批或失败的任务：

```bash
curl -s 'http://127.0.0.1:8000/tasks?status=failed&limit=20&offset=0'
```

`status` 可选，只接受 `pending`、`running`、`awaiting_approval`、
`completed`、`failed` 五个值，其他值返回 `422 VALIDATION_ERROR`，
不会静默退化成不过滤的列表。`limit`/`offset` 分页与审批列表一致
（`limit` 默认 50、最大 200，偏移有统一上限），响应为
`{"tasks": [...], "tasks_total": n, "tasks_truncated": bool}`，
分页与总数来自同一次快照读，偏移越界返回空页且总数不变。

摘要含任务/会话 id、请求 id、状态、错误码 `error_code`、Token 用量
`usage`、模型调用数 `model_calls` 与创建/更新/开始/结束时间戳。
步骤 `steps`（原始工具参数与结果）、输入/输出全文 `input_text`/
`output_text` 与错误消息 `error_message` 一律不出现在摘要里，仓储查询
也根本不读这几列——它们损坏不会挡住列表（任务详情仍对损坏 fail
closed）；`usage` 是摘要要读的列，其损坏与详情一样 fail closed 返回
`503 PERSISTENCE_ERROR` 且不回显内容。要看步骤与全文走
`GET /tasks/{id}`。

列表在过滤与计数前会先全局惰性清扫过期审批：待审批超过
`AGENT_APPROVAL_TTL_SECONDS` 的任务不会再出现在
`status=awaiting_approval` 里，而是同一次响应就以 `failed` +
`TOOL_APPROVAL_EXPIRED` 出现在 `status=failed`，无需等重启、决策尝试
或先读详情。鉴权与限流对列表同样生效（与除 `/health` 外的所有端点
一致）。

### 审批列表

`GET /approvals` 跨会话列出审批摘要（最新在前），不用先知道审批 id
就能发现待决策的操作：

```bash
curl -s 'http://127.0.0.1:8000/approvals?status=pending&limit=20&offset=0'
```

`status` 可选，只接受 `pending`、`executing`、`approved`、`rejected`、
`failed` 五个值，其他值返回 `422 VALIDATION_ERROR`，不会静默退化成
不过滤的列表。`limit`/`offset` 分页与会话列表一致（`limit` 默认 50、
最大 200，偏移有统一上限），响应为
`{"approvals": [...], "approvals_total": n, "approvals_truncated": bool}`，
分页与总数来自同一次快照读，偏移越界返回空页且总数不变。

摘要含审批/任务/会话 id、工具调用 id、工具名、状态、错误码、创建/
更新/过期/决策时间与审计字段 `decided_by`（Token 指纹或 `anonymous`，
从不含明文凭据；待审批与过期等系统终态为 `null`）。原始工具参数
`arguments`、工具结果 `result` 与错误消息 `error_message` 一律不出现在
摘要里，仓储查询也根本不读这几列——它们损坏不会挡住列表（审批详情
仍对损坏 fail closed）；要看原始参数走 `GET /approvals/{id}`。与会话
导出的脱敏摘要不同，列表是运维/审计视图，所以带 `decided_by` 指纹。

列表在过滤与计数前会先全局惰性清扫过期审批：超过
`AGENT_APPROVAL_TTL_SECONDS` 的待审批不会再出现在 `status=pending` 里，
而是同一次响应就以 `failed` + `TOOL_APPROVAL_EXPIRED` 出现在
`status=failed`（其等待中的任务同步终态失败），无需等重启、决策尝试
或先读详情。鉴权与限流对列表同样生效（与除 `/health` 外的所有端点
一致）。

### 工具列表

`GET /tools` 按名称排序列出全部已注册工具，不用读源码就能知道 Agent
能调用什么、哪些调用会暂停等人工审批：

```bash
curl -s http://127.0.0.1:8000/tools
```

响应为 `{"tools": [...], "tools_total": n}`，每项含 `name`、
`description`、`parameters`（参数 Schema 摘要：`type`、`properties`、
`required`、`additionalProperties` 及长度/模式/数值/枚举等约束）、
`requires_approval` 与 `side_effect`。内置工具里只有 `delete_record`
需审批且为副作用，其余可直接执行。经 MCP 桥接注册的工具是普通注册表
条目，同样列出并带注册时的标记：明确标注 `readOnlyHint`（且非
destructive）的可直接执行，destructive、非 read-only 或无 annotations
的保守标记为需审批 + 副作用。嵌套参数模型以改名后的 `$defs`
（`definition_0` 等）+ `$ref` 呈现，引用仍可解析。

摘要不泄露实现内部：handler 可调用对象、参数模型类名（Schema 的
`title` 与 `$defs` 原名）、参数默认值与超时配置一律不出现。鉴权与限流
对列表同样生效（与除 `/health` 外的所有端点一致），配置 Token 后工具
清单不是公开的；`/health` 仍只返回工具名供容器健康检查。

请求体上限为 64 KiB（声明长度或分块传输均计数），超限在进入处理逻辑前返回
`413 REQUEST_BODY_TOO_LARGE`。统一错误结构为
`{"error":{"code":"...","message":"...","request_id":"..."}}`。SSE 失败先发送
`error`，再发送 `done` (`ok=false`)；执行中途失败会保留 `result`，使已产生的
步骤、模型调用与 Token 用量仍可用于持久化任务和轨迹。

## 测试与评估

全量离线测试：

```bash
.venv/bin/python -m pytest -q
```

当前预期：`1183 passed`。

固定 25 任务评估：

```bash
.venv/bin/python -m app.evaluation \
  --json-output docs/reports/week6-baseline.json \
  --markdown-output docs/reports/week6-baseline.md
```

固定 10 题 RAG 评估：

```bash
.venv/bin/python -m app.rag.evaluation \
  --json-output docs/reports/week7-rag-baseline.json \
  --markdown-output docs/reports/week7-rag-baseline.md
```

手写循环与 LangGraph 一致性基准：

```bash
.venv/bin/python -m app.frameworks.benchmark \
  --iterations 15 \
  --json-output docs/reports/week9-framework-comparison.json \
  --markdown-output docs/reports/week9-framework-comparison.md
```

真实 stdio MCP 冒烟：

```bash
.venv/bin/python -m app.mcp --list
.venv/bin/python -m app.mcp '12*8+5'
```

当前基线：固定任务 `25/25`、工具选择 `19/19`、参数 `19/19`、异常处理
`10/10`；RAG 检索 `10/10`；手动/LangGraph 对照 `6/6`。第 10 周复跑与第 6 周
没有行为回归，见 [评估报告](docs/reports/week10-evaluation.md)。

## 执行流程

1. 中间件由外到内依次为运行指标计数、可选 Token 鉴权（`/health` 除外）、
   可选请求限流、请求上下文（关联 `request_id`、64 KiB 请求体上限）；
   FastAPI 校验输入并在 SQLite 创建或复用会话。
2. `AgentService` 选择手写循环或 LangGraph，通过统一 `ModelClient` 请求模型。
3. 响应经 Pydantic 校验后，工具调用进入白名单、参数、超时和审批检查；副作用
   工具还经过持久化幂等声明。
4. 工具结果以原 `tool_call_id` 回传模型，直到完成、等待审批或达到步数上限。
   同一轮中排在待审批调用之后的调用不会执行，会以 `cancelled` 步骤记录并计入
   `dropped_tool_calls`，不会静默丢弃。
5. 输出、步骤、用量和错误状态持久化；普通响应或 SSE 返回统一契约。

完整组件、模块职责和信任边界见 [架构文档](docs/architecture.md)。

## 已知限制

- 当前执行环境没有 Docker CLI，镜像构建与实际容器重启需在 Docker 主机复验。
- 没有在本环境发起真实模型供应商请求；兼容客户端由 MockTransport 和注入客户端
  覆盖，运行密钥由部署者提供。
- Compose 仅面向本机演示；公网部署需开启内置的可选 Token 鉴权与限流，
  并在外部补 TLS 与密钥管理（单个共享 Token 不是多用户权限系统）。
- RAG 是小型语料的 BM25；同义改写召回有限，不支持文档上传或向量检索。
- 服务使用单进程 SQLite 设计，没有任务队列、分布式锁或多租户隔离。
- 模型成本是按 Token 和配置单价计算的估算，不是供应商账单。
- 同一次副作用仍在 `in_progress` 时，后续冲突请求会明确失败而不是等待。

## 12 周进度

- 第 1 周：修复输入与工具边界，建立 pytest 基础。
- 第 2 周：应用包化、模型抽象、真实接口、结构化校验。
- 第 3 周：手写多步 Agent Loop、白名单、步数上限和日志。
- 第 4 周：SSE、断开取消、请求关联和统一错误。
- 第 5 周：SQLite 会话、消息、任务与重启持久化。
- 第 6 周：工具扩展、人工审批、25 条评估集与基线。
- 第 7 周：Markdown RAG、中文友好 BM25、引用与检索评估。
- 第 8 周：MCP Server/Client、工具发现与 Bridge。
- 第 9 周：选择 LangGraph 可选编排并验证手动一致性。
- 第 10 周：有限重试、超时、幂等、取消、轨迹和成本。
- 第 11 周：Docker/Compose、SQLite 卷、校验与冒烟。
- 第 12 周：最终文档与演示、回归报告、静态计划工作台和 GitHub Pages。

每日任务、验收原文、运行命令和限制见 [每周记录](docs/weekly/README.md)。
