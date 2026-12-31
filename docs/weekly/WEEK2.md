# 第 2 周：真实模型 API 与结构化输出

参考：配套代码 `weekly-lab/week02/main.py`；项目代码在 `app/core/config.py`、`app/models/`、`app/tools/registry.py` 与 `app/main.py`。本文为原创表述，例子与讲解自写。

周期：2026-12-19，预算投入 3–4 小时。

**状态：已完成。** 5 项任务与 6 项验收均于 2026-12-19 通过。

## 本节目标

- 能在不改接口的前提下，在 mock 模型与真实服务商模型之间切换；
- 能在用模型返回内容之前，先对每一份模型数据做结构校验；
- 能把凭据只放在环境变量里，不让它出现在响应或日志中；
- 能把超时、服务商临时故障、非法数据、工具错误映射成明确的 HTTP 状态码与稳定的错误码；
- 能让全部测试离线运行，不依赖真实服务商。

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

## 动手练习

先跑配套示例，看结构化输出校验的最小形态：

```bash
python weekly-lab/week02/main.py
```

示例用标准库模拟解析：合法 JSON 校验成 `ToolCall`；不是 JSON、不是对象、缺 `tool` 字段、`arguments` 不是对象，四种坏输入全部被拒绝。自己再加一种坏输入（比如 `tool` 是空字符串），确认它也被拦下。

项目任务要点：

- 把 FastAPI 应用迁入 `app/` 包，环境配置做成不可变设置；
- 写异步 `ModelClient`、确定性 mock 与 OpenAI 兼容 HTTP 服务商实现；
- 校验模型响应与消息，给工具暴露带类型的 schema；
- 把模型客户端与工具注册表接入 `/health` 与 `/agent`；
- 补离线接口测试、实现说明与运行说明，测试靠注入假客户端或假传输层完成。

## 常见坑

- 密钥进 Git、进日志或出现在 `/health` 响应里：凭据只放环境变量，任何输出路径都要排查一遍；
- 以为设了 `real` 就一定在调真实模型：没 Key 时会回退 mock，验证真实调用前先确认 Key 已配置；
- 信任模型返回的 JSON 直接取字段：缺字段或类型错误会变成 500，必须先过 Pydantic 校验；
- 只给模型 schema、执行时不复验：模型不保证遵守 schema，执行期校验不能省；
- 把上游错误响应体原样透传：可能泄露凭据与内部细节，应映射成自己的稳定错误码；
- 测试依赖真实服务商：结果不确定、还要联网，应注入假客户端或假传输层离线跑。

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
