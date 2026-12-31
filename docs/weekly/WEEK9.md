# 第 9 周：可选 LangGraph 编排

参考：配套代码 `weekly-lab/week09/main.py`；项目代码在 `app/frameworks/`（适配层与基准对比）、`app/agent/runtime.py`（两种编排共用的执行原语），选型记录在 `docs/adr/0001-agent-framework.md`，对比报告在 `docs/reports/week9-framework-comparison.md`。本文为原创表述。

周期：2026-12-19。预算：3–4 小时。
**状态：已完成。** 2026-12-19 五项任务与五项验收全部通过，离线测试 **195 个**。

## 本节目标

- 先自己写过手动循环，再只选一个 Agent 框架引入，而不是一上来就绑框架；
- 把框架关在可配置的边界后面：能开能关，默认仍走手动循环；
- 用可观察的一致性证明两种编排行为等价，而不是凭感觉说「差不多」；
- 说清框架负责什么、应用自己还负责什么，边界不含糊。

## 概念讲解

### 为什么先手动、后框架

这个项目在引入框架之前，已经有一套经过测试的、无框架依赖的循环：类型化的模型与工具契约、持久化、人工审批、对外错误映射都已就位。所以 LangGraph 的定位是**可选的编排适配层**，不是替换整个平台。先手动写一遍的好处是：你知道每一步在干什么，框架出问题时能判断是框架的问题还是自己逻辑的问题；反过来先绑框架，行为对不上时无从下手。

### 图编排的三个要素：状态、节点、条件边

LangGraph 提供的是显式状态、具名节点、条件路由和图执行。配套代码 `weekly-lab/week09/main.py` 用纯标准库把这三件事拆开演示：状态是一个在节点间传递的 `dict`；节点是「输入状态、输出新状态」的函数；边是「看状态决定下一个节点名」的函数，返回 `None` 表示结束。`run_graph` 还带 `max_steps` 上限——图可以有环（比如 `act` 反复重试自己），没有步数上限就会死循环，这和 Agent 循环的步数限制是同一个道理。

项目里的图有三个节点：

1. `model`：调用既有的 `ModelClient`，校验 `ModelResponse`，记录用量；
2. `tools`：经共享的运行时原语校验并执行白名单内的工具调用，保留 `tool_call_id` 关联与审批暂停；
3. `finalize`：生成终止事件，以及与手动循环相同的 `AgentRunResult`。

注意节点内部调用的还是项目自己的契约，框架只决定「下一步去哪个节点」。这就是适配层的含义：换编排方式，不换业务逻辑。

### 边界划分：框架管什么，应用管什么

应用仍然自己负责：

- 模型服务商的选择与凭据；
- 工具的注册、白名单、schema 校验与执行超时；
- 高风险操作的审批决策、持久化与副作用幂等；
- SQLite 里的会话与任务记录；
- SSE 帧格式与断开取消；
- 对外的 HTTP 状态码、稳定的错误码与密钥脱敏。

没有使用 LangGraph 的检查点存储、LangGraph Server、LangSmith 或托管追踪服务。适配层被限制在 `app/frameworks/` 里，共享执行原语放在 `app/agent/runtime.py`。判断边界划得对不对的标准很简单：把框架整个删掉，应用的契约、数据和对外行为应该原样成立，只少一种编排方式。

### 为什么选 LangGraph，而不是 OpenAI Agents SDK

路线图要求只选一个框架，不能两个都上。LangGraph 与既有的 `model → tools → model` 控制流直接对应，还能调用项目自有的、与服务商无关的 `ModelClient` 和 `ToolRegistry`，离线路径保持小巧，也不引入绑定 OpenAI 的运行时依赖。反过来，如果下一个产品需求是 Agent 之间的交接和托管式护栏，OpenAI Agents SDK 会更合适——但那不在本里程碑范围内。选型写进 ADR 的意义就在这里：记录「当时为什么选它、什么情况下该改选」，而不是只留一个结论。

### 一致性证明：parity 场景与基准

「两种编排等价」需要证据。本周做了六个确定性的 parity 场景，逐项比对手动与 LangGraph 两种执行的内容、工具、参数、步骤状态、对外错误、审批和步数上限；另有一个离线基准命令，报告代码面大小与本地延迟。基准比的是行数和本地延迟，不是长期可维护性；耗时受宿主机器影响，且包含运行器的构造时间，读数字时要记住这一点。

### 当前限制

- 框架只能在节点边界发事件；服务商原生的 token 流式输出仍走既有的模型接口与 `finalize` 路径；
- LangGraph 是可选项，手动循环仍是默认；没有检查点续跑，因为持久化与审批本来就归应用管；
- 只集成了核心的 `StateGraph` 接口；持久化图执行与托管可观测性需要另行设计决策。

## 动手练习

1. 跑配套示例，看清节点、条件边与步数上限的最小实现：

   ```bash
   python weekly-lab/week09/main.py
   ```

   预期输出断言通过一行。改一改 `act` 的重试条件，观察 `retries` 计数与结束时机；再把 `max_steps` 调小，确认超限会抛错而不是挂死。

2. 项目任务要点（对应下方本周任务）：先写 ADR 定选型并把依赖约束在受支持的 0.2 系列；再实现 `model`、`tools`、`finalize` 三个节点，复用既有类型契约；加经校验的 `AGENT_ORCHESTRATOR` 选择项，并在 `/health` 里暴露当前生效的编排方式；最后补六个 parity 场景与离线基准报告命令，并把集成方式、决策、验证与限制写成文档。

## 常见坑

- **把框架当平台替换**：一引入就把持久化、审批、错误映射全搬进框架，边界消失，之后想换编排方式等于重写。先问「删掉框架还剩什么」。
- **两个框架都上**：选型时贪多，维护成本翻倍，还说不清行为以谁为准。一次只选一个，理由写进 ADR。
- **等价只靠口头保证**：两种编排跑同一个输入「看起来一样」不算数，要逐项比对内容、工具、参数、状态与错误。
- **图里忘了步数上限**：有环的图没有上限就是潜在死循环，手动循环有的保护图里也要有。
- **把基准延迟当选型依据**：本地延迟受机器与构造开销影响，只能作参考，不能替代边界与可维护性的判断。

## 本周任务

- [x] W09-T01（[Issue #137](https://github.com/code-chenxi/agent-starter/issues/137) /
  [PR #142](https://github.com/code-chenxi/agent-starter/pull/142)）在 ADR 中选定
  LangGraph，并把依赖约束在受支持的 0.2 系列。
- [x] W09-T02（[Issue #138](https://github.com/code-chenxi/agent-starter/issues/138) /
  [PR #143](https://github.com/code-chenxi/agent-starter/pull/143)）用既有类型契约
  实现 LangGraph 的模型、工具与收尾节点。
- [x] W09-T03（[Issue #139](https://github.com/code-chenxi/agent-starter/issues/139) /
  [PR #144](https://github.com/code-chenxi/agent-starter/pull/144)）加入经校验的
  `AGENT_ORCHESTRATOR` 选择项，并在 `/health` 中暴露当前生效的选择。
- [x] W09-T04（[Issue #140](https://github.com/code-chenxi/agent-starter/issues/140) /
  [PR #145](https://github.com/code-chenxi/agent-starter/pull/145)）加入六个确定性的
  一致性场景与离线基准报告命令。
- [x] W09-T05（[Issue #141](https://github.com/code-chenxi/agent-starter/issues/141) /
  [PR #146](https://github.com/code-chenxi/agent-starter/pull/146)）记录框架集成、
  决策、验证与限制。

## 验收清单

- [x] LangGraph 为选定框架，理由记录在 `docs/adr/0001-agent-framework.md`。
- [x] LangGraph 的 `StateGraph` 能执行至少一个多步工具任务。
- [x] 对比说明讲清哪些事归 LangGraph、哪些仍是应用的职责。
- [x] 手动与 LangGraph 两种执行在内容、工具、参数、步骤状态、对外错误、审批与步数上限上一致。
- [x] 手动循环仍为默认，完整离线测试套件通过。

## 运行与验证

跑完整离线测试套件：

```bash
.venv/bin/python -m pytest -q
```

2026-12-19 的验证结果：**195 passed**，只有 LangGraph 序列化器的弃用警告。

以默认的手动循环启动：

```bash
.venv/bin/python -m uvicorn app:app --reload
curl -s http://127.0.0.1:8000/health
```

启用 LangGraph 启动：

```bash
AGENT_ORCHESTRATOR=langgraph \
.venv/bin/python -m uvicorn app:app --reload

curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> graph review"}'

curl -N -X POST http://127.0.0.1:8000/agent/stream \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> graph stream"}'
```

跑一致性与延迟基准：

```bash
.venv/bin/python -m app.frameworks.benchmark \
  --iterations 15 \
  --json-output docs/reports/week9-framework-comparison.json \
  --markdown-output docs/reports/week9-framework-comparison.md
```

基准报告显示 **6/6 个场景一致**，并记录近似代码面大小与本地延迟。当前结果在 `docs/reports/week9-framework-comparison.md`。

## 小结

本周的核心不是「学会 LangGraph」，而是学会给框架划边界：先有自己的手动循环与契约，再把框架当作可开关的编排适配层接入，用 parity 场景证明等价，用 ADR 记录选型理由与改选条件。框架管状态、节点与路由，应用管凭据、工具、审批、持久化与对外行为——这条线守住了，换框架就只是换适配层。
