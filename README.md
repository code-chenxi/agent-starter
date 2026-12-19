# Agent Starter

一个按 12 周路线持续演进的 FastAPI 单 Agent 工程。当前完成第 11 周：在 Agent Loop、SSE、SQLite、审批、评估、RAG、MCP、可选 LangGraph 编排和可靠性能力之上，补齐非 root 容器镜像、持久化 Compose 部署与部署冒烟工具；默认模式完全离线，测试不需要 API Key。

## 当前能力

- `GET /health`：返回健康状态、当前有效模型模式、编排器和已注册工具名，不泄露配置值
- `POST /agent`：执行最多 `max_agent_steps` 轮模型/工具循环，返回最终回答、关联步骤、模型调用数和 Token 用量
- `POST /agent/stream`：以 SSE 依次推送 `status`、`tool_call`、`tool_result`、`token`、`error`、`done` 事件
- `POST /conversations`、`GET /conversations`、`GET /conversations/{id}`：创建、列出和查看会话及历史
- `GET /tasks/{id}`：查询任务状态、输入输出、工具步骤、Token 用量和时间戳
- `GET /tasks/{id}/trace`：从持久化任务生成生命周期、模型/工具事件、失败分类与成本轨迹，重启后仍可查询
- `GET /approvals/{id}`、`POST /approvals/{id}/approve`、`POST /approvals/{id}/reject`：查看、批准或拒绝高风险工具执行
- `GET /knowledge/status`、`POST /knowledge/query`：查看 Markdown 知识库状态，并返回带来源引用的可信回答或明确拒答
- 模型后端：`mock`、`real`、`auto` 三种模式，缺失 Key 时自动回退 `mock`
- 可靠性：模型有限重试、模型/工具超时、持久化副作用幂等、双编排器取消清理与稳定失败分类
- 可观测性与成本：`X-Request-ID` 贯穿链路；任务轨迹不返回密钥或上游原始响应，Token 成本可通过环境变量配置
- 工具：`calculator`、`make_todo`、`word_count`、`convert_units` 与需要人工审批的 `delete_record`
- 评估：25 条固定任务覆盖工具选择、多步调用、审批、异常和模型故障；自动生成功率、准确率、延迟和成本报告
- RAG：Markdown 安全加载、来源保留分块、中文友好的 BM25 检索、引用校验与 10 题检索基线
- MCP：独立 stdio 计算器 Server、异步 Client、动态 Schema 校验、工具发现与 Agent 工具注册表桥接
- 编排：默认手写 Agent Loop；`AGENT_ORCHESTRATOR=langgraph` 可切换到 `model → tools → finalize` StateGraph，保持相同响应、审批、SSE 和错误契约
- 部署：非 root `python:3.12-slim` 镜像、只读根文件系统、SQLite 命名卷、localhost-only 端口绑定与 `app.deployment` 校验/冒烟命令
- 错误映射：超时、限流/暂时不可用、非法模型输出和工具错误返回稳定 HTTP 状态码与错误码
- 可观测性：`X-Request-ID` 贯穿 HTTP、Agent Loop 和错误日志，工具步骤、状态、耗时与结束原因写入结构化 JSON
- 错误结构：HTTP 与 SSE 失败统一返回 `code`、`message`、`request_id`，内部异常细节只进服务端日志
- 持久化：SQLite 保存会话、消息和任务；支持默认 `data/agent.db` 或 `AGENT_DATABASE_PATH`
- 测试：234 个 pytest 用例，使用注入的假客户端和 HTTP transport，不访问真实模型

## 目录结构

```text
app/
  main.py                 FastAPI 接口与依赖装配
  core/config.py          环境变量配置与模式回退
  core/errors.py          稳定 API 错误映射
  agent/                  多步循环、步骤契约与 API 服务映射
  api/                    SSE 格式化与断开感知的流适配器
  models/                 模型接口、Mock、OpenAI 兼容客户端与工厂
  observability/          请求上下文、ASGI 中间件、结构化日志、任务轨迹与成本
  persistence/            SQLite 仓库、Pydantic 记录与错误边界
  approvals/              人工审批状态流转与服务
  evaluation/             评估集校验、离线 Runner 与报告生成
  rag/                    Markdown 分块、BM25、可信回答、知识 API 与检索评估
  mcp/                    MCP stdio Server/Client、Schema 桥接与离线冒烟命令
  frameworks/             LangGraph 适配器与手写/框架离线对照基准
  deployment/             容器配置校验、HTTP 冒烟与机器可读报告
  tools/                  内置工具、类型化注册表与 Schema
evaluation/tasks.json     25 条固定评估任务
evaluation/rag_*          RAG 固定问题集与多语言测试语料
knowledge/                默认本地 Markdown 知识库
tests/                    离线 pytest 测试
docs/roadmap/             12 周执行计划
docs/weekly/              每周任务、实现与验收记录
docs/reports/             可复现的评估基线报告
docs/learning/            学习资料（独立于工程进度）
examples/                 自学示例，不属于应用实现
Dockerfile                非 root 生产容器镜像
compose.yaml              本地安全绑定、健康检查与持久化卷
```

## 环境与安装

需要 Python 3.11+。

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

Windows 将解释器路径替换为 `.venv\Scripts\python.exe`。

## 配置

默认 `AGENT_MODEL_MODE=auto`，不配置 Key 时自动使用 Mock，适合本地开发和测试。

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `AGENT_MODEL_MODE` | `auto` | `auto`、`mock`、`real` |
| `AGENT_MODEL_API_KEY` | 无 | 仅从运行环境读取，不写入仓库或响应 |
| `AGENT_MODEL_BASE_URL` | `https://open.cdn01.cn/v1` | OpenAI 兼容接口地址 |
| `AGENT_MODEL_NAME` | `deepseek-v4.1-flash-1214` | 模型名称 |
| `AGENT_MODEL_TIMEOUT_SECONDS` | `30` | 单次模型请求超时秒数 |
| `AGENT_MODEL_MAX_ATTEMPTS` | `3` | 单次模型调用的最大尝试次数（1–5） |
| `AGENT_MODEL_RETRY_BACKOFF_SECONDS` | `0.25` | 可重试模型错误的基础退避秒数 |
| `AGENT_TOOL_TIMEOUT_SECONDS` | `10` | 单次工具执行超时秒数（最大 300） |
| `AGENT_PROMPT_COST_PER_MILLION` | `0.50` | 每百万提示 Token 的估算价格（USD） |
| `AGENT_COMPLETION_COST_PER_MILLION` | `1.50` | 每百万完成 Token 的估算价格（USD） |
| `AGENT_AGENT_MAX_STEPS` | `6` | 后续 Agent Loop 的最大步数 |
| `AGENT_ORCHESTRATOR` | `manual` | `manual` 或 `langgraph`；默认保持手写循环 |
| `AGENT_DATABASE_PATH` | `data/agent.db` | SQLite 文件路径 |
| `AGENT_KNOWLEDGE_DIR` | `knowledge` | 本地 Markdown 知识库目录 |

`auto` 在存在 Key 时选择真实模型；`real` 缺少 Key 时仍自动回退 Mock；`mock` 始终离线。`/health` 只返回最终生效的模式。

## 启动

离线启动：

```bash
.venv/bin/python -m uvicorn app:app --reload
```

接入真实模型时在本地 shell 中设置环境变量：

```bash
AGENT_MODEL_MODE=real AGENT_MODEL_API_KEY="<your-key>" \
.venv/bin/python -m uvicorn app:app --reload
```

打开 `http://127.0.0.1:8000/docs` 可查看交互式 API 文档。

### Docker Compose

需要 Docker Engine 与 Compose 插件。部署默认只绑定 `127.0.0.1:8000`，
SQLite 数据保存在命名卷 `agent-data`：

```bash
docker compose build
docker compose up -d
docker compose ps
curl -s http://127.0.0.1:8000/health
```

真实模型配置继续通过 operator shell 环境变量传入，不写入镜像或 Compose：

```bash
export AGENT_MODEL_MODE=real
export AGENT_MODEL_API_KEY="<your-key>"
docker compose up -d --force-recreate
```

运行源码部署校验，或对已启动容器做冒烟：

```bash
.venv/bin/python -m app.deployment --files-only --root .
.venv/bin/python -m app.deployment --base-url http://127.0.0.1:8000
```

`docker compose down` 保留数据卷；只有显式使用 `--volumes` 才会删除 SQLite
数据。未认证的 Agent API 不应直接暴露到公网。

```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 12*8+5"}'

curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> plan review"}'

curl -N -X POST http://127.0.0.1:8000/agent/stream \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> stream plan"}'

# 从 /agent 响应复制 conversation_id / task_id
curl -s http://127.0.0.1:8000/conversations
curl -s http://127.0.0.1:8000/conversations/<conversation_id>
curl -s http://127.0.0.1:8000/tasks/<task_id>
curl -s http://127.0.0.1:8000/tasks/<task_id>/trace

# 高风险工具返回 approval_required 和 approval_id
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"delete record-42"}'
curl -s -X POST http://127.0.0.1:8000/approvals/<approval_id>/approve

# 本地知识库检索与带引用回答
curl -s http://127.0.0.1:8000/knowledge/status
curl -s -X POST http://127.0.0.1:8000/knowledge/query \
  -H "content-type: application/json" \
  -d '{"question":"How is evaluation cost calculated?","top_k":3}'
```

## 测试

```bash
.venv/bin/python -m pytest -q
```

当前预期：`234 passed`。测试不会读取真实 Key，也不会访问模型供应商。

通过真实 MCP 协议启动本地 Server、发现工具并完成一次调用：

```bash
.venv/bin/python -m app.mcp --list
.venv/bin/python -m app.mcp '12*8+5'
```

离线冒烟命令会自动创建和关闭 stdio 子进程，不访问网络或模型 API。

运行固定评估集并生成 JSON / Markdown 报告：

```bash
.venv/bin/python -m app.evaluation \
  --json-output docs/reports/week6-baseline.json \
  --markdown-output docs/reports/week6-baseline.md
```

默认使用每百万 Token `$0.50 / $1.50`（prompt / completion）的示例单价，可通过
`--prompt-cost-per-million` 与 `--completion-cost-per-million` 覆盖。第 6 周基线见
`docs/reports/week6-baseline.md`。

运行固定 RAG 检索评估并生成报告：

```bash
.venv/bin/python -m app.rag.evaluation \
  --json-output docs/reports/week7-rag-baseline.json \
  --markdown-output docs/reports/week7-rag-baseline.md
```

当前 10 题检索评估全部通过，基线见 `docs/reports/week7-rag-baseline.md`。

运行手写循环与 LangGraph 的离线一致性基准：

```bash
.venv/bin/python -m app.frameworks.benchmark \
  --iterations 15 \
  --json-output docs/reports/week9-framework-comparison.json \
  --markdown-output docs/reports/week9-framework-comparison.md
```

当前 6 个场景全部一致，报告见 `docs/reports/week9-framework-comparison.md`。

## 请求链路

1. ASGI 中间件校验或生成 `request_id`，并让响应头、日志和 Agent 运行共享该 ID。
2. FastAPI 校验并规范化用户输入。
3. `build_model_client` 根据配置创建 Mock 或 OpenAI 兼容客户端；注册表生成可用工具 Schema。
4. 手写 Agent Loop 或可选 LangGraph 图调用模型，验证 `ModelResponse` 后执行白名单中的工具。
5. 每个工具结果以原 `tool_call_id` 回传给模型，直到得到最终回答或达到最大步数。
6. 普通接口聚合结果；流式接口边执行边发送 SSE 事件，并在客户端断开时取消生产任务。
7. 模型或工具异常映射为统一错误；原始上游信息和异常细节不返回客户端。
8. 请求开始前创建或复用会话，写入用户消息；完成时持久化助手回复、任务步骤、用量和时间戳。

## 进度

- 第 1 周：修复输入/工具边界，迁移 pytest 基础。
- 第 2 周：应用包化、模型抽象与真实接口、结构化校验、注册表、离线测试。
- 第 3 周：手写多步 Agent Loop、工具白名单、调用关联、步数上限和结构化日志。
- 第 4 周：SSE 流式响应、客户端断开取消、请求关联和统一错误格式。
- 第 5 周：SQLite 会话、消息与任务持久化，重启可恢复。
- 第 6 周：新增安全工具、持久化人工审批、25 条固定评估集、离线评估 Runner 与基线报告。
- 第 7 周：新增 Markdown RAG、中文友好 BM25、引用校验、知识 API 与 10 题检索基线。
- 第 8 周：新增独立 MCP stdio Server、异步 Client、类型化错误、工具发现与 Agent 桥接。
- 第 9 周：选择 LangGraph 作为可选编排框架，新增加载配置、API/SSE 集成、6 场景一致性测试与基准报告。
- 第 10 周：新增有限模型重试、工具超时、持久化副作用幂等、任务轨迹与成本估算，强化 SSE 取消并重跑固定评估。
- 第 11 周：新增非 root Dockerfile、安全 Compose 部署、SQLite 命名卷、部署校验与 HTTP 冒烟测试；当前环境无 Docker，实际构建需在有 Docker 的主机复验。
- 第 12 周：按 [12 周执行计划](docs/roadmap/03-python_agent_12_week_execution_plan.md) 完成收尾。

每周验收、实现说明和验证命令见 `docs/weekly/`；学习资料进度与工程进度保持分开。
