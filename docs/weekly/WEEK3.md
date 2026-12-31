# 第 3 周：从零构建 Agent Loop

参考：配套代码 `weekly-lab/week03/main.py`；项目代码在 `app/agent/loop.py`、`app/agent/models.py` 与 `app/agent/service.py`。本文为原创表述，例子与讲解自写。

周期：2026-12-19，预算投入 3–4 小时。

**状态：已完成。** 5 项任务与 6 项验收均于 2026-12-19 通过。

## 本节目标

- 能不用 Agent 框架，手工实现多步工具任务的执行循环；
- 能给循环加上明确的步数上限，超限时稳定停机并报错；
- 能用 `tool_call_id` 把工具调用与工具结果一一对应起来；
- 能在执行前拒绝未知或不在白名单内的工具；
- 能把工具失败收容成记录在案的失败步骤，而不是让服务崩掉；
- 能输出可查的结构化日志，串起一次运行的每一步。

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

## 动手练习

先跑配套示例，看最小循环的骨架：

```bash
python weekly-lab/week03/main.py
```

示例里 `decide` 根据历史决定下一步：没历史先调 `add` 工具，有结果再给最终回答；未知工具直接报错；无限调工具会被步数上限拦住。自己改一处：让 `decide` 连续调两次工具再回答，观察历史如何累积。

项目任务要点：

- 定义可序列化的运行、步骤、停止原因与模型输出契约；
- 实现无框架的有界循环、工具白名单与调用/结果关联；
- 把循环接入 `POST /agent`，并暴露每一步的结果；
- 收容工具失败、执行步数上限、输出结构化执行日志；
- 完成本周验证与文档，日志用 pytest 的 `caplog` 在 `tests/test_agent_loop.py` 中检查。

## 常见坑

- 循环不设步数上限：模型反复调工具时无限转，时间和 token 一起烧掉；
- 工具结果不带 `tool_call_id` 回填：多调用时结果对不上号，模型上下文错位；
- 先执行再判工具是否合法：未知工具应执行前拒绝，不要等执行层抛错；
- 工具异常直接穿透成 500：应收容为失败步骤，并避免泄露原始异常文本；
- 日志记录参数值：容易把用户数据写进日志，只记参数键即可；
- 改响应时删掉旧字段：`tool`、`args`、`result` 要保留兼容，新字段只做增补。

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
