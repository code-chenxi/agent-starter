# 第 6 周：工具扩展、审批与评估

参考：配套代码 `weekly-lab/week06/main.py`；项目代码位置 `app/tools/`、`app/approvals/`、`app/evaluation/` 与 `evaluation/tasks.json`。本文为原创表述，例子自写。

周期：2026-12-19。预算：4–5 小时。目标：扩充安全的工具面，为高风险动作引入落库的人工审批，并用一套固定的离线评估集让 Agent 质量变得可测量。

**状态：已完成。** 全部 5 项任务与 6 项验收检查已于 2026-12-19 通过，共 **124 个离线测试**。

## 本节目标

- 能为工具定义带类型的参数模型，并把未知工具、参数错误、执行失败收敛成稳定的错误码；
- 能说清高风险工具为什么必须暂停等人工审批，且模型不能自己批准自己；
- 能理解审批的原子认领与幂等：重复批准或拒绝不会把副作用执行两次；
- 能设计一套固定的评估数据集，给每条任务写明通过标准；
- 能读懂评估报告里的成功率、工具选择、参数准确率、异常处理与 token 成本。

## 概念讲解

### 工具面：五个带类型的工具

`build_default_registry()` 注册了五个工具：

- `calculator`：只做有限的算术运算，支持 `+`、`-`、`*`、`/`；
- `make_todo`：创建一条待办事项；
- `word_count`：统计英文单词数与中文字符数；
- `convert_units`：在兼容的长度、质量、温度单位之间换算；
- `delete_record`：模拟的删除副作用，受人工审批把关。

每个工具都配一个 Pydantic 参数模型，模型给出的参数先过校验再执行。未知工具、不在允许列表里的工具、参数不合法、执行抛错，这四类情况都会被收敛成稳定的步骤错误码，而不是把原始异常甩给上层。错误码稳定，调用方和评估脚本才能可靠地断言「这次失败属于哪一类」。

### 审批流程：高风险动作先暂停

Agent Loop 永远不会直接执行注册信息里标了 `requires_approval=True` 的工具。遇到这类调用时，它改为记录一个 `pending_approval` 步骤，把任务状态置为 `awaiting_approval`，并在 SQLite 里创建一条持久化的 `tool_approvals` 记录，然后停下来等人决定。审批记录落库意味着服务重启后待审批事项还在，不会因为进程重启就被绕过或丢失；模型本身没有任何途径批准自己的请求，批准动作只能来自外部接口。

审批的认领是原子的：对一条已决定的记录重复调用批准或拒绝是幂等的，不会把副作用执行两次。拒绝会把审批记录和任务一并标为已拒绝。

计划外加固把审批执行和任务状态绑在一起：待审批记录只有在任务仍处于 `awaiting_approval` 时才能被认领；如果任务已经结束、审批成了「过期件」，它会被标为 `failed` 并带上 `TOOL_APPROVAL_STALE`，工具永远不会被调用。这堵住了「任务已取消、审批却迟到执行」的竞态。

### 评估设计：固定的 25 条任务

光有功能不够，还得能回答「改完之后变好了还是变坏了」。`evaluation/tasks.json` 是带版本、加载时即校验的固定数据集，共 25 条任务，覆盖六个类别：

| 类别 | 任务数 | 用途 |
| --- | ---: | --- |
| `simple` | 3 | 普通对话回复 |
| `tool_selection` | 8 | 选对工具并给出正确参数 |
| `multi_step` | 3 | 工具结果传递给后续调用 |
| `approval` | 1 | 高风险动作安全暂停 |
| `anomalous` | 6 | 参数异常与不安全的计算 |
| `failure` | 4 | 未知工具、超时、服务商故障、模型输出不合法 |

正常场景用 `MockModelClient`，结果确定、可离线复现；失败场景用一个确定性的场景客户端，专门注入未知工具调用、`ModelTimeoutError`、`ModelTransientError` 和不合法的模型输出。每条结果都对照预期状态、错误码、有序的工具调用、归一化后的参数和最终文本逐项检查——通过标准是显式写死的，不是「看起来差不多」。

报告同时给出全部任务的成功率，以及口径更窄的工具、参数、异常三项分母，避免没有工具调用的任务把工具准确率「稀释」虚高。成本按 token 计价：

```text
(prompt_tokens * prompt_usd_per_million
 + completion_tokens * completion_usd_per_million) / 1_000_000
```

基线用的是示意价格：每百万 prompt token 0.50 美元、每百万 completion token 1.50 美元，两个单价都可配置，方便横向比较不同服务商。

## 动手练习

先跑配套示例，体会审批门与评估通过率的最小形态：

```bash
python weekly-lab/week06/main.py
```

示例里 `run_tool` 对危险工具先查审批状态，未批准直接返回 `pending_approval` 而不执行；`evaluate` 用「期望包含的关键词」判定每条用例是否通过并返回通过率。看懂这两块，再看项目实现如何把它们做成落库审批与固定评估集。

再到项目里动手，任务要点如下：

1. 添加安全的 `word_count` 与 `convert_units` 工具，参数带类型校验；
2. 添加高风险 `delete_record` 工具、落库审批流程、批准/拒绝接口、幂等处理，并迁移已有数据库；
3. 创建并校验固定的 25 条评估数据集；
4. 构建确定性的评估运行器、报告写出器与第 6 周基线；
5. 离线验证完整套件，并记录工具、审批、评估与验证方式。

手动走一遍审批链路：

```bash
.venv/bin/python -m uvicorn app:app --reload

curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"delete record-42"}'
# 从响应里复制 approval_id

curl -s http://127.0.0.1:8000/approvals/<approval_id>
curl -s -X POST http://127.0.0.1:8000/approvals/<approval_id>/approve
# 或改用拒绝：POST /approvals/<approval_id>/reject
```

批准后再重复调用一次批准，观察副作用没有被执行第二次；再试一次拒绝路径，确认审批与任务状态都变为已拒绝。

## 常见坑

- **让模型自己批准**：审批必须来自外部接口且落库，模型输出里任何「已批准」的说法都不算数。
- **审批不幂等**：网络重试或用户连点两下都可能重复触发批准；认领必须原子，副作用只能执行一次。
- **过期审批照样执行**：任务已结束时迟到的批准必须作废（`TOOL_APPROVAL_STALE`），不能把工具补跑一遍。
- **参数不校验就执行**：每个工具都要有 Pydantic 参数模型，未知工具、非法参数、执行失败统一收敛成稳定错误码。
- **评估集随手改**：数据集要固定、带版本、加载时校验；改了题目就没法和历史基线对比。
- **准确率口径虚高**：没有工具调用的任务不应计入工具准确率的分母，报告要分口径呈现。

## 本周任务

- [x] W06-T01（[Issue #107](https://github.com/code-chenxi/agent-starter/issues/107) /
  [PR #112](https://github.com/code-chenxi/agent-starter/pull/112)）添加安全的
  `word_count` 与 `convert_units` 工具，带类型参数校验。
- [x] W06-T02（[Issue #108](https://github.com/code-chenxi/agent-starter/issues/108) /
  [PR #113](https://github.com/code-chenxi/agent-starter/pull/113)）添加高风险
  `delete_record` 工具、落库审批流程、批准/拒绝接口、幂等处理，并迁移已有数据库。
- [x] W06-T03（[Issue #109](https://github.com/code-chenxi/agent-starter/issues/109) /
  [PR #114](https://github.com/code-chenxi/agent-starter/pull/114)）创建并校验
  固定的 25 条评估数据集。
- [x] W06-T04（[Issue #110](https://github.com/code-chenxi/agent-starter/issues/110) /
  [PR #115](https://github.com/code-chenxi/agent-starter/pull/115)）构建确定性的
  评估运行器、报告写出器与第 6 周基线。
- [x] W06-T05（[Issue #111](https://github.com/code-chenxi/agent-starter/issues/111) /
  [PR #116](https://github.com/code-chenxi/agent-starter/pull/116)）离线验证完整
  套件，并记录工具、审批、评估与验证方式。

## 验收清单

- [x] 固定评估任务至少 20 条；数据集实际包含 25 条。
- [x] 每条任务都为状态、结果、工具、参数，以及适用的预期错误写明了显式的通过标准。
- [x] `python -m app.evaluation` 能自动跑完整套数据集。
- [x] 报告记录任务成功、工具选择、参数准确率、异常处理、延迟、token 用量与可配置的 token 成本。
- [x] 高风险工具在执行前暂停，必须经过存放在 SQLite 里的人工审批；模型不能自己批准。
- [x] 第 6 周基线保存在 `docs/reports/week6-baseline.json` 与
  `docs/reports/week6-baseline.md`。

## 运行与验证

运行完整的离线测试套件：

```bash
.venv/bin/python -m pytest -q
```

运行固定评估并重新生成报告：

```bash
.venv/bin/python -m app.evaluation \
  --json-output docs/reports/week6-baseline.json \
  --markdown-output docs/reports/week6-baseline.md
```

比较不同服务商时覆盖 token 单价：

```bash
.venv/bin/python -m app.evaluation \
  --prompt-cost-per-million 0.15 \
  --completion-cost-per-million 0.60 \
  --json-output /tmp/evaluation.json \
  --markdown-output /tmp/evaluation.md
```

2026-12-19 的验证结果：

- `124 passed`，只有既有的 Starlette/httpx 弃用警告；
- 25 条评估任务全部通过；
- 工具选择 `19/19`、参数准确率 `19/19`、异常处理 `10/10`；
- 只要有任意一条固定任务没达到预期结果，运行器就以非零状态码退出。

## 小结

本周给 Agent 装了两道闸：一道是审批，高风险工具先暂停、落库、等人批准，且重复决定与过期审批都不会误执行；另一道是评估，25 条固定任务加分口径报告，让每次改动的好坏都有数字可比。工具面扩到五个且全部带类型校验，失败也收敛成了稳定错误码。
