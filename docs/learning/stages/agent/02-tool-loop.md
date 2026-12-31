# 阶段 3 Agent 开发 · 02：工具调用与 Agent 循环

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套代码：`agent-lab/02-tool-loop/main.py`（纯标准库，`python agent-lab/02-tool-loop/main.py`）。项目落点：`app/agent/loop.py`、`app/agent/runtime.py`、`app/tools/registry.py`、`app/tools/builtin.py`、`app/approvals/service.py`。项目记录：[WEEK3 从零构建 Agent Loop](../../../weekly/WEEK3.md) + [WEEK6 工具扩展、审批与评估](../../../weekly/WEEK6.md) 的工具/审批部分（评估部分在第 07 节）。

## 本节目标

- 能不用 Agent 框架，手工实现多步工具任务的执行循环；
- 能给循环加上明确的步数上限，超限时稳定停机并报错；
- 能用 `tool_call_id` 把工具调用与工具结果一一对应起来；
- 能在执行前拒绝未知或不在白名单内的工具；
- 能把工具失败收容成记录在案的失败步骤，而不是让服务崩掉；
- 能为工具定义带类型的参数模型，错误收敛成稳定错误码；
- 高风险工具必须暂停等人工审批，且模型不能自己批准自己；审批原子认领、幂等。

## 这篇学什么

Agent 不是魔法，是一圈循环：把对话与工具清单给模型 → 模型要么给最终回答、要么点名调工具 → 执行允许的工具 → 把结果回填对话 → 再问模型，直到回答或超限。这一节先手工写这圈循环（框架在第 06 节再引入），再给它装上安全闸：白名单、参数校验、失败收容、危险动作审批。工具面从最初的 calculator 扩到五个带类型工具：`calculator`、`make_todo`、`word_count`、`convert_units`、`delete_record`（`app/tools/builtin.py`），全部经 `app/tools/registry.py` 的 `ToolRegistry` 注册。

## 概念讲解

### 一圈在做什么：以 multi 任务走一遍

`app/agent/loop.py` 的 `AgentLoop.stream()` 是循环本体（`run()` 只是收齐它的事件）。一轮：调模型 → 校验响应（第 01 节）→ 若有工具调用，逐个审资格、执行、回填 → 若是最终回答，结束。multi 任务（calculator 算出 92 再 make_todo 记下）真实经过两次工具调用，结果被传进待办——验收看的是 `steps` 明细与模型调用计数，不是最终回答像不像；模型编一句像样的回答蒙混过关，正是要防的事。

数据契约在 `app/agent/models.py`：`AgentEvent`（流式事件）、`ToolExecutionStep`（一步的工具、参数摘要、状态、耗时）、`AgentRunResult`（最终内容、步骤、用量、停止原因）。契约带不变式：坏数据构造不出来，而不是构造出来再到处判空。`app/agent/service.py` 的 `AgentService` 把运行结果翻译成接口响应与稳定错误（`error_for` / `to_response`），循环本身不感知 HTTP。

### 步数上限数的是模型调用

`max_steps`（配置 `AGENT_AGENT_MAX_STEPS`，1–20）限制模型调用轮次，最终回答也占一轮。设太小会在临门一脚截断，设太大则模型反复调工具时时间和 token 一起烧。超限停机返回 `AGENT_MAX_STEPS_EXCEEDED`。另有每轮工具调用数、工具结果/参数字符数上限（`app/agent/runtime.py` 的 `cap_tool_calls`、`truncate_text` 等），防单轮失控与上下文爆炸。

### 调用与结果的关联：tool_call_id

回填顺序与标识是硬规则：先追加 assistant 的 tool_calls 消息，再逐个追加带相同 `tool_call_id` 的 tool 结果消息。一轮多调用时每个 id 唯一（第 01 节校验已保证），结果对号入座，模型才知道哪次调用得到什么。顺序反了或 id 共用，上下文就错位，模型行为变得不可解释。`app/agent/runtime.py` 的 `execute_tool_call()` 负责单次执行的校验、超时与结果包装，`add_usage()` 累计每轮用量（忘累计则成本只剩最后一轮）。

### 白名单：执行前先审资格

循环构造时定下 `allowed_tools`；模型点名的工具不在白名单或不存在，执行前拒绝、记为失败步骤，处理器根本不被调用。只过滤给模型看的 schema 不够——模型仍可能点名未暴露的工具，执行前必须再查。工具参数经注册表的参数模型校验（`extra="forbid"`），未知工具、非法参数、执行失败分别收敛成稳定错误码。`calculator` 用 `ast` 白名单节点求值，绝不用 `eval`：模型给的字符串是不可信输入。

### 失败收容：坏步骤记录下来，服务不崩

工具抛异常或参数非法，不穿透成 500，而是记为失败步骤、把错误内容回填模型，让它有机会改道（换参数、换工具、或向用户说明）。原始异常文本不外泄（可能含路径与内部细节），对外只有稳定错误码。结构化日志串起一次运行：`request_id`、步骤、调用标识、工具、参数键（只记键不记值，防用户数据进日志）、状态、耗时、停止原因。

响应兼容也要守：早期字段 `tool`、`args`、`result` 保留，新字段只做增补，改响应不删旧字段。

### 审批：高风险动作先暂停

`delete_record` 这类有副作用的高风险工具，执行前暂停：任务状态变 `awaiting_approval`，审批记录落 SQLite（重启不丢），等外部接口 `POST /approvals/{id}/approve|reject` 决定。纪律有四条：

- 模型不能自己批准：审批只认外部接口，模型输出里任何「已批准」说法都不算数；
- 执行用暂停时存下的工具名与参数，防中途篡改（`app/approvals/service.py` 的 `ApprovalService.approve` / `_execute_once`）；
- 原子认领与幂等：重复批准/拒绝（连点、网络重试）只有一个生效，副作用至多执行一次；
- 过期作废：审批有 TTL（`AGENT_APPROVAL_TTL_SECONDS`），任务已结束时迟到的批准返回 `TOOL_APPROVAL_STALE`，不把工具补跑一遍。

示例把循环与审批门压在一个文件里演示：白名单拒绝、暂停、批准后用存下参数执行一次、步数上限。

## 动手练习

1. 跑示例，把 decide 改成三步工具链，确认 steps 与 call_id 配对；再让它无限调工具看步数上限。
2. 读 `AgentLoop.stream()`，标出一轮里校验、白名单、执行、回填、用量累计各在哪段。
3. 触发一次 `delete_record` 不批准，查任务状态与审批记录；再重复批准两次，确认只执行一次。
4. 给工具注册表加一个带类型参数的新工具，写清参数模型与失败错误码，并补一条白名单外拒绝用例的思路。

## 常见坑

- 循环不设步数上限；把上限理解成工具个数而非模型调用轮次。
- 工具结果不带 `tool_call_id` 回填，或先追加 tool 后追加 assistant。
- 先执行再判工具合法；白名单只过滤 schema 不查执行。
- 工具异常穿透成 500 或泄露原始异常文本；日志记录参数值。
- 改响应删旧字段，破坏已有调用方。
- 让模型自己批准；审批只存内存；批准时重新拼参数；过期审批照样执行；审批不幂等重复执行副作用。
- 用 `eval` 实现计算器；参数不校验就执行。

## 验收（含原 WEEK3 + WEEK6 工具/审批任务与验收要点）

原 WEEK3 任务：①定义运行/步骤/停止原因/模型输出契约；②无框架有界循环、白名单、调用/结果关联；③接入 `POST /agent` 暴露步骤；④收容工具失败、步数上限、结构化日志；⑤验证与文档。原 WEEK6 工具/审批任务：①新增 `word_count`、`convert_units` 带类型校验；②高风险 `delete_record`、落库审批、批准/拒绝接口、幂等与旧库迁移。项目记录见 [WEEK3](../../../weekly/WEEK3.md)（验收 70 passed）与 [WEEK6](../../../weekly/WEEK6.md)。

自测验收：

- [ ] Agent 能完成 calculator → todo 顺序任务，steps 与 `model_calls` 可查；
- [ ] assistant 的 tool_calls 与 tool 消息用 `tool_call_id` 配对；
- [ ] 未知/白名单外工具执行前被拒绝，处理器未被调用；
- [ ] 到达步数上限停机并返回 `AGENT_MAX_STEPS_EXCEEDED`；
- [ ] 工具异常与非法参数变成失败步骤，不崩服务、不泄露原始异常；
- [ ] 结构化日志含 request_id、步骤、工具、状态、耗时、停止原因；
- [ ] 高风险工具未批准停在 `awaiting_approval` 且未执行；重复批准只执行一次；过期批准作废；
- [ ] 示例断言全过。
