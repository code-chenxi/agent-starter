# 第 2 周：真实模型 API 与结构化输出

参考：配套代码 `agent-lab/01-model-api/main.py`；项目代码在 `app/core/config.py`、`app/models/`、`app/tools/registry.py` 与 `app/main.py`。本文为原创表述，例子与讲解自写。

周期：2026-12-19，预算投入 3–4 小时。

**状态：已完成。** 5 项任务与 6 项验收均于 2026-12-19 通过。

## 本节目标

- 能在不改接口的前提下，在 mock 模型与真实服务商模型之间切换；
- 能在用模型返回内容之前，先对每一份模型数据做结构校验；
- 能把凭据只放在环境变量里，不让它出现在响应或日志中；
- 能把超时、服务商临时故障、非法数据、工具错误映射成明确的 HTTP 状态码与稳定的错误码；
- 能让全部测试离线运行，不依赖真实服务商。

## 这周学什么

对照路线第 2 周：把 Mock 模型换成真实模型，同时保留 Mock 供测试。知识点清单如下，核心思想只有一句——模型是可替换的依赖，不是写死在路由里的请求代码。

| 知识点 | 要弄清的问题 | 在本项目里的落点 |
|---|---|---|
| 模型 API 请求/响应结构 | 一次调用发什么、回什么，工具调用藏在哪一层 | `OpenAICompatibleClient._generate_once` 与 `_parse_response` |
| API Key 与环境变量 | 密钥从哪读、绝不能出现在哪 | `Settings.from_env` 读 `AGENT_MODEL_API_KEY` |
| System / User / Assistant 消息 | 三种角色各放什么，工具结果用什么角色回填 | `app/models/base.py` 的 `Message` 与 `to_wire` |
| 模型输出与工具调用请求的区别 | 模型是「回答」还是「要求调工具」，代码怎样分支 | `ModelResponse.content` 与 `tool_calls` |
| JSON Schema 与结构化输出 | 怎样把工具参数形状告诉模型，又怎样不盲信它 | `ToolSpec.to_schema` 与执行期二次校验 |
| Pydantic 模型校验 | 模型返回的每份数据在哪一层被验 | `ToolCall`、`ModelResponse`、`ModelUsage` |
| 超时、限流与 API 错误处理 | 哪些错误可重试、哪些改请求才有用 | 模型异常分类与 `model_error_spec` 映射 |
| Mock 与真实模型的接口抽象 | 两种实现怎样共用一个契约、怎样切换 | `ModelClient` 抽象类与 `build_model_client` 工厂 |

路线实际任务共六步：选定一家服务商、模型调用封装成独立模块、环境变量管密钥、保留 Mock 并可配置切换、为模型输出定义 Pydantic 结构、校验输出并处理不合格结果。本周任务 W02-T01 至 T05 就是这六步的落地顺序：先迁包与配置，再写客户端，再校验与 schema，再接接口，最后补离线测试。

## 概念讲解

### 配置归口：模式切换只看环境变量

环境解析统一归 `app/core/config.py` 管，别处不再各自读环境变量。配置对象不可变，构造完成后不会被中途改掉，运行期行为因此可预期。模式有三种，区别在「有没有 Key 时怎么办」：

- `auto`：只有存在 `AGENT_MODEL_API_KEY` 时才用真实服务商，没 Key 就走 mock；
- `real`：明确要用真实服务商，但没 Key 时回退到 mock，不让服务起不来；
- `mock`：始终离线，永远不发真实请求。

用 `AGENT_MODEL_MODE` 选模式，接口层完全不感知切换：`/health` 与 `/agent` 面对的是同一种模型客户端，换模式不用改调用代码。凭据只从环境变量读，`/health` 不返回、日志不记录，避免密钥顺着调试信息漏出去。

### 模型层分工：契约与实现分离

`app/models/` 把四件事拆开：与服务商无关的契约、确定性的 mock 实现、OpenAI 兼容的 HTTP 实现、负责按配置造客户端的工厂。契约先定好「模型客户端能做什么、返回什么形状」，mock 与真实实现都遵守同一契约，接口层只依赖契约，所以测试里换成假客户端、生产里换成真实客户端，接口代码一行不用动。

HTTP 客户端有一条硬规矩：错误信息里不透出上游响应体，也不带凭据。上游返回的原始内容可能含敏感信息或不可控文本，把它原样塞进错误响应，等于把内部细节暴露给调用方；正确做法是映射成自己的稳定错误码和一句可读说明。

### 结构化输出：先校验，再使用

模型输出本质上是不可信输入，和用户输入一样要过校验。模型内容、工具调用、参数、token 用量都过 Pydantic 校验，结构对了才进入后续逻辑；缺字段、类型不对，在校验层就被拦下并映射成明确错误，而不是执行到一半抛异常变成 500。配套示例用纯标准库模拟这一步：先解析 JSON，再逐项检查字段存在与类型，最后才构造出可用的 `ToolCall`。

### 工具 schema 与执行期二次校验

`app/tools/registry.py` 做两件事。第一，把 Pydantic 参数模型转换成面向模型的 JSON schema，告诉模型每个工具接受什么参数、什么类型。第二，执行时再校验一遍参数。两处都要有：schema 只是给模型的说明，模型仍可能给出不合规参数，执行期校验才是最后一道关口，不能因为「已经告诉过模型」就省掉。

### 依赖注入：让测试确定、离线

`app/main.py` 接受外部注入的模型客户端与工具注册表，生产构造则走配置工厂。注入的意义是可替换：测试注入假客户端或假传输层，返回固定结果，不发网络请求，跑多少次结果都一样；生产走工厂，按环境配置造真实客户端。同一套接口代码，两种装配方式，这就是全部测试能离线跑完的原因。

### 错误映射：状态码与错误码成对

超时、服务商临时故障、非法数据、工具错误，各自映射到明确的 HTTP 状态码，并带稳定的错误码。状态码给调用方判断大类（重试还是改请求），错误码给程序精确分支，两者稳定不变，调用方才能写可靠的处理逻辑；错误文案可以改，错误码不要随便改。

### 一次真实调用的完整形状

`app/models/openai_compat.py` 的 `OpenAICompatibleClient._generate_once` 把契约翻译成 HTTP：请求体含模型名、`messages`、`tools` 与 `tool_choice`，发往 `{base_url}/chat/completions`，密钥只出现在 `Authorization` 请求头里。`messages` 由 `Message.to_wire` 逐条序列化，`tools` 由 `ToolSchema.to_wire` 序列化成 function 形状。响应则由 `_parse_response` 反向解析：先看 `choices[0].finish_reason` 是否表示完整结束，再取 `message.content` 与 `message.tool_calls`，每个工具调用的 `function.arguments` 在线缆上是 JSON 字符串，要先解析成对象、再用 `ToolCall` 校验；`usage` 由 `_parse_usage` 校验成 `ModelUsage`。任何一层形状不对，都抛 `ModelResponseError`，而不是让 `KeyError` 穿透成 500。

这里最容易看漏的是 `arguments` 的双重身份：对服务商它是一段 JSON 文本，对本项目它必须是校验过的 `dict`。解析失败、解析出来不是对象、字段缺失，全部在这一层收口，循环层拿到的永远是结构可信的 `ToolCall`。

### 配置怎样决定模式：Settings 与工厂

`app/core/config.py` 的 `Settings.from_env` 是唯一读环境变量的地方，`AGENT_MODEL_MODE`、`AGENT_MODEL_API_KEY`、`AGENT_MODEL_BASE_URL`、`AGENT_MODEL_NAME` 都在这里归口。模式判定看两个属性：`effective_model_mode` 决定实际用哪种客户端（`mock` 恒为 mock；有 Key 时为 real；无 Key 时回退 mock），`fell_back_to_mock` 标记「想用真实但没 Key」的回退。`app/models/factory.py` 的 `build_model_client(settings)` 只做一件事：按 `effective_model_mode` 返回 `MockModelClient` 或 `OpenAICompatibleClient`，回退时打一条警告日志。`app/main.py` 的 `create_app` 接受外部注入的 `model_client` 与 `tool_registry`，不注入时才走工厂——测试注入假客户端、生产走配置，接口代码不感知差别。

`Settings` 是不可变配置：构造时在 `__post_init__` 里把模式、超时、步数等全部校验并规范化，非法值在启动时就报错（fail fast），而不是等第一次请求才爆。`/health` 只报告 `effective_model_mode`、编排方式与工具名，绝不返回 Key 或完整配置。

### Mock 不是玩具：确定性是它的职责

`app/models/mock.py` 的 `MockModelClient.generate` 按固定规则响应：`calc ` 开头要求调 `calculator`，`todo ` 开头要求调 `make_todo`，拿到工具结果后给出最终回答；`_next_call_id` 生成递增的 `call_1`、`call_2`，`_tool_result_map` 按 `tool_call_id` 收工具结果。它和真实客户端实现同一个 `ModelClient.generate(messages, tools)` 契约，所以离线测试跑的是与生产完全相同的循环与接口代码，只是模型那一环可预测。真实服务商的回答每次可能不同，拿它当测试基准必然 flaky；确定性 mock 才是回归测试的地基。

### 错误分类：先分清「重试有用」还是「改请求才有用」

模型层异常在 `app/models/base.py` 分成几类：`ModelTimeoutError`（超时）、`ModelTransientError`（服务商临时故障、限流）、`ModelProviderError`（服务商明确拒绝）、`ModelResponseError`（返回数据不合规）、`ModelConfigurationError`（配置无效）。`_raise_http_error` 按状态码分类：408、409、425、429 与 5xx 算临时故障，其余 4xx 算服务商拒绝；`httpx.TimeoutException` 转超时、连接类 `httpx.RequestError` 转临时故障。接口层再由 `app/core/errors.py` 的 `model_error_spec` 映射成状态码与稳定错误码：超时 504、临时故障 503、输出不合规与服务商拒绝 502、配置无效 500。分类的意义是让调用方能决策：503/504 可以稍后重试，502 要看输出问题，500 是部署方自己的配置错了。

## 动手练习

先跑配套示例，看结构化输出校验的最小形态：

```bash
python agent-lab/01-model-api/main.py
```

示例用标准库模拟解析：合法 JSON 校验成 `ToolCall`；不是 JSON、不是对象、缺 `tool` 字段、`arguments` 不是对象，四种坏输入全部被拒绝。自己再加一种坏输入（比如 `tool` 是空字符串），确认它也被拦下。

项目任务要点：

- 把 FastAPI 应用迁入 `app/` 包，环境配置做成不可变设置；
- 写异步 `ModelClient`、确定性 mock 与 OpenAI 兼容 HTTP 服务商实现；
- 校验模型响应与消息，给工具暴露带类型的 schema；
- 把模型客户端与工具注册表接入 `/health` 与 `/agent`；
- 补离线接口测试、实现说明与运行说明，测试靠注入假客户端或假传输层完成。

分步练习（配套示例 与项目任务一一对应）：

1. **先跑最小示例**：`python agent-lab/01-model-api/main.py`。读 `parse_tool_call` 的四道检查（合法 JSON、是对象、`tool` 非空、`arguments` 是对象），再自己加一种坏输入，如 `tool` 为纯空白或为数字，确认都被拒绝。
2. **对照真实解析**：打开 `app/models/openai_compat.py` 的 `_parse_response`，把示例里的四道检查逐条对应到真实代码：JSON 解析在哪、对象检查在哪、`ToolCall` 校验在哪、usage 校验在哪。注意真实代码多了一道 `finish_reason` 检查，想一想它防的是什么。
3. **离线验证模式切换**：分别以 `AGENT_MODEL_MODE=mock`、不设 Key 的 `real`、不设 Key 的 `auto` 启动或构造 `Settings`，观察 `/health` 报告的 `mode` 与回退警告日志，验证三种模式的判定与概念讲解一致。
4. **用假传输层测真实客户端**：读 `tests/test_model_client.py` 里 `test_openai_compatible_request_and_response_mapping` 与 `test_provider_timeout_is_explicit`，看 `httpx.MockTransport` 怎样在不联网的情况下模拟服务商响应与超时；再跑 `.venv/bin/python -m pytest tests/test_model_client.py tests/test_config.py -q`。
5. **排查密钥泄露面**：全局搜索 Key 的变量名，逐处确认它只出现在环境读取、请求头构造两处，不出现在响应、日志与异常信息里；跑 `test_settings_repr_never_contains_api_key` 与 `test_health_reports_effective_mode_without_configuration_values` 佐证。

## 常见坑

- 密钥进 Git、进日志或出现在 `/health` 响应里：凭据只放环境变量，任何输出路径都要排查一遍；
- 以为设了 `real` 就一定在调真实模型：没 Key 时会回退 mock，验证真实调用前先确认 Key 已配置；
- 信任模型返回的 JSON 直接取字段：缺字段或类型错误会变成 500，必须先过 Pydantic 校验；
- 只给模型 schema、执行时不复验：模型不保证遵守 schema，执行期校验不能省；
- 把上游错误响应体原样透传：可能泄露凭据与内部细节，应映射成自己的稳定错误码；
- 测试依赖真实服务商：结果不确定、还要联网，应注入假客户端或假传输层离线跑。

- `base_url` 末尾多写或少写 `/v1`：请求会打到错误路径且报错含糊，配置时以服务商文档为准，本项目会在 `base_url` 后拼 `/chat/completions`；
- 把 `function.arguments` 当对象直接取字段：在线缆上它是 JSON 字符串，必须先解析再校验，解析失败要映射成模型输出错误；
- 忽略 `finish_reason`：`length` 表示输出被截断、`content_filter` 表示被过滤，半截工具参数当完整调用执行会出错；
- usage 缺失就崩：服务商可能不返回用量，`_parse_usage` 对缺失按 0 处理、但对形状错误明确报错，两种情况不要混；
- 在路由里直接发模型 HTTP 请求：配置、超时、错误分类会散落各处，必须收在模型客户端模块里，路由只依赖 `ModelClient` 契约；
- 测试里真连服务商「验证一下」：结果不可复现还消耗额度，真实连通性手工验一次即可，自动测试一律注入假客户端或 `httpx.MockTransport`。

## 本周任务

- [x] W02-T01（[Issue #67](https://github.com/code-chenxi/agent-starter/issues/67) /
  [PR #72](https://github.com/code-chenxi/agent-starter/pull/72)）把 FastAPI 应用迁入 `app/` 包，并加入不可变的环境设置。
- [x] W02-T02（[Issue #68](https://github.com/code-chenxi/agent-starter/issues/68) /
  [PR #73](https://github.com/code-chenxi/agent-starter/pull/73)）加入异步 `ModelClient`、确定性 mock 与 OpenAI 兼容 HTTP 服务商实现。
- [x] W02-T03（[Issue #69](https://github.com/code-chenxi/agent-starter/issues/69) /
  [PR #74](https://github.com/code-chenxi/agent-starter/pull/74)）校验模型响应与消息，并暴露带类型的工具 schema。
- [x] W02-T04（[Issue #70](https://github.com/code-chenxi/agent-starter/issues/70) /
  [PR #75](https://github.com/code-chenxi/agent-starter/pull/75)）把模型客户端与工具注册表接入 `/health` 与 `/agent`。
- [x] W02-T05（[Issue #71](https://github.com/code-chenxi/agent-starter/issues/71) /
  [PR #76](https://github.com/code-chenxi/agent-starter/pull/76)）补离线接口测试、实现说明与更新后的运行说明。

## 验收清单

- [x] 可通过 `AGENT_MODEL_MODE` 选择 mock 与真实模型模式。
- [x] 凭据只从环境变量读取，绝不由 `/health` 返回，也不写进日志。
- [x] 模型内容、工具调用、参数与 token 用量都通过 Pydantic 校验。
- [x] 超时、服务商临时故障、非法数据与工具错误都映射到明确的 HTTP 状态码与稳定的错误码。
- [x] 全部测试靠注入假客户端或假传输层运行，不需要真实服务商。
- [x] README 与本周记录说明了配置、运行与验证方式。

## 验收标准

| 路线验收项 | 判定标准 | 证据 |
|---|---|---|
| Mock 与真实可切换 | 改 `AGENT_MODEL_MODE` 与 Key 有无，`/health` 的 `mode` 随之变化，接口代码不动 | 三种模式手工验证 + `tests/test_config.py` |
| Key 不进仓库与输出 | 代码、响应、日志、异常信息里都搜不到 Key | 全局搜索记录 + repr 与 health 两条测试 |
| 模型输出过 Pydantic 校验 | 内容、工具调用、参数、usage 任一不合规都被明确拒绝 | `test_malformed_provider_payloads_are_rejected` 等用例 |
| 超时与调用失败有明确处理 | 超时、临时故障、拒绝、坏数据各有状态码与稳定错误码 | `test_provider_timeout_is_explicit`、`test_provider_http_errors_are_classified` |
| 离线测试不依赖真实服务 | 断网或无 Key 时全量测试仍绿 | 验收时 53 passed，全程离线 |

复核时特别注意「real 模式无 Key 回退 mock」这一条：它保证服务能起，但也意味着以为在调真实模型、实际在跑 mock 的误判。验证真实调用前，先看 `/health` 的 `mode` 是不是 `real`，再发请求。

## 运行与验证

```bash
python -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

默认是离线 mock 模式。要使用已配置的 OpenAI 兼容服务商：

```bash
AGENT_MODEL_MODE=real \
AGENT_MODEL_API_KEY="<redacted>" \
AGENT_MODEL_BASE_URL="https://open.cdn01.cn/v1" \
AGENT_MODEL_NAME="deepseek-v4.1-flash-1214" \
.venv/bin/python -m uvicorn app:app --reload
```

```bash
curl -s http://127.0.0.1:8000/health
curl -s -X POST http://127.0.0.1:8000/agent \
  -H "content-type: application/json" \
  -d '{"text":"calc 12*8+5"}'
```

2026-12-19 验证：`.venv/bin/python -m pytest -q` → **53 passed**，全程离线、无网络访问。

## 小结

本周把「调模型」从写死的一条路径，拆成了可切换、可校验、可离线测试的结构：配置归口管模式与凭据，契约与实现分离让 mock 与真实服务商可互换，模型输出先过 Pydantic 校验再使用，工具参数在 schema 与执行期各验一遍，错误统一映射成状态码加稳定错误码。接口层不感知模式切换，后续在它之上搭 Agent Loop 时，模型从哪来、怎么换，都不用再动接口代码。
