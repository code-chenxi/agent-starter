# 阶段 4 前端开发：学习计划

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。前置是 [阶段 3 Agent 开发](../agent/README.md)：后端已经能跑——`app/main.py` 提供会话、Agent、流式、审批等接口，`app/api/sse.py` 定义 SSE 帧格式。这一阶段不改后端，只给它做一个浏览器前端：React + TypeScript + Vite，从起项目、拆组件、调接口，一路做到流式聊天、工具调用展示与部署。

配套代码在仓库根 `react-lab/`，每节一个目录、入口 `App.tsx`（个别节另有 `api.ts` / `sse.ts`），与本文档同编号对应；每节目录的 `README.md` 说明如何用 Vite 跑起来。示例默认连本机后端 `http://127.0.0.1:8000`（`.venv/bin/python -m uvicorn app:app --reload`，见根 `README.md`），无真实模型额度时用 mock 模式即可：`calc 12*8+5` 触发 `calculator` 工具，`delete record-1` 触发需审批的 `delete_record`（见 `app/models/mock.py`）。

## 顺序与学法

按编号推进：先把环境与开发服务器跑通（01），再学组件与状态（02），然后接真实接口（03），把同步调用换成 SSE 流式（04），给工具调用与审批做展示（05），最后构建部署（06）。每篇学法固定四步：跑示例 → 读讲解并对照项目接口 → 做动手任务 → 按验收标准自测（能演示、能指出证据才勾总清单）。

| 节 | 主题 | 配套代码 | 项目落点 |
|---|---|---|---|
| [01 环境与 Vite](01-environment-vite.md) | Node、脚手架、dev server、代理与环境变量 | `react-lab/01-environment-vite/` | `app/main.py` 的 `GET /health`、`app/core/cors.py` |
| [02 组件与状态](02-components-state.md) | 组件拆分、props、useState、列表与受控输入 | `react-lab/02-components-state/` | 会话/消息的数据形状（`app/persistence/models.py`） |
| [03 调 FastAPI 接口](03-api-client.md) | fetch 封装、类型、错误信封、会话 CRUD | `react-lab/03-api-client/` | `app/main.py` 会话与 `POST /agent` 路由 |
| [04 SSE 流式聊天界面](04-sse-chat-ui.md) | fetch 流式读取、帧解析、增量渲染、取消 | `react-lab/04-sse-chat-ui/` | `POST /agent/stream`、`app/api/sse.py`、`app/agent/models.py` |
| [05 工具调用展示](05-tool-call-ui.md) | tool_call/tool_result 卡片、审批确认 | `react-lab/05-tool-call-ui/` | `app/agent/loop.py` 事件、`POST /approvals/{id}/approve\|reject` |
| [06 部署](06-deploy.md) | build、静态托管、同源与 CORS、Token 边界 | `react-lab/06-deploy/` | `Dockerfile`、`compose.yaml`、`app/core/config.py` |

## 接口速查（以项目代码为准）

前端只用下面这些真实端点，形状逐篇展开；不确定时打开后端 `http://127.0.0.1:8000/docs` 对照 OpenAPI，不要凭印象编字段。

| 方法与路径 | 用途 | 关键形状 |
|---|---|---|
| `GET /health` | 存活探测（免 Token） | `{status, mode, orchestrator, tools}` |
| `POST /conversations` | 建会话（201） | 入 `{title?}`，出 `{id, title, created_at, updated_at}` |
| `GET /conversations?limit&offset&q` | 会话列表 | 直接返回数组（不是分页信封） |
| `GET /conversations/{id}` | 会话 + 历史 | `{conversation, messages, messages_total, messages_truncated, tasks, tasks_total, tasks_truncated}` |
| `PATCH /conversations/{id}` | 重命名 | 入 `{title}`，出会话记录 |
| `DELETE /conversations/{id}` | 删除会话 | `{deleted, conversation_id, deleted_counts}` |
| `POST /agent` | 同步跑一轮 | 入 `{text, conversation_id?}`，出含 `result`、`steps`、`conversation_id`、`task_id`，待审批时另有 `approval_id`、`pending_action` |
| `POST /agent/stream` | SSE 跑一轮 | 事件 `status` / `tool_call` / `tool_result` / `token` / `error` / `done` |
| `GET /approvals/{id}` | 查审批详情 | `{id, task_id, conversation_id, tool_call_id, tool_name, arguments, status, ...}` |
| `POST /approvals/{id}/approve`、`POST /approvals/{id}/reject` | 批准/拒绝工具 | 出 `{approval, task}` |
| `GET /tools` | 工具清单 | `{tools, tools_total}`，每项含 `requires_approval`、`side_effect` |

统一错误信封：HTTP 错误体为 `{"error": {"code", "message", "request_id"}}`（校验错误另有 `error.details`）；流式接口开始后的失败走 SSE `error` 事件，`data` 里同样是 `{"error": {...}}`，随后跟一个 `ok: false` 的 `done`。

## 一条贯穿全阶段的原则

后端是事实来源，前端只是它的投影：字段以接口返回为准、不自己编造；流式过程按事件增量渲染、最终以 `done` 的结构化结果收口；危险动作（需审批的工具）必须等用户在界面上明确确认，不自动放行。六篇的每个设计都是这条原则在不同层面的落地。
