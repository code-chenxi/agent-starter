# 阶段 3 Agent 开发 · 01：调用大模型 API 与结构化输出

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套代码：`agent-lab/01-model-api/main.py`（纯标准库假传输层，`python agent-lab/01-model-api/main.py`）。项目落点：`app/models/base.py`、`app/models/openai_compat.py`、`app/models/mock.py`、`app/models/factory.py`。项目记录：[WEEK2 真实模型 API 与结构化输出](../../../weekly/WEEK2.md)——本节含该周全部任务与验收要点。

## 本节目标

- 能在不改接口的前提下，在 mock 模型与真实服务商模型之间切换；
- 能在用模型返回内容之前，先对每一份模型数据做结构校验；
- 能把凭据只放在环境变量里，不让它出现在响应或日志中；
- 能把超时、服务商临时故障、非法数据、工具错误映射成明确的 HTTP 状态码与稳定的错误码；
- 能让全部测试离线运行，不依赖真实服务商。

## 这篇学什么

Agent 的第一块地基是「怎样可靠地调一次模型」。难点不在发 HTTP 请求，而在三件事：模型返回的是不可信数据（结构可能坏、字段可能缺、参数可能是字符串里套 JSON），必须先校验再使用；服务商会超时、限流、截断输出，错误要分类而不是一律 500；开发与测试不能绑死真实服务，要有确定性的 mock。这一节把契约、实现、配置、错误四件事分开，后面的循环、流式、评估都建在这层之上。

| 知识点 | 要弄清的问题 | 落点 |
|---|---|---|
| 配置归口 | 模式切换只看什么 | `app/core/config.py` 的 `Settings` / `effective_model_mode` |
| 契约与实现分离 | 接口层依赖什么、mock 与真实怎样互换 | `app/models/base.py` 的 `ModelClient`；`factory.build_model_client()` |
| 结构化输出校验 | 模型数据用之前过什么关 | `ModelResponse` / `ToolCall` / `Message` 的 Pydantic 校验 |
| 工具 schema 与二次校验 | 给了 schema 为什么执行期还要再验 | `app/tools/registry.py` 参数模型 |
| 依赖注入离线测试 | 测试怎样不连真实服务 | 假客户端 / `httpx.MockTransport` 注入 |
| 错误分类映射 | 哪些重试有用、哪些改请求才有用 | `ModelClientError` 子类 + `app/core/errors.py` |

## 概念讲解

### 契约与实现分离：接口层只认 ModelClient

`app/models/base.py` 定义抽象契约 `ModelClient`（异步 `generate(messages, tools)` 返回 `ModelResponse`）与数据契约 `Message`、`ToolCall`、`ToolSchema`、`ModelUsage`、`ModelResponse`。两种实现：`app/models/mock.py` 的 `MockModelClient`（确定性规则响应，离线测试与零配置运行靠它）和 `app/models/openai_compat.py` 的 `OpenAICompatibleClient`（httpx 调 OpenAI 兼容接口，拼 `/chat/completions`）。`app/models/factory.py` 的 `build_model_client(settings)` 按配置选实现，路由与 Agent 循环只依赖契约，换服务商、换 mock 都不动上层——这是阶段 2 第 01 节分层与工厂在模型层的应用。

Mock 不是玩具，它的职责是确定性：同样的输入永远同样的输出，测试才能断言；真实模型输出不可复现，只能手工验连通性，不能进自动测试。

### 配置决定模式：Settings 与工厂

模式由环境变量决定：`AGENT_MODEL_MODE`（auto/mock/real）+ `AGENT_MODEL_API_KEY` 有无。`Settings.effective_model_mode` 的规则是 mock 恒 mock、auto/real 有 Key 才 real、无 Key 回退 mock——保证没 Key 也能起服务、跑测试。代价是误判风险：以为在调真实模型实际在跑 mock。验证真实调用前先看 `/health` 的 mode。凭据只从环境变量读，不进 Git、不进日志、不由 `/health` 返回；`base_url` 在真实模式下过校验，防止把 Key 发到不该发的地方。`base_url` 末尾 `/v1` 写多写少是经典坑：项目在 `base_url` 后拼 `/chat/completions`，配置以服务商文档为准。

### 结构化输出：先校验，再使用

服务商响应在 `OpenAICompatibleClient._parse_response()` 里被逐层校验成 `ModelResponse`，任何形状不对都抛 `ModelResponseError`，绝不猜、绝不部分使用。要点（示例 `parse_response` 是等价演示）：

- `choices[0].message` 必须存在；`finish_reason` 不能忽略——`length` 表示输出被截断（`ModelOutputTruncatedError`）、`content_filter` 表示被过滤，半截工具参数当完整调用执行会出错；
- 工具调用的 `function.arguments` 在线缆上是 JSON 字符串，必须先解析再校验，解析失败是模型输出错误；
- 每个工具调用要有唯一 id（重复 id 会让结果回填对不上号，`ModelResponse` 校验拒绝）、名称非空、参数是对象；
- 内容与工具调用不能同时为空（空响应拒绝）；
- usage 缺失按 0 处理（服务商可能不返回），但形状错误明确报错——两种情况不混（`_parse_usage`）。
- 响应体大小有界（`_read_bounded_body`），防异常大响应吃光内存；JSON 解析拒绝 `NaN/Infinity` 等非标准常量。

工具 schema 是给模型看的「说明书」，不是保证：模型不保证遵守，所以执行期在工具注册表再用参数模型校验一遍（阶段 2 第 04 节三层校验的第二层）。schema 校验与执行校验缺一不可。

### 错误分类：重试有用还是改请求才有用

`ModelClientError` 的子类就是分类表：`ModelTimeoutError`、`ModelTransientError`（429/5xx，暂时故障）、`ModelProviderError`（鉴权失败、请求被拒，改请求才有用）、`ModelResponseError`（数据坏了）、`ModelConfigurationError`。每类带 `retryable` 标记，`app/core/errors.py` 的 `model_error_spec()` 把它映射成 HTTP 状态码 + 稳定错误码。上游错误响应体不原样透传——可能含凭据与内部细节——只映射成自己的错误码。重试的完整策略（上限、退避、`Retry-After`）在第 07 节；本节先立分类。

一次真实调用的完整形状：组装 messages（含 system 提示与历史）+ tools schema → POST `/chat/completions`（带超时）→ 校验响应结构 → 得到内容或工具调用 + usage。示例用假传输层 `fake_transport` 演示这个形状，测试注入假客户端/`httpx.MockTransport` 同理。

## 动手练习

1. 跑示例，逐个看四种坏响应为什么被拒；再构造「重复 tool_call id」与「usage 形状错误」两种坏响应，补进断言。
2. 读 `app/models/base.py` 的 `ModelResponse` 校验与 `openai_compat.py` 的 `_parse_response`，列出它比示例多防了哪些情况。
3. 在无 Key 与有 Key 两种环境下看 `/health` 的 mode，确认回退行为；想清怎样避免误判。
4. 给示例加一个假传输层返回 429 与 401，验证 `classify_http_error` 的 retryable 分工。

## 常见坑

- 密钥进 Git、日志或 `/health` 响应：凭据只放环境变量，每条输出路径排查一遍。
- 以为设了 real 就在调真实模型：无 Key 回退 mock，先确认 mode。
- 信任模型 JSON 直接取字段：缺字段/类型错误变 500，先过 Pydantic 校验。
- 只给 schema、执行不复验：模型不保证遵守 schema。
- 上游错误体原样透传：泄露凭据与内部细节，映射成自己的稳定错误码。
- 测试依赖真实服务商：不确定还花额度；注入假客户端离线跑，真实连通手工验一次。
- `base_url` 多/少 `/v1`；把 `arguments` 当对象直接取字段；忽略 `finish_reason`；usage 缺失就崩。
- 在路由里直接发模型 HTTP 请求：配置、超时、错误分类散落各处；收进模型客户端模块。

## 验收（含原 WEEK2 任务与验收要点）

原任务：①应用迁入 `app/` 包 + 不可变环境设置；②异步 `ModelClient`、确定性 mock、OpenAI 兼容实现；③校验模型响应与消息、暴露带类型工具 schema；④模型客户端与工具注册表接入 `/health` 与 `/agent`；⑤离线接口测试与运行说明。项目记录见 [WEEK2](../../../weekly/WEEK2.md)（验收时 53 passed、全程离线）。

自测验收：

- [ ] 改 `AGENT_MODEL_MODE` 与 Key 有无，`/health` 的 mode 随之变化，接口代码不动；
- [ ] 代码、响应、日志、异常信息里都搜不到 Key；
- [ ] 内容、工具调用、参数、usage 任一不合规都被明确拒绝；
- [ ] 超时、临时故障、拒绝、坏数据各有状态码与稳定错误码；
- [ ] 断网或无 Key 时全量测试仍绿；
- [ ] 示例断言全过。
