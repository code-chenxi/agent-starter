# 第 8 周：MCP

参考：配套代码 `weekly-lab/week08/main.py`；项目代码位置 `app/mcp/`（`server.py`、`client.py`、`schema.py`、`bridge.py`）。本文为原创表述，例子自写。

周期：2026-12-19。预算：4–5 小时。目标：通过 MCP 暴露一个已有工具，用异步客户端消费它，并让 Agent Loop 经协议调用该工具。

**状态：已完成。** 全部 5 项任务与 5 项验收检查已于 2026-12-19 通过，共 **177 个离线测试**。

## 本节目标

- 能说清 MCP 解决什么问题：工具以协议形式暴露，客户端先发现再调用；
- 能独立启动一个 stdio 传输的 MCP 服务端，并用异步客户端连接、初始化、发现工具；
- 能把发现到的 MCP 工具桥接进 Agent 的工具注册表，调用走协议而非本地函数；
- 能把发现到的 JSON 输入 schema 转成严格的 Pydantic 模型，参数在本地先校验；
- 能把连接失败、超时、协议错误、工具错误映射成稳定的错误类型，并保证子进程干净退出。

## 这周学什么

路线图第 8 周的学习内容是 MCP 的 Host、Client、Server 三个角色、Tools、工具发现、工具参数 Schema、MCP Server、MCP Client、调用结果与错误处理、连接生命周期。实际任务只有一条主线：选一个已有工具（计算器），用 Python MCP SDK 做成 Server，让自己的 Agent 经协议发现并调用它，并验证调用确实走了协议而不是直调原函数。

| 知识点 | 在项目哪里看 | 学到什么程度算过 |
| --- | --- | --- |
| Host / Client / Server 分工 | `app/mcp/` 全包；Agent 侧经 `app/mcp/bridge.py` 接入 | 能指出本项目里谁扮演哪个角色 |
| stdio 传输 | `app/mcp/server.py` 的 `create_server()`、`main()`；`app/mcp/smoke.py` 的 `local_server_parameters()` | 能解释为什么不占端口、消息走哪条通道 |
| 工具注册与类型标注 | `server.py` 的 `calculator_tool()`、`calculate_tool()` | 知道参数 schema 从何而来 |
| 客户端会话生命周期 | `app/mcp/client.py` 的 `McpStdioClient`（`__aenter__` / `__aexit__` / `close()`） | 能说清子进程何时起、何时关 |
| 工具发现 | `McpStdioClient.list_tools()`；`McpToolDefinition` | 能打印发现到的工具名与 schema |
| schema 转 Pydantic 模型 | `app/mcp/schema.py` 的 `build_arguments_model()` | 能指出必填、枚举、可空、范围约束如何映射 |
| 桥接进注册表 | `bridge.py` 的 `McpToolBridge.discover()`、`register()`、`register_discovered_tools()` | 能解释 Agent Loop 为什么无感知 |
| 异步执行路径 | `app/tools/registry.py` 的 `ToolRegistry.execute_async()` | 能区分同步工具与异步处理器的走法 |
| 错误分型与脱敏 | `client.py` 的四个 `Mcp*Error`、`_public_error_message()` | 能把五类失败对号入座 |
| 离线冒烟 | `app/mcp/__main__.py`、`smoke.py` 的 `run_smoke()` | 一条命令完成发现加调用且无需密钥 |

前置知识是阶段 1 的 async 基础与第 6 周的工具注册表：本周不改 Agent Loop 的调用方式，只给注册表加一种「处理器在别的进程里」的工具。

## 概念讲解

### 为什么用协议暴露工具

前几周的工具都是进程内的 Python 函数，Agent 直接调用。MCP（Model Context Protocol）把工具搬到协议层：服务端声明自己提供哪些工具、每个工具的参数 schema 是什么，客户端连接后先发现工具清单，再按 schema 发起调用。这样工具可以跑在另一个进程甚至另一台机器上，Agent 不需要知道工具的实现细节，只认协议。本周只暴露一个已有的 `calculator` 工具，把链路走通。

### 架构：五块分工

1. `app/mcp/server.py` 创建一个 `FastMCP` 服务端，把有界的计算器作为带类型的工具经 stdio 暴露。stdio 传输即通过子进程的标准输入输出收发协议消息，不占网络端口。
2. `app/mcp/client.py` 独占一个子进程和一个已初始化的 `ClientSession`：捕获子进程的 stderr，给连接与请求都设超时，返回带类型的工具定义与调用结果。
3. `app/mcp/schema.py` 把发现到的 JSON 输入 schema 转成严格的 Pydantic 模型，覆盖必填字段、枚举、可空值，以及常见的长度与范围约束。转换在本地完成，参数不合法时在发出调用之前就被拦下。
4. `app/mcp/bridge.py` 把协议支撑的 `ToolSpec` 处理器注册进工具表：非法参数在本地失败，不发请求；MCP 侧的失败则转成工具错误。
5. `ToolRegistry.execute_async` 负责等待异步处理器；同步工具与人工审批继续走原有的同步路径，两条路径互不干扰。

传输与协议细节全部关在 `app/mcp` 包内，Agent Loop 看到的只是普通的已注册工具——这是桥接层的价值：上层不用感知工具到底是本地函数还是远程协议。

### 失败处理：错误分型

| 失败情形 | 对外结果 |
| --- | --- |
| 服务端无法启动，或会话未连接 | `McpConnectionError` |
| 连接、发现或调用超过超时 | `McpTimeoutError` |
| 协议或 SDK 错误，或工具 schema 畸形 | `McpProtocolError` |
| 服务端返回工具错误 | `McpToolError`，文本经脱敏处理 |
| Agent 调用的桥接工具失败 | `TOOL_EXECUTION_FAILED` |

子进程的 stderr 被捕获，不会出现在接口或客户端的错误消息里；工具错误文本中的绝对路径（POSIX 与 Windows 两种）都会被打码。原因很直接：错误消息会流到调用方甚至日志聚合系统，里面不该带本机目录结构这类内部信息。

超时与取消同样要收尾干净：连接、发现、调用各自有界超时，取消时会话与子进程都要关闭，不能留下孤儿进程占着资源。

### 当前局限

- 本里程碑只暴露一个工具 `calculator`；发现与桥接是通用的，但其他内置工具尚未导出；
- MCP 客户端按工作流连接，不维护共享的常驻守护进程；
- MCP 工具调用出现在离线冒烟与 Agent 测试里，不进默认的生产 `/agent` 注册表，启动时不会额外拉起进程；
- 动态 schema 转换器只覆盖本地 MCP 工具需要的 JSON Schema 子集，不支持的复杂 schema 结构会显式报错，而不是悄悄放行。

### 三个角色与一条 stdio 通道

MCP 里 Host 是承载模型的应用程序，Client 是 Host 内与某个 Server 一对一连接的组件，Server 暴露工具等能力。本项目中 Agent 应用是 Host，`McpStdioClient` 是 Client，`app/mcp/server.py` 起的子进程是 Server。stdio 传输下 Client 拉起 Server 子进程，协议消息（JSON-RPC）走子进程的 stdin/stdout，日志与诊断只能走 stderr——这正是 `client.py` 要捕获 stderr 的原因：它既不能污染协议通道，也不能原样漏给调用方。

服务端 `create_server()` 建 `FastMCP` 实例，`calculator_tool()` 用类型标注声明参数，SDK 据此生成工具的输入 schema；真正的计算复用 `app/tools/builtin.py` 的有界 `calculator()`（经 `calculate_tool()` 转接），所以协议化没有复制一份计算逻辑，安全边界（只许四则运算、结果有限）与本地工具一致。

### 发现、校验、调用的顺序

`McpStdioClient.__aenter__` 完成拉起子进程与会话初始化（协议握手），`list_tools()` 返回带类型的 `McpToolDefinition` 列表（名字、说明、输入 schema、注解）。`McpToolBridge.discover()` 拿到清单后，`register()` 为每个工具用 `build_arguments_model()` 把 JSON Schema 转成严格 Pydantic 模型，再把异步处理器注册进 `ToolRegistry`。之后 Agent 调用时，`ToolRegistry.execute_async()` 先用本地模型校验参数，非法参数当场失败、不发协议请求；合法才经 `McpStdioClient.call_tool()` 发起调用，结果渲染成文本返回。

本地先校验有两重意义：省一次注定失败的往返；更重要的是不把未经校验的模型输出直接送进另一个进程。`app/mcp/schema.py` 的转换覆盖必填字段、枚举、可空值与常见长度/范围约束，覆盖不了的复杂结构显式抛错——宁可注册失败，也不要生成一个看似能用、实际放行非法参数的模型。

### 生命周期与收尾

客户端按工作流连接：`async with McpStdioClient(...)` 进入时建连，退出时 `close()` 关闭会话并终止子进程，异常与取消路径同样走 `__aexit__`。连接、发现、调用三段各有超时，超时抛 `McpTimeoutError` 并触发收尾，不留孤儿进程。默认生产 `/agent` 注册表不挂 MCP 工具，启动时不会额外拉起进程；MCP 路径出现在离线冒烟与 Agent 测试里，这是有意的边界——先证明链路正确，再决定是否常驻。

### 怎么证明「走了协议」

验收时最容易自欺的是其实直调了本地函数。证据链有三环：冒烟命令 `python -m app.mcp --list` 打印的是服务端发现到的 schema，本地函数没有这一步；调用时服务端是独立子进程，停掉它调用即失败；测试覆盖真实 stdio 调用、未知工具、参数不合法、工具失败、超时、取消与无孤儿关闭。能当场演示「杀掉服务端进程后调用报错、重启后恢复」，才算协议链路真的通了。

## 动手练习

先跑配套示例，体会 MCP 风格的 JSON-RPC 工具桥：

```bash
python weekly-lab/week08/main.py
```

示例用一个极简 `ToolServer` 演示协议骨架：`tools/list` 返回工具清单，`tools/call` 按名调用，未知方法以 error 对象返回而不是让进程崩溃。看懂「先列工具、再调工具、错误走协议」这三件事，再看项目如何用官方 SDK 把同一链路做成真实的 stdio 子进程通信。

再到项目里动手，任务要点如下：

1. 引入官方 MCP SDK 与独立的计算器 stdio 服务端；
2. 实现异步 stdio 客户端，带有限超时与带类型的错误；
3. 把发现到的 MCP 工具桥接进异步 Agent 工具注册表；
4. 验证 MCP 错误、取消、干净关闭与离线冒烟命令；
5. 记录 MCP 流程、命令与边界。

手动冒烟一遍真实协议链路（命令见「运行与验证」）：先 `--list` 看发现到的工具 schema，再传一个表达式看计算结果。冒烟命令不需要模型 API 密钥——注意密钥只放本地 `.env`，不要写进文档或代码。

### 分级练习（先示例、再项目、后自测）

1. **读示例**：`weekly-lab/week08/main.py` 的 `ToolServer.handle()` 用手写 JSON-RPC 演示 `tools/list` 与 `tools/call`，未知方法返回 error 对象。指出它与真实 MCP 的差距：没有初始化握手、没有 schema、没有子进程与传输层。
2. **改示例**：给示例加一个 `tools/call` 调不存在工具的用例，确认走 error 分支而非崩溃；再把请求 `id` 改掉，观察响应如何回带同一个 `id`，理解请求—响应配对。
3. **读项目**：依次读 `app/mcp/server.py`、`client.py` 的 `list_tools()` / `call_tool()`、`schema.py` 的 `build_arguments_model()`、`bridge.py` 的 `register()`，画出一次调用从 Agent 到子进程再返回的时序，并标出参数在哪一步被校验。
4. **动手验证**：跑 `.venv/bin/python -m app.mcp --list` 看发现到的 schema，跑 `.venv/bin/python -m app.mcp '12*8+5'` 确认返回 `101`；再传一个非法表达式，观察错误如何被分型与脱敏。
5. **编程调用**：照「运行与验证」的代码片段在单个事件循环里发现并调用 `calculator`，故意传错类型参数，确认失败发生在本地校验、没有发出协议请求。
6. **自测题**：Host、Client、Server 在本项目各是谁？为什么 stderr 必须捕获？schema 转换遇到不支持的结构为什么要显式报错而不是放行？

## 常见坑

- **把协议细节漏到上层**：Agent Loop 只应看到普通注册工具，传输与会话管理关在 `app/mcp` 内。
- **参数不校验就发请求**：发现到的 schema 先转 Pydantic 模型在本地校验，非法参数不该浪费一次协议往返。
- **超时不设界**：连接、发现、调用都要有超时，否则子进程卡死会把整个工作流拖住。
- **错误消息带内部信息**：子进程 stderr 与绝对路径不能原样外泄，工具错误文本要脱敏。
- **子进程变孤儿**：取消或异常时必须关闭会话并退出子进程，测试要覆盖无孤儿关闭。
- **不支持的 schema 悄悄放行**：转换器覆盖不了的复杂结构应显式报错，宁可失败也不要生成错误的校验模型。

- **往 stdout 打日志**：stdio 传输下 stdout 是协议通道，服务端任何杂散输出都会破坏消息帧；日志走 stderr。
- **发现后不校验直接调用**：schema 先转本地模型校验，非法参数不发请求。
- **超时只设在调用上**：连接与发现同样可能卡死，三段都要有界超时。
- **取消后不关子进程**：异常与取消路径必须走统一收尾，测试要断言无孤儿进程。
- **错误文本带绝对路径**：`_public_error_message()` 对 POSIX 与 Windows 路径打码，stderr 不外泄。
- **把 MCP 工具默认挂进生产注册表**：本里程碑刻意不挂，避免启动时额外拉起进程；接入生产前先想清常驻与重连策略。

## 验收标准

对照路线图第 8 周验收逐项自查：

| 验收项 | 怎么验 | 通过长什么样 |
| --- | --- | --- |
| Server 能独立启动 | `.venv/bin/python -m app.mcp.server` | 进程起得来，等待 stdio 消息 |
| Client 能连接 | `.venv/bin/python -m app.mcp --list` | 完成初始化并列出工具 schema |
| Agent 能发现工具 | 桥接后查注册表工具名 | 清单里有 `calculator` |
| Agent 经协议调用 | 冒烟调用并停服务端对照 | 返回正确结果，停服务端则失败 |
| 工具错误正确处理 | 非法参数、未知工具、超时用例 | 分别映射为稳定错误类型与 `TOOL_EXECUTION_FAILED` |

自检口诀：先发现、再校验、后调用；错误分型、进程干净退出。

## 本周任务

- [x] W08-T01（[Issue #127](https://github.com/code-chenxi/agent-starter/issues/127) /
  [PR #132](https://github.com/code-chenxi/agent-starter/pull/132)）引入官方 MCP
  SDK 与独立的计算器 stdio 服务端。
- [x] W08-T02（[Issue #128](https://github.com/code-chenxi/agent-starter/issues/128) /
  [PR #133](https://github.com/code-chenxi/agent-starter/pull/133)）实现异步
  stdio 客户端，带有限超时与带类型的错误。
- [x] W08-T03（[Issue #129](https://github.com/code-chenxi/agent-starter/issues/129) /
  [PR #134](https://github.com/code-chenxi/agent-starter/pull/134)）把发现到的
  MCP 工具桥接进异步 Agent 工具注册表。
- [x] W08-T04（[Issue #130](https://github.com/code-chenxi/agent-starter/issues/130) /
  [PR #135](https://github.com/code-chenxi/agent-starter/pull/135)）验证 MCP
  错误、取消、干净关闭与离线冒烟命令。
- [x] W08-T05（[Issue #131](https://github.com/code-chenxi/agent-starter/issues/131) /
  [PR #136](https://github.com/code-chenxi/agent-starter/pull/136)）记录 MCP
  流程、命令与边界。

## 验收清单

- [x] MCP 服务端可经 stdio 独立启动。
- [x] MCP 客户端能连接、初始化、发现工具并发起调用。
- [x] Agent 能从 MCP 服务端发现 `calculator`。
- [x] Agent 经协议执行 `calculator`，而不是调用本地 Python 函数。
- [x] 工具错误、schema 参数不合法、超时、取消与关闭失败都映射为稳定错误。

## 运行与验证

服务端通常作为客户端拥有的子进程运行：

```bash
.venv/bin/python -m app.mcp.server
```

经真实 MCP 协议发现工具并跑一次调用：

```bash
.venv/bin/python -m app.mcp --list
.venv/bin/python -m app.mcp '12*8+5'
```

冒烟命令会启动本地服务端、初始化会话、列出工具 schema、调用 `calculator`，然后关闭会话并退出子进程。

在单个事件循环里以编程方式使用：

```python
from app.mcp.bridge import register_discovered_tools
from app.mcp.client import McpStdioClient
from app.mcp.smoke import local_server_parameters

async with McpStdioClient(local_server_parameters()) as client:
    registry = await register_discovered_tools(client)
    result = await registry.execute_async("calculator", {"expr": "6*7"})
```

运行完整的离线测试套件：

```bash
.venv/bin/python -m pytest -q
```

2026-12-19 的验证结果：

- `177 passed`，只有既有的 Starlette/httpx 警告；
- 发现、真实 stdio 调用、参数不合法、未知工具、工具失败、超时、取消与无孤儿关闭均有覆盖；
- `python -m app.mcp '12*8+5'` 在没有模型 API 密钥时返回 `101`。

## 小结

本周把 `calculator` 从进程内函数变成了协议工具：`FastMCP` 服务端经 stdio 暴露，异步客户端负责子进程与会话生命周期，schema 转换让参数在本地先校验，桥接层则让 Agent Loop 对协议无感知。错误分型、超时有界、stderr 与路径脱敏、子进程干净退出，是这条链路能进生产的前提。
