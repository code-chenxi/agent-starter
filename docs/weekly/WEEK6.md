# 第 6 周：工具扩展、审批与评估

参考：配套代码 `agent-lab/02-tool-loop/main.py`；项目代码位置 `app/tools/`、`app/approvals/`、`app/evaluation/` 与 `evaluation/tasks.json`。本文为原创表述，例子自写。

周期：2026-12-19。预算：4–5 小时。目标：扩充安全的工具面，为高风险动作引入落库的人工审批，并用一套固定的离线评估集让 Agent 质量变得可测量。

**状态：已完成。** 全部 5 项任务与 6 项验收检查已于 2026-12-19 通过，共 **124 个离线测试**。

## 本节目标

- 能为工具定义带类型的参数模型，并把未知工具、参数错误、执行失败收敛成稳定的错误码；
- 能说清高风险工具为什么必须暂停等人工审批，且模型不能自己批准自己；
- 能理解审批的原子认领与幂等：重复批准或拒绝不会把副作用执行两次；
- 能设计一套固定的评估数据集，给每条任务写明通过标准；
- 能读懂评估报告里的成功率、工具选择、参数准确率、异常处理与 token 成本。

## 这周学什么

路线图第 6 周的学习内容是工具权限与白名单、高风险操作识别、人工审批、评估数据集、成功率、工具选择准确率、平均延迟、token 使用量与成本、回归测试。本周是全程的转折点：前五周在「做功能」，这一周开始回答「功能到底好不好、危险动作谁说了算」。

| 知识点 | 在项目哪里看 | 学到什么程度算过 |
| --- | --- | --- |
| 工具注册表与白名单 | `app/tools/registry.py` 的 `ToolRegistry`、`build_default_registry()` | 能解释模型只能调用注册过的工具 |
| 带类型的参数模型 | 同文件的 `CalculatorArguments`、`WordCountArguments`、`ConvertArguments`、`DeleteRecordArguments` | 能为新工具写 Pydantic 参数模型并说清校验时机 |
| 安全的工具实现 | `app/tools/builtin.py` 的 `calculator()`、`word_count()`、`convert_units()` | 知道计算器为什么解析 AST 而不是 `eval` |
| 高风险识别与审批门 | `ToolSpec` 的 `requires_approval`；`app/approvals/service.py` 的 `ApprovalService` | 能画出暂停—落库—批准/拒绝的完整时序 |
| 幂等与原子认领 | repository 的 `claim_approval()`、`fail_stale_approval()` | 能解释重复批准为什么只执行一次 |
| 评估数据集设计 | `evaluation/tasks.json`；`app/evaluation/dataset.py` 的 `load_evaluation_dataset()` | 能为一条任务写显式通过标准 |
| 评估运行与指标 | `app/evaluation/runner.py` 的 `run_evaluation()`、`summarize_results()`、`calculate_cost()` | 能读懂报告每个数字的分母 |
| 回归基线 | `docs/reports/week6-baseline.json` / `.md` | 改代码后能重跑评估并与基线对比 |

依赖关系也要看清：审批记录要落库，所以先有第 5 周的 SQLite；评估要断言工具调用，所以先有第 3 周的 Agent Loop 与步骤记录。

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

### 工具为什么这样设计：注册表、参数模型、安全实现

`build_default_registry()` 把五个工具注册成 `ToolSpec`：名字、说明、参数模型、处理函数、是否需要审批，一处声明、处处复用。模型拿到的工具清单来自注册表，没注册的工具名在 `ToolRegistry.get()` 就被拒绝——这就是白名单：不是「模型说调什么就调什么」，而是「只能在清单里选」。

参数先过 Pydantic 模型再进处理函数。例如 `ConvertArguments` 不只校验类型，还用模型校验器拒绝跨族换算（长度换质量）和布尔值冒充数字；`CalculatorArguments` 拒绝空表达式。校验失败抛 `ToolArgumentsError`，执行抛错抛 `ToolExecutionError`，工具不存在抛 `ToolNotFoundError`（都在 `app/tools/registry.py`），上层再把它们收敛成稳定的步骤错误码。评估脚本断言的正是这些错误码，所以它们不能随手改名。

实现层同样讲究：`app/tools/builtin.py` 的 `calculator()` 用 `ast.parse` 解析表达式，只允许数字常量与 `+ - * /` 四则运算节点，拒绝函数调用、属性访问等一切其他语法，且每步检查结果有限——绝不用 `eval` 执行模型给的字符串。`word_count()` 同时数英文词与中文单字，`convert_units()` 先统一到基准单位（米/克/摄氏度）再换算，`delete_record()` 只是模拟副作用并返回 JSON，真实删除留给审批语义演示。

### 审批时序：暂停、认领、收尾

把一次高风险调用拆开看：Agent Loop 发现 `requires_approval=True` 后不执行工具，而是经 repository 的 `create_approval_for_task()` 在同一事务里写 `tool_approvals` 记录并把任务置为 `awaiting_approval`，然后结束本轮运行。外部调用批准接口时，`ApprovalService.approve()` 先原子认领这条记录（`claim_approval()` 只有在记录仍待决且任务仍在等待审批时才成功），认领成功才真正执行工具，最后收尾任务状态。拒绝走 `reject()` / `reject_approval()`，工具永不执行。

这套时序防三件事：一是模型自批——批准入口只有外部接口，模型输出不参与；二是重复执行——认领是条件更新，第二个批准请求认领失败，直接返回已有结果；三是过期执行——任务已结束时 `fail_stale_approval()` 把记录标为失败并给出 `TOOL_APPROVAL_STALE`。审批记录里存工具名与参数原文，批准时执行的就是当时被暂停的那次调用，不会被中途篡改参数。

### 评估指标怎么读：分母决定含金量

`app/evaluation/runner.py` 的 `summarize_results()` 给每项指标选了不同分母：任务成功率的分母是全部 25 条；工具选择与参数准确率只统计「预期有工具调用」的任务；异常处理只统计预期出错的任务。这样一条纯对话任务答对了，不会把工具准确率垫高。`calculate_cost()` 按 prompt/completion 两类 token 分别计价再相加，单价可配，比较服务商时只换单价重跑即可。延迟记录每条任务的实际耗时，基线里留档，后续周次优化时对比平均值而不是凭感觉。

数据集本身由 `app/evaluation/dataset.py` 在加载时校验：`EvaluationTask` / `ExpectedOutcome` / `ExpectedToolCall` 三个模型约束结构，`validate_unique_ids()` 拒绝重复编号。题目或预期写错时加载就报错，不会跑出一份「全绿但题目是错的」报告。

## 动手练习

先跑配套示例，体会审批门与评估通过率的最小形态：

```bash
python agent-lab/02-tool-loop/main.py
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

### 分级练习（先示例、再项目、后自测）

1. **读示例**：`agent-lab/02-tool-loop/main.py` 里 `run_tool()` 用 `DANGEROUS` 集合加一个布尔参数模拟审批门，`evaluate()` 用关键词包含判定通过。指出它与项目实现的差距：审批状态没落库、批准者身份没区分、通过标准太粗。
2. **改示例**：给示例的 `evaluate()` 加一条必失败的用例，确认通过率随之下降；再把判定从「包含关键词」改成「精确等于」，观察哪些用例由过变挂，体会通过标准松紧对数字的影响。
3. **读项目**：对照 `app/tools/registry.py` 的五个参数模型，逐个写出一条会被拒绝的参数；再读 `app/approvals/service.py` 的 `approve()` 与 `reject()`，画出认领失败时走哪条分支。
4. **动手验证**：按上文 curl 流程触发 `delete record-42`，先查审批详情再批准，重复批准一次确认只执行一次；另起一条走拒绝路径；最后跑 `.venv/bin/python -m app.evaluation` 生成报告，与 `docs/reports/week6-baseline.md` 逐项对数。
5. **加一条评估任务**：在本地副本里往数据集加一条 `anomalous` 用例（例如跨族单位换算），写明预期错误码，跑通后再撤掉——练的是「先写预期、再跑实现」的顺序。
6. **自测题**：为什么工具准确率的分母不能用全部任务？批准接口被连点两次时，哪一步保证副作用只发生一次？计算器为什么不能用 `eval`？

## 常见坑

- **让模型自己批准**：审批必须来自外部接口且落库，模型输出里任何「已批准」的说法都不算数。
- **审批不幂等**：网络重试或用户连点两下都可能重复触发批准；认领必须原子，副作用只能执行一次。
- **过期审批照样执行**：任务已结束时迟到的批准必须作废（`TOOL_APPROVAL_STALE`），不能把工具补跑一遍。
- **参数不校验就执行**：每个工具都要有 Pydantic 参数模型，未知工具、非法参数、执行失败统一收敛成稳定错误码。
- **评估集随手改**：数据集要固定、带版本、加载时校验；改了题目就没法和历史基线对比。
- **准确率口径虚高**：没有工具调用的任务不应计入工具准确率的分母，报告要分口径呈现。

- **用 `eval` 实现计算器**：模型给的字符串是不可信输入，必须像 `calculator()` 那样解析 AST 并只放行四则运算。
- **审批只存内存**：重启就丢的审批等于没审批；记录必须落 SQLite，且任务状态同步为 `awaiting_approval`。
- **批准时重新拼参数**：执行必须用暂停时存下的工具名与参数，防中途篡改。
- **评估用真实模型跑**：结果不确定就无法回归；固定集用 `MockModelClient` 与确定性场景客户端，离线可复现。
- **只看成功率一个数**：工具、参数、异常、延迟、成本要分开看，成功率不变也可能掩盖参数准确率下滑。
- **改完代码不重跑评估**：基线就是为回归准备的；任何工具或 Loop 改动后先跑评估再谈效果。

## 验收标准

对照路线图第 6 周验收逐项自查：

| 验收项 | 怎么验 | 通过长什么样 |
| --- | --- | --- |
| 至少 20 条固定任务 | 数 `evaluation/tasks.json` 条数与类别 | 实际 25 条，六类齐全 |
| 每条有通过标准 | 抽查 `ExpectedOutcome` 字段 | 状态、工具、参数、错误码写死 |
| 能自动运行评估 | `.venv/bin/python -m app.evaluation` | 一条命令跑完，失败时非零退出 |
| 记录成功率/延迟/成本 | 打开基线报告 | 五项指标齐全且分母口径明确 |
| 高风险工具需审批 | 触发 `delete_record` 不批准 | 任务停在 `awaiting_approval`，工具未执行 |
| 保存基线可比较 | 查看 `docs/reports/week6-baseline.*` | JSON 与 Markdown 两份都在 |

自检口诀：危险先停、批准只认外部、重复不重跑、好坏看数字。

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
