# LLM 接口（清单 阶段4 06-llm-api）

## 一句话

**LLM 接口的主流形态是 Chat Completions：发消息数组、收回复消息**，在此之上叠加 Tool Calling、结构化输出与流式。

## 要点

- **消息数组**：`system` 定角色规则、`user` 提问、`assistant` 历史回复，模型无状态，每次全量发送。
- **Tool Calling**：给模型声明工具（名称/描述/参数 schema），模型返回「想调哪个工具+参数」，**执行工具的是你的代码**，结果再喂回去。
- **结构化输出**：要求模型按 JSON schema 返回，配合 Pydantic 校验，拿到可编程处理的数据。
- **Token 与上下文**：输入输出都按 token 计费与限长，上下文窗口有限，长对话要裁剪/摘要。
- **本节示例用 mock**：不真连任何模型服务，不编造真实响应。

## 项目对照

- 第 2 周 starter 接哆啦小站 DeepSeek，走的就是 OpenAI 兼容的 Chat Completions 形态。
- Agent 工具（查天气、控车）靠 Tool Calling 触发，工具注册表见 07-agent-loop。
- 每次调用记录 usage（token 数）进日志，成本与上下文管理都靠它。

## 常见误解

- 以为模型自己执行工具——**模型只输出调用意图**，执行、校验、兜底全是你的代码。
- 以为上下文无限——超窗会报错或被截断，长对话必须主动管理。

## 自测题

1. system/user/assistant 三种消息各干什么？
2. Tool Calling 中模型与你的代码各负责什么？
3. 为什么要记录 usage 的 token 数？

<details>
<summary>折叠答案</summary>

1. system 定角色与规则，user 是用户输入，assistant 是模型历史回复（构成对话上下文）。
2. 模型决定调哪个工具、给什么参数；你的代码负责真正执行并把结果回喂模型。
3. 核算成本、监控上下文占用、为裁剪策略提供依据。

</details>

## 示例

运行 `examples/stage4/06_llm_api.py`：mock 模拟 Chat Completions 请求/响应、Tool Calling 与结构化输出校验，不真连模型。
