# 阶段 3 Agent 开发 · 06：MCP（模型上下文协议）

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套代码：`agent-lab/06-mcp/main.py`（纯标准库 JSON-RPC 等价演示 + 图编排最小形态，`python agent-lab/06-mcp/main.py`）。项目落点：`app/mcp/server.py`、`app/mcp/client.py`、`app/mcp/bridge.py`、`app/mcp/schema.py`、`app/mcp/smoke.py`；LangGraph 在 `app/frameworks/langgraph_adapter.py`。项目记录：[WEEK8 MCP](../../../weekly/WEEK8.md) + [WEEK9 可选 LangGraph 编排](../../../weekly/WEEK9.md)（本节末尾单列小节）。

## 本节目标

- 能说清 MCP 解决什么问题：工具以协议形式暴露，客户端先发现再调用；
- 能独立启动一个 stdio 传输的 MCP 服务端，并用异步客户端连接、初始化、发现工具；
- 能把发现到的 MCP 工具桥接进 Agent 的工具注册表，调用走协议而非本地函数；
- 能把发现到的 JSON 输入 schema 转成严格的 Pydantic 模型，参数在本地先校验；
- 能把连接失败、超时、协议错误、工具错误映射成稳定的错误类型，并保证子进程干净退出；
- （LangGraph 小节）先手动后框架、划清框架边界、用一致性证明等价。

## 这篇学什么

第 02 节的工具是进程内函数：加工具要改代码、发版本。MCP（Model Context Protocol）把工具变成协议服务：服务端声明工具清单与输入 schema，客户端连接后先发现（list）再调用（call），工具可以独立进程、独立语言、独立发布。代价是多一层协议与进程管理：超时、错误分型、子进程生命周期都要管。本项目用官方 MCP SDK 把 calculator 做成 stdio 服务端，再桥接回 Agent 注册表，证明同一工具两种形态行为一致。

## 概念讲解

### 三个角色与一条 stdio 通道

服务端 `app/mcp/server.py` 的 `create_server()` 用 FastMCP 暴露 `calculate_tool`，`python -m app.mcp.server` 独立启动，经标准输入输出收发 JSON-RPC 消息。stdio 传输的铁律：stdout 是协议通道，服务端任何杂散输出（print、日志）都会破坏消息帧，日志一律走 stderr。客户端 `app/mcp/client.py` 的 `McpStdioClient` 拉起子进程、初始化会话、发现工具、发起调用，连接/发现/调用三段都有有界超时——超时只设在调用上，连接与发现卡死照样拖住工作流。

### 发现、校验、调用的顺序

桥接层 `app/mcp/bridge.py` 的 `McpToolBridge.discover()` 发现工具，`register()` / `register_discovered_tools()` 把它们注册进 Agent 的 `ToolRegistry`，对循环而言与本地工具无区别——协议细节关在 `app/mcp` 内，不漏到上层。发现到的 JSON schema 先经 `app/mcp/schema.py` 的 `build_arguments_model()` 转成严格 Pydantic 模型，参数在本地校验通过才发协议请求，非法参数不浪费往返；转换器覆盖不了的复杂 schema 显式报错，宁可失败也不生成错误校验模型。示例的 `ToolServer` 用 JSON-RPC 形状演示 list/call/错误返回，真实协议细节（初始化握手、能力协商）由 SDK 处理。

### 失败处理：错误分型与脱敏

`app/mcp/client.py` 的错误类型分四档：`McpConnectionError`、`McpTimeoutError`、`McpProtocolError`、`McpToolError`，桥接后统一映射为工具层稳定错误（如 `TOOL_EXECUTION_FAILED`）。工具错误文本脱敏：`_public_error_message()` 对 POSIX/Windows 绝对路径打码，子进程 stderr 不原样外泄。生命周期收尾：取消或异常时关闭会话并退出子进程，测试覆盖无孤儿关闭；`app/mcp/smoke.py` 的 `run_smoke()` 与 `python -m app.mcp --list` 是离线冒烟入口。当前刻意不把 MCP 工具默认挂进生产注册表，避免启动时额外拉起进程；接入生产前要先想清常驻与重连策略——这是明写的限制，不是遗漏。

怎么证明「走了协议」：冒烟调用返回正确结果，停掉服务端则调用失败；若停了还能算，说明偷偷走了本地函数。

### 小节：LangGraph 编排（原 WEEK9）

先自己写过手动循环（第 02 节），再只选一个框架引入，而不是一上来就绑框架。选型理由记录在 ADR（`docs/adr/0001-agent-framework.md`）：LangGraph 的显式状态与条件路由对应既有 `model → tools → model` 控制流、能调用自有的 `ModelClient` 与 `ToolRegistry`、离线路径小、不绑定单一服务商；交接与托管 Guardrails 成主需求时再改选。

图编排三要素：状态（`app/frameworks/langgraph_adapter.py` 的 `AgentGraphState`，只放可序列化数据，连接/客户端/锁放实例属性不进状态）、节点（`LangGraphAgent` 的模型/工具/收尾节点，只返回局部状态更新，不回写整份拷贝）、条件边（路由函数只看 `pending_calls` 是否为空决定去向，不做业务）。有环的图必须有步数上限，手动循环有的保护图里也要有。开关 `AGENT_ORCHESTRATOR`（manual/langgraph）经校验、写错启动即报错，`/health` 暴露当前选择，手动仍是默认。

边界划分：框架管状态合并、条件路由调度、图流事件分发；应用仍管凭据、工具注册与白名单、参数校验、审批、持久化、SSE 格式、对外错误码。把框架当平台替换（持久化审批全搬进去）边界就消失，换编排等于重写——先问「删掉框架还剩什么」。

等价用证据不用口头：`app/frameworks/benchmark.py` 的六个 parity 场景（多步成功、白名单拒绝、未知工具、工具失败、审批暂停、步数上限）逐项比对内容、工具、参数、步骤状态、对外错误、审批与上限；不比耗时与诊断文本。只测正常路径不算等价，「不顺」的路径才最容易漂移。框架的节点边界事件也不是模型逐 token 流，对外承诺前分清。

## 动手练习

1. 跑示例：发现/schema、协议调用、错误返回、图编排环四组断言。
2. 跑 `python -m app.mcp --list` 看发现到的工具与 schema；停服务端再调用，确认失败证明走协议。
3. 读 `build_arguments_model()`，构造一个不支持的 schema 看它怎样显式报错。
4. 以 `AGENT_ORCHESTRATOR=langgraph` 启动跑 multi 任务，与 manual 对照 steps；跑 parity 基准看 6/6 一致的比对口径。

## 常见坑

- 往 stdout 打日志破坏 stdio 协议帧；日志走 stderr。
- 发现后不校验直接调用；超时只设在调用上；取消后不关子进程留孤儿。
- 错误文本带绝对路径/stderr 外泄；不支持的 schema 悄悄放行。
- 把协议细节漏到上层；MCP 工具默认挂生产注册表不考虑常驻重连。
- （LangGraph）把框架当平台替换、两个框架都上、等价只靠口头、图里忘步数上限、状态塞不可序列化对象、节点回写整份状态、路由函数做业务、开关不校验、只测正常 parity、把节点事件当 token 流。

## 验收（含原 WEEK8 + WEEK9 任务与验收要点）

原 WEEK8 任务：①官方 SDK + 独立 calculator stdio 服务端；②异步 stdio 客户端、有限超时、带类型错误；③桥接进异步工具注册表；④错误/取消/干净关闭/离线冒烟验证；⑤记录流程与边界。原 WEEK9 任务：①ADR 选定 LangGraph 并约束依赖；②用既有契约实现模型/工具/收尾节点；③`AGENT_ORCHESTRATOR` 校验选择并在 `/health` 暴露；④六个 parity 场景与离线基准；⑤记录集成、决策与限制。项目记录见 [WEEK8](../../../weekly/WEEK8.md) 与 [WEEK9](../../../weekly/WEEK9.md)。

自测验收（口诀：先发现、再校验、后调用；错误分型、进程干净退出）：

- [ ] 服务端可经 stdio 独立启动；客户端能连接、初始化、发现、调用；
- [ ] Agent 能发现 calculator 且经协议执行（停服务端则失败）；
- [ ] 工具错误、schema 不合法、超时、取消、关闭失败都映射稳定错误；
- [ ] 能解释为何选 LangGraph、框架与应用的边界、改选条件；
- [ ] langgraph 模式多步任务跑通，parity 6/6 一致，手动仍为默认且全量离线测试通过；
- [ ] 示例断言全过。
