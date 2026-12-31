# 第 3 周：从零构建 Agent Loop

参考：配套代码 `agent-lab/02-tool-loop/main.py`；项目代码在 `app/agent/loop.py`、`app/agent/models.py` 与 `app/agent/service.py`。本文为原创表述，例子与讲解自写。

周期：2026-12-19，预算投入 3–4 小时。

**状态：已完成。** 5 项任务与 6 项验收均于 2026-12-19 通过。

## 本节目标

- 能不用 Agent 框架，手工实现多步工具任务的执行循环；
- 能给循环加上明确的步数上限，超限时稳定停机并报错；
- 能用 `tool_call_id` 把工具调用与工具结果一一对应起来；
- 能在执行前拒绝未知或不在白名单内的工具；
- 能把工具失败收容成记录在案的失败步骤，而不是让服务崩掉；
- 能输出可查的结构化日志，串起一次运行的每一步。

## 这周学什么

对照路线第 3 周：不用 Agent 框架，手写多步工具调用循环。知识点清单如下，本周的每个概念后面几周都会复用——流式、持久化、审批都是挂在这个循环上的。

| 知识点 | 要弄清的问题 | 在本项目里的落点 |
|---|---|---|
| Tool Calling / Function Calling | 模型怎样「要求」调工具，而不是自己执行 | `ModelResponse.tool_calls` 里的 `ToolCall` |
| 工具名称、描述与参数 Schema | 模型靠什么知道有哪些工具、参数长什么样 | `ToolRegistry.schemas` 与 `ToolSpec.to_schema` |
| 工具调用请求与执行结果 | 请求与结果怎样配对回填给模型 | assistant 的 `tool_calls` 与 `role="tool"` 消息的 `tool_call_id` |
| Agent Loop | 一圈做哪几件事，什么时候停 | `app/agent/loop.py` 的 `AgentLoop._stream` |
| 多轮工具调用 | 上一步结果怎样成为下一步输入 | `multi 23*4 -> plan review` 两步串联 |
| 最大执行步数 | 模型不收敛时谁来踩刹车 | `max_steps` 与 `AGENT_MAX_STEPS_EXCEEDED` |
| 工具白名单 | 模型点名的工具为什么不能无条件执行 | `AgentLoop.allowed_tools` 与执行前检查 |
| 工具异常与超时 | 工具坏了怎样不拖垮整次运行 | 失败步骤收容，错误码记录在案 |
| 执行日志 | 事后怎样还原每一步发生了什么 | 结构化 JSON 日志与 `request_id` 串联 |

路线实际任务共八步：保留 `calculator` 与 `make_todo`、统一工具注册与查找、工具定义转模型 Schema、解析工具调用请求、执行并回填结果、允许下一轮调用、设最大步数、记录每轮请求与结果。建议测试任务是「计算 23 乘以 4，然后把结果添加到待办事项中」——必须真的经过两次工具调用，而不是模型直接编一句像样的回答。

## 概念讲解

### Agent Loop 的一圈在做什么

`app/agent/loop.py` 只管轮次循环本身，一圈做四件事：调用模型、校验模型返回、执行被允许的工具、把带关联标识的工具消息追加回对话，然后进入下一圈。模型给出最终回答时循环结束；模型要求调工具时，执行结果回填给模型，由模型决定下一步。这样「先算出 92，再拿 92 建一条待办」这类先后依赖的多步任务，不靠框架、靠这个循环就能串起来。

循环必须有界。模型可能反复要求调同一个工具、永远不给最终回答，没有上限就会无限转下去，烧时间也烧 token。步数上限 `max_agent_steps` 是硬闸门：到达上限立即停机，返回 `AGENT_MAX_STEPS_EXCEEDED`，让调用方明确知道是步数耗尽，而不是含糊的失败。

### 调用与结果的关联：`tool_call_id`

一轮里可能有多个工具调用，结果回填时必须分清哪个结果对应哪次调用。做法是给每次调用一个 `tool_call_id`，assistant 的 `tool_calls` 与随后的 `tool` 消息用同一个标识配对。没有这层关联，模型拿到一堆结果却对不上号，多步任务的上下文就会错位。

### 白名单：执行前先审资格

工具执行前先查白名单：未知工具、或不在允许列表内的工具，直接拒绝，不进入执行。模型说要调什么不等于就能调什么，执行权在服务端。把拒绝放在执行前，还能避免未知工具名一路传到执行层才抛错，错误位置更清晰。

### 数据契约：运行、步骤与停止原因

`app/agent/models.py` 是循环与接口之间的可序列化边界，定义运行（run）、步骤（step）、停止原因（stop reason）与模型输出的契约。已完成、被拒绝、失败三种步骤各有明确的不变式：比如失败步骤必须带失败信息、完成步骤必须带结果，构造时就校验，不会出现「状态说失败、却没有原因」的半成品数据。契约可序列化，意味着一次运行的完整过程能原样存下来、传出去、事后复查。

### 服务层：把运行结果翻译成响应

`app/agent/service.py` 负责翻译：把一次完成的运行变成公开响应；把记录在案的失败、或步数预算耗尽，变成稳定的错误。循环层只管执行与记录，错误长什么样、响应带哪些字段，由服务层统一决定，两层不互相掺和。

### 失败收容：坏步骤记录下来，服务不崩

工具抛异常或参数不合法时，不让异常穿透到接口层变成 500，也不把原始异常文本漏给调用方，而是记成一条失败步骤：哪一步、哪个工具、什么状态，都留在运行记录里。调用方拿到的是稳定的错误，排查时又有完整记录可查。

### 依赖分离与响应兼容

模型调用与工具执行保持为两个独立依赖，所以整条流程能用 `MockModelClient` 跑通，测试结果确定、全程离线。响应保留旧的 `tool`、`args`、`result` 字段，新增 `request_id`、`steps`、`model_calls` 与累计 `usage`：旧调用方不受影响，新调用方能拿到每一步的明细、模型调用次数与 token 用量。

### 结构化日志：一次运行一条链

结构化 JSON 日志包含 `request_id`、步骤、调用标识、工具、参数键、状态、耗时与停止原因。注意只记参数键、不记参数值：排查问题够用，又不把用户数据写进日志。凭 `request_id` 能把同一次运行的所有日志串起来，逐步还原执行过程。

### 一圈的时序：以 multi 任务走一遍

拿 `multi 23*4 -> plan review` 走一遍 `AgentLoop._stream`（`app/agent/loop.py`），看清消息列表怎样生长：

1. 循环先组装初始消息：一条 `system` 消息加一条 `user` 消息，并从注册表取白名单内的工具 Schema；
2. 第 1 次调模型，模型返回要求调 `calculator`（参数为表达式 `23*4`），循环先把这条带 `tool_calls` 的 assistant 消息追加进历史，再执行工具；
3. 执行结果 `92` 以 `role="tool"`、带相同 `tool_call_id` 的消息追加回历史，并记一条完成步骤；
4. 第 2 次调模型，模型看到 `92` 后要求调 `make_todo`，同样先追加 assistant 消息、再执行、再回填结果；
5. 第 3 次调模型，模型不再要求调工具、给出最终文本，循环以 `stopped_reason="completed"` 结束。

两个细节决定成败：一是 assistant 消息必须先于 tool 消息入历史，顺序反了模型就对不上上下文；二是每轮都把完整历史发给模型，模型本身无状态，「记忆」全靠这份消息列表。`MockModelClient` 的 `_multi_step` 与 `_tool_result_map` 就是按这份历史决定下一步的，读它能反推出循环的契约。

### 步数上限数的是模型调用，不是工具个数

`AgentLoop.__init__` 接收 `max_steps`（默认 6，允许 1–20），`_stream` 的循环条件是 `while model_calls < self.max_steps`。注意计数单位是模型调用次数：一轮里模型可以同时要求调多个工具，那只算一步；最终给出回答的那次调用也占一步。所以上限太小时，多步任务可能在「工具都执行完了、只差最终回答」时被截断，返回 `stopped_reason="max_steps"`，服务层 `AgentService.error_for` 再把它映射成 `AGENT_MAX_STEPS_EXCEEDED`。调上限时要把「最终回答那一轮」算进去，而不是只数工具步数。

### 执行前审资格，执行后记结果

单个工具调用的执行收在 `app/agent/runtime.py` 的 `execute_tool_call`：先查工具是否已注册（否则 `TOOL_NOT_FOUND`）、是否在白名单内（否则 `TOOL_NOT_ALLOWED`），都通过才调用 `registry.execute_async` 真正执行；参数不合法、执行抛错、超时分别记成 `TOOL_ARGUMENTS_INVALID`、`TOOL_EXECUTION_FAILED`、`TOOL_TIMEOUT`。无论成败都产出一条 `ToolExecutionStep` 和一条回填给模型的 tool 消息——失败也回填，是为了让模型知道这一步没成、可以换个办法，而不是让循环直接死掉。原始异常文本不进步骤记录，只留错误码与安全文案，避免把内部细节泄露给调用方。

### 契约的不变式：坏数据构造不出来

`app/agent/models.py` 的 `ToolExecutionStep.validate_status_fields` 规定：完成步骤必须有 `result` 且不能带 `error_code`，非完成步骤必须带 `error_code`。`AgentRunResult.validate_completion` 规定：`stopped_reason="completed"` 时必须有非空 `content`。这些不变式把「状态说失败却没有原因」「说完成却没有回答」这类半成品挡在构造期，后续持久化、流式、评估拿到的运行记录因此永远自洽。`AgentService.to_response` 再把运行结果翻译成公开响应，保留旧的 `tool`、`args`、`result` 字段并增补 `steps`、`model_calls`、累计 `usage`，兼容与信息量兼得。

## 动手练习

先跑配套示例，看最小循环的骨架：

```bash
python agent-lab/02-tool-loop/main.py
```

示例里 `decide` 根据历史决定下一步：没历史先调 `add` 工具，有结果再给最终回答；未知工具直接报错；无限调工具会被步数上限拦住。自己改一处：让 `decide` 连续调两次工具再回答，观察历史如何累积。

项目任务要点：

- 定义可序列化的运行、步骤、停止原因与模型输出契约；
- 实现无框架的有界循环、工具白名单与调用/结果关联；
- 把循环接入 `POST /agent`，并暴露每一步的结果；
- 收容工具失败、执行步数上限、输出结构化执行日志；
- 完成本周验证与文档，日志用 pytest 的 `caplog` 在 `tests/test_agent_loop.py` 中检查。

分步练习（配套示例 与项目任务一一对应）：

1. **先跑最小示例**：`python agent-lab/02-tool-loop/main.py`。读 `run_agent(decide, tools, max_steps)`：`decide(history)` 返回调工具或最终回答两种动作，历史列表就是最小版消息历史。再让 `decide` 连续调两次 `add` 才回答，观察历史累积与最终结果。
2. **在示例里复现三种停机**：未知工具、无限调工具被步数上限拦住、正常完成，分别对应项目里的拒绝、超限、完成三种结局，写下三者在项目中的错误码或停止原因。
3. **跑通两步任务并数步数**：启动服务发 `multi 23*4 -> plan review`，核对返回的 `steps` 是两条、`model_calls` 是三——想清楚为什么工具两步、模型三调。
4. **缩小白名单做实验**：在测试或脚本里用只含 `calculator` 的 `allowed_tools` 构造 `AgentLoop`（配合 `MockModelClient` 与默认注册表），发 multi 任务，观察第二步 `make_todo` 被拒绝时步骤记录与最终响应的样子；对照 `tests/test_agent_loop.py` 的 `test_whitelist_rejects_tools_without_executing_them`。
5. **压步数上限**：把 `max_steps` 设为 1 再发 multi 任务，确认返回 `AGENT_MAX_STEPS_EXCEEDED` 且已完成步骤仍在记录里；对照 `test_loop_stops_at_maximum_model_steps` 与 `tests/test_app.py` 的 `test_agent_step_limit_returns_stable_error`。
6. **读日志还原一次运行**：跑 `test_loop_writes_structured_tool_and_run_logs`，看 `caplog` 里怎样按 `request_id` 串起工具与运行日志，并确认日志只记参数键、不记参数值。

## 常见坑

- 循环不设步数上限：模型反复调工具时无限转，时间和 token 一起烧掉；
- 工具结果不带 `tool_call_id` 回填：多调用时结果对不上号，模型上下文错位；
- 先执行再判工具是否合法：未知工具应执行前拒绝，不要等执行层抛错；
- 工具异常直接穿透成 500：应收容为失败步骤，并避免泄露原始异常文本；
- 日志记录参数值：容易把用户数据写进日志，只记参数键即可；
- 改响应时删掉旧字段：`tool`、`args`、`result` 要保留兼容，新字段只做增补。

- 把步数上限理解成工具个数：上限数的是模型调用，最终回答也占一轮，设太小会在临门一脚时截断；
- 先追加 tool 消息、后追加 assistant 消息：历史顺序错了，模型对不上哪次调用的结果；
- 一轮多工具调用共用一个 `tool_call_id`：标识必须逐调用唯一，`ModelResponse.require_output` 会拒绝重复标识；
- 工具失败就抛异常出循环：应收容为失败步骤并回填模型，让它有机会改道，而不是整次运行崩掉；
- 白名单只过滤 Schema、不查执行：模型仍可能点名未暴露的工具，执行前必须再查 `allowed_tools`；
- 忘记累计 usage：每轮 `response.usage` 要用 `add_usage` 累加，否则成本与用量统计只剩最后一轮。

## 本周任务

- [x] W03-T01（[Issue #77](https://github.com/code-chenxi/agent-starter/issues/77) /
  [PR #82](https://github.com/code-chenxi/agent-starter/pull/82)）定义可序列化的运行、步骤、停止原因与模型输出契约。
- [x] W03-T02（[Issue #78](https://github.com/code-chenxi/agent-starter/issues/78) /
  [PR #83](https://github.com/code-chenxi/agent-starter/pull/83)）实现无框架的有界循环、工具白名单与调用/结果关联。
- [x] W03-T03（[Issue #79](https://github.com/code-chenxi/agent-starter/issues/79) /
  [PR #84](https://github.com/code-chenxi/agent-starter/pull/84)）把循环接入 `POST /agent`，并暴露步骤结果。
- [x] W03-T04（[Issue #80](https://github.com/code-chenxi/agent-starter/issues/80) /
  [PR #85](https://github.com/code-chenxi/agent-starter/pull/85)）收容工具失败、执行步数上限，并输出结构化执行日志。
- [x] W03-T05（[Issue #81](https://github.com/code-chenxi/agent-starter/issues/81) /
  [PR #86](https://github.com/code-chenxi/agent-starter/pull/86)）完成第 3 周验证与文档。

## 验收清单

- [x] Agent 能完成 calculator → todo 的顺序任务（两次工具调用）。
- [x] assistant 的 `tool_calls` 与 `tool` 消息用 `tool_call_id` 配对。
- [x] 未知或不在白名单内的工具在执行前被拒绝。
- [x] 到达 `max_agent_steps` 时停机，并返回 `AGENT_MAX_STEPS_EXCEEDED`。
- [x] 工具异常与非法参数变成记录在案的失败步骤，而不是让服务崩掉或泄露原始异常文本。
- [x] 结构化 JSON 日志包含 `request_id`、步骤、调用标识、工具、参数键、状态、耗时与停止原因。

## 验收标准

| 路线验收项 | 判定标准 | 证据 |
|---|---|---|
| 连续调用 2–3 个工具 | multi 任务真实经过 `calculator` 到 `make_todo` 两步，结果 `92` 被传进待办 | `test_loop_runs_sequential_tools_and_correlates_results` + 手工请求 |
| 调用与结果正确关联 | 每条 tool 消息的 `tool_call_id` 与对应调用一致 | `test_loop_passes_tool_results_back_under_matching_call_id` |
| 未授权工具不执行 | 未知或白名单外工具在执行前被拒绝，处理器未被调用 | `test_whitelist_rejects_tools_without_executing_them`、`test_unknown_tool_is_recorded_without_crashing` |
| 达到最大步数停止 | 超限停机并返回 `AGENT_MAX_STEPS_EXCEEDED`，不无限转 | `test_loop_stops_at_maximum_model_steps` |
| 工具失败不崩服务 | 异常与坏参数变成失败步骤，原始异常文本不外泄 | 失败收容相关用例 |
| 有可检查的执行日志 | 日志含 `request_id`、步骤、工具、状态、耗时、停止原因 | `test_loop_writes_structured_tool_and_run_logs`（`caplog`） |

验收时全量 70 passed、全程离线。复核重点是「真的调了两次工具」：看 `steps` 明细与 `model_calls` 计数，而不是只看最终回答像不像——模型编一句像样的回答蒙混过关，正是这周要防的事。

## 运行与验证

```bash
.venv/bin/python -m uvicorn app:app --reload
```

依次试两条路径：

```bash
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 12*8+5"}'

curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"multi 23*4 -> plan review"}'
```

第二个请求先执行 `calculator`，把 `92` 传给 `make_todo`，返回三条互相关联的记录：两条工具步骤，加模型最终回答。

```bash
.venv/bin/python -m pytest -q
```

2026-12-19 验证：**70 passed**，全程离线。日志可在 `tests/test_agent_loop.py` 中用标准 pytest `caplog` 测试检查。

## 小结

本周从零搭出了 Agent Loop 的骨架：循环只管「调模型—校验—执行允许的工具—回填结果」的轮次，契约层把运行与步骤做成可序列化、带不变式的数据，服务层把运行结果翻译成响应与稳定错误。步数上限、白名单、`tool_call_id` 关联、失败收容、结构化日志，这五件套让多步任务既能跑通、又可控可查。模型与工具仍是独立依赖，整条链路离线可测，为下周在同一循环上加流式输出打好了底。
