# 第 9 周：可选 LangGraph 编排

参考：配套代码 `weekly-lab/week09/main.py`；项目代码在 `app/frameworks/`（适配层与基准对比）、`app/agent/runtime.py`（两种编排共用的执行原语），选型记录在 `docs/adr/0001-agent-framework.md`，对比报告在 `docs/reports/week9-framework-comparison.md`。本文为原创表述。

周期：2026-12-19。预算：3–4 小时。
**状态：已完成。** 2026-12-19 五项任务与五项验收全部通过，离线测试 **195 个**。

## 本节目标

- 先自己写过手动循环，再只选一个 Agent 框架引入，而不是一上来就绑框架；
- 把框架关在可配置的边界后面：能开能关，默认仍走手动循环；
- 用可观察的一致性证明两种编排行为等价，而不是凭感觉说「差不多」；
- 说清框架负责什么、应用自己还负责什么，边界不含糊。

## 这周学什么

这一周在阶段 2 的位置很特殊：前八周已经把手动 Agent Loop、工具、审批、持久化、RAG 与 MCP 都做成了自己的契约，本周不是推倒重来，而是回答一个工程问题——**要不要引入框架、引入哪一个、引入后边界画在哪里**。路线图对第 9 周的要求可以拆成下面这张知识点清单，每一项都能在项目代码里找到落点：

| 知识点 | 要理解什么 | 项目落点 |
| --- | --- | --- |
| 框架选型标准 | 按主要需求选，而不是按热度选：快速工具型 Agent、交接与 Guardrails 偏向 OpenAI Agents SDK；显式状态、复杂分支、暂停恢复偏向 LangGraph | `docs/adr/0001-agent-framework.md` 的对比表 |
| ADR（架构决策记录） | 记录上下文、决策、备选方案、后果与「什么情况下改选」，而不是只留结论 | `docs/adr/0001-agent-framework.md`，含 revisit triggers |
| StateGraph 三要素 | 状态（state）、节点（node）、边（edge）分别是什么，条件边如何做路由 | `app/frameworks/langgraph_adapter.py` 的 `LangGraphAgent._build_graph` |
| 类型化图状态 | 用 `TypedDict` 把跨节点传递的数据写成显式契约，而不是随手塞的 `dict` | 同文件的 `AgentGraphState` |
| 适配层（adapter） | 框架只负责编排顺序，业务契约仍是自己的；换编排不换逻辑 | `app/frameworks/` 与共享原语 `app/agent/runtime.py` |
| 可配置开关 | 同一服务两种编排，配置经校验、默认值安全、当前生效值可观察 | `AGENT_ORCHESTRATOR`、`app/core/config.py` 的 `Settings`、`/health` |
| 一致性（parity）测试 | 用确定性场景逐项比对两种实现的可观察行为，而不是看「差不多」 | `app/frameworks/benchmark.py` 的 `SCENARIOS` 与 `_observe` |
| 基准的读法 | 代码面与本地延迟能说明什么、不能说明什么 | `run_benchmark`、`render_markdown` 与对比报告 |
| 依赖约束 | 版本范围写进 `pyproject.toml`，升级是显式决策而不是顺手的事 | `langgraph>=0.2.74,<0.3` |

学习顺序建议：先跑 `weekly-lab/week09/main.py` 看清图编排的最小骨架，再读 ADR 理解选型，然后对照 `app/agent/loop.py` 的手动循环读 `app/frameworks/langgraph_adapter.py`，最后看 `app/frameworks/benchmark.py` 如何证明两者等价。读的时候始终问同一个问题：**这一步是框架在做，还是应用自己在做？**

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

### 图状态长什么样：`AgentGraphState`

配套示例里状态只是一个 `dict`，项目里则写成了 `TypedDict`。`app/frameworks/langgraph_adapter.py` 的 `AgentGraphState` 一共十二个字段，可以按用途分成四组：

- **身份与对话**：`request_id` 贯穿日志与结果；`messages` 是喂给模型的完整消息历史；
- **执行记录**：`steps` 是已完成的工具步骤，`model_calls` 与 `usage` 累计模型调用次数与 token 用量；
- **待执行调用**：`pending_calls` 是模型刚提出、还没执行的工具调用，`pending_requested_calls` 与 `pending_dropped_calls` 记录本轮请求了几个、因上限丢弃了几个；
- **终止与事件**：`result` 是最终的 `AgentRunResult`（未终止时为 `None`），`events` 是本节点要向外发的 `AgentEvent` 列表；另有 `truncated_tool_calls` 与 `dropped_tool_calls` 两个累计计数。

节点返回的不是整个新状态，而是**局部更新**（partial update）：只写自己改动的字段，框架负责合并。这和示例里 `{**s, "plan": ...}` 手工拷贝整个状态是同一件事的两种写法——示例为了讲清原理把拷贝写出来，项目里交给框架合并。理解这一点很重要：节点之间不靠全局变量、不靠实例属性传数据，一切跨节点信息都在状态里，这正是「显式状态」的含义，也是图能被检查、被测试的原因。

### 三个节点各做什么

`LangGraphAgent._build_graph` 把图搭成这样：`START → model`，`model` 之后由 `_route_after_model` 条件路由到 `tools` 或 `finalize`，`tools` 之后由 `_route_after_tools` 路由回 `model` 或去 `finalize`，`finalize → END`。路由函数本身极简：有待执行调用就去 `tools`，没有就收尾；工具执行后已经有终止结果就收尾，否则回 `model` 继续下一轮。**复杂性不在路由，在节点内部**，而节点内部调用的全是项目自己的东西：

- `_model_node` 先从 `ToolRegistry.schemas()` 里按 `allowed_tools` 白名单过滤出本轮可见的工具 schema，再调用 `ModelClient.generate`；返回后用 `ModelResponse.model_validate` 再校验一遍——模型客户端返回的对象也不能无条件信任。无工具调用时直接构造 `stopped_reason="completed"` 的 `AgentRunResult`；有工具调用时用 `cap_tool_calls` 截断到每轮上限，历史消息里的参数用 `summarize_arguments` 限长，但 `pending_calls` 保留完整原文，因为真正执行的必须是模型提出的原始参数。模型调用失败时抛 `AgentModelCallError`，把已完成的步骤、调用次数与用量一并带出，这样上层持久化时不会把已发生的消耗弄丢。
- `_tools_node` 逐个调用共享原语 `app/agent/runtime.py` 的 `execute_tool_call`——注意手动循环用的也是这同一个函数。白名单检查、参数校验、审批暂停、超时、结果限长、步骤记录全在原语里，图节点只负责把事件与消息收集回状态。遇到 `pending_approval` 时，本轮剩余调用用 `approval_pause_dropped_steps` 记为被丢弃并停止执行：审批暂停意味着这一轮到此为止，不能先斩后奏把后面的调用也跑了。若模型调用次数已达 `max_steps`，结果记为 `stopped_reason="max_steps"`。
- `_finalize_node` 只做收尾：把最终内容用 `chunk_text` 切成 `token` 事件，再发一个 `done` 事件。注意这不是服务商的原生 token 流，而是节点边界上的事件——这正是本节限制里说的那一条。

`run` 与 `stream` 两个入口和手动循环 `AgentLoop` 保持完全相同的签名与语义：`stream` 内部用 `graph.astream(..., stream_mode="updates")` 消费每个节点的局部更新，把其中的 `events` 逐个向外 yield；`bind_request_id` 把请求 id 绑进上下文，保证图节点内的模型与工具日志能和手动路径一样关联；`finally` 里 `aclose` 关闭图流，取消时不留残余。`app/agent/service.py` 的 `AgentService.__init__` 是唯一的开关点：按 `orchestrator` 参数构造 `AgentLoop` 或 `LangGraphAgent`，两者对上层暴露的都是 `run`/`stream`，所以服务层、持久化、SSE 帧格式完全不用知道底下是哪种编排。

### 手动循环与图编排对照读

把 `app/agent/loop.py` 与 `app/frameworks/langgraph_adapter.py` 并排看，会发现两者共享的不只是 `execute_tool_call`：`add_usage`、`truncate_text`、`cap_tool_calls`、`summarize_arguments`、`chunk_text`、`approval_pause_dropped_steps` 等原语全部来自 `app/agent/runtime.py`。这不是巧合，而是本周最重要的设计决定——**把「怎么做一件事」抽成共享原语，把「按什么顺序做」留给编排层**。手动循环的顺序写在循环里，图的顺序写在节点与条件边里；顺序的表达方式不同，每一步的语义只有一份实现。parity 能成立，靠的就是这个结构；如果两种编排各写一份工具执行逻辑，再多的场景也证明不了等价。

反过来也要看清框架到底替你省了什么：状态合并、条件路由的调度、图流的事件分发。仅此而已。模型契约、工具注册与白名单、参数校验、审批、持久化、错误映射、SSE 格式，一样都没省——这正是验收里「能说明框架替你处理了哪些事、哪些仍由应用负责」要你讲清的。学框架时最常见的误会，是以为引入框架等于引入了一整套平台；本周的实践恰好相反：框架被压缩成一个可替换的调度器。

### 六个 parity 场景为什么选这六个

`app/frameworks/benchmark.py` 的 `SCENARIOS` 不是随便凑的，每个场景盯住一类最容易在两种编排间漂移的行为：

1. `multi_step`：两次关联工具调用加最终回答，验证正常多步路径与 `tool_call_id` 关联；
2. `disallowed_tool`：白名单之外的工具被拒绝，验证授权边界不因编排而变；
3. `unknown_tool`：未注册工具记为错误步骤，验证错误记录方式一致；
4. `tool_failure`：工具失败后模型能恢复，验证失败是「喂回模型」而不是「整轮崩掉」；
5. `approval_pause`：高风险工具在执行前暂停，验证审批语义一致；
6. `step_limit`：反复调用工具时在 `max_steps` 处停下，验证步数上限一致。

`_observe` 把一次运行压成可比对的观察值：内容、停止原因、对外错误码、模型调用次数、工具名序列、参数序列、步骤状态与步骤错误码。注意它**不比对**耗时与诊断文本——那些本来就会变，比了只会制造假失败。基准部分 `_measure_latency` 测本地延迟、`_code_surface` 数代码行数，报告里明确注明耗时包含运行器构造时间、受宿主影响。读基准的正确姿势是：parity 部分是硬结论（6/6 一致），延迟与行数只是参考信息，不能拿来论证「哪个更好维护」。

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

3. 对照读代码（约 30 分钟）：把 `app/agent/loop.py` 的 `_stream` 与 `app/frameworks/langgraph_adapter.py` 的 `_model_node`、`_tools_node` 并排打开，逐项找共享原语——`execute_tool_call`、`cap_tool_calls`、`summarize_arguments`、`chunk_text` 分别在哪一行被两边调用。再回答：图里哪几行是 LangGraph 的 API？（提示：`StateGraph`、`add_node`、`add_conditional_edges`、`compile`、`astream`，就这些。）数完你会对「适配层有多薄」有具体感受。

4. 切换编排做同一请求：先用默认手动循环启动服务，跑本节「运行与验证」里的 `multi 23*4` 请求并保存响应；再用 `AGENT_ORCHESTRATOR=langgraph` 重启，跑同一请求，逐项比对内容、步骤、工具与参数；最后 `curl /health` 确认 `orchestrator` 字段确实切换了。预期：两次响应契约一致，只有 `/health` 暴露的编排名不同。

5. 跑 parity 基准并读报告：执行本节末尾的 `app.frameworks.benchmark` 命令（输出到临时文件即可，不要覆盖仓库里的报告），确认 6/6 场景一致，并找到报告里关于延迟的免责说明。思考：如果某个场景不一致，你会先怀疑节点逻辑、共享原语，还是观察值的比对口径？为什么？

6. 选型复盘练习：假设下一个产品需求变成「多个 Agent 之间交接任务、需要托管式 Guardrails」，按路线图的选型表与 ADR 的 revisit triggers，写三句话说明为什么这时该重估 OpenAI Agents SDK、以及重估时哪些现有契约（`ModelClient`、`ToolRegistry`、审批、持久化）可以原样保留。这道题练的是 ADR 的用法：决策可推翻，但推翻的理由要事先写明。

## 常见坑

- **把框架当平台替换**：一引入就把持久化、审批、错误映射全搬进框架，边界消失，之后想换编排方式等于重写。先问「删掉框架还剩什么」。
- **两个框架都上**：选型时贪多，维护成本翻倍，还说不清行为以谁为准。一次只选一个，理由写进 ADR。
- **等价只靠口头保证**：两种编排跑同一个输入「看起来一样」不算数，要逐项比对内容、工具、参数、状态与错误。
- **图里忘了步数上限**：有环的图没有上限就是潜在死循环，手动循环有的保护图里也要有。
- **把基准延迟当选型依据**：本地延迟受机器与构造开销影响，只能作参考，不能替代边界与可维护性的判断。

- **状态里塞不可序列化的大对象**：图状态要能被检查、被记录；把连接、客户端、锁之类塞进状态，图就失去了可测试性。这类依赖应该像 `LangGraphAgent` 那样放在实例属性里，状态只放数据。
- **节点返回整份状态拷贝**：框架做的是局部更新合并；每节点都回写全部字段，容易把别的节点的更新覆盖掉，也看不清谁改了什么。只返回自己改动的字段。
- **路由函数里做业务**：`_route_after_model` 只看 `pending_calls` 是否为空。把校验、调用、写库塞进条件边，行为就藏进了调度层，parity 场景也覆盖不到。
- **开关没有校验**：`AGENT_ORCHESTRATOR` 写错值应该在启动时立刻报错，而不是悄悄回退到默认。`Settings` 与 `AgentService` 都做了校验，未知值直接抛错——配置错误要早失败、响亮地失败。
- **只测正常路径的 parity**：多步成功跑通不算等价；白名单拒绝、未知工具、工具失败、审批暂停、步数上限这些「不顺」的路径才最容易漂移，场景要覆盖它们。
- **把框架的流式当原生 token 流**：节点边界事件与服务商逐 token 输出是两回事，对外承诺流式体验前先分清自己发的是哪一种。

## 验收标准

路线图对第 9 周的验收是五条能力要求，落到本项目就是下方验收清单的五项。判断是否达标时按下面的口径，不凭感觉：

- **能解释为什么选它**：能不看文档说出选型依据——显式状态与条件路由对应既有的 `model → tools → model` 控制流、能调用自有的 `ModelClient` 与 `ToolRegistry`、离线路径小、不引入绑定单一服务商的运行时依赖；也能说出什么情况下该改选（交接与托管 Guardrails 成为主需求时）。
- **能用框架完成工具任务**：以 `AGENT_ORCHESTRATOR=langgraph` 启动后，多步工具请求（如 `multi 23*4 -> graph review`）能完整跑通，步骤与 `tool_call_id` 关联正确，流式接口也能收到事件。
- **能划清边界**：能列出框架负责的三件事（状态合并、条件路由调度、图流事件分发）与应用仍负责的清单（凭据、工具注册与白名单、参数校验、审批、持久化、SSE 格式、对外错误码），并能指出代码里对应的文件。
- **等价有证据**：parity 基准 6/6 场景一致，比对口径包含内容、工具、参数、步骤状态、对外错误、审批与步数上限；说得出为什么不比对耗时与诊断文本。
- **没有破坏原有行为**：手动循环仍是默认，完整离线测试套件通过；把框架依赖拿掉，应用契约与数据原样成立。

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
