# 进阶总览

清单：[阶段2 00-advanced](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/（MIT 许可）

## 本节目标

- 能说出四条线各包含哪几节
- 能指出本项目哪两个接口最先用进阶特性
- 知道直接返回 Response 会绕过什么

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **先分清四条线**：响应控制（02-09）、依赖与安全（10-13）、请求与数据（14-15）、应用组装（16-19）
- **⭐只有流式数据**：本段⭐是 01-stream-data，直接对应 Agent 的 token 流式输出，其余按需深挖
- **默认行为可被接管**：return dict 时框架帮你序列化、校验、生成文档；一旦直接返回 Response，这些事就归你
- **文档即契约**：responses、operation_id、tags 等不改变运行时逻辑，却决定 OpenAPI 契约是否可信
- **安全是依赖的特例**：Security 本质仍是依赖注入，只是额外参与 OpenAPI 的安全方案声明
- **组装优于堆叠**：子应用、中间件、代理 root_path 解决的是多服务拼装，不是单个接口写法

</details>

## 最小示例

```python
# 顺序建议
# 01 流式 -> 04/05/09 响应 -> 06 文档 -> 10-13 安全 -> 16-19 组装
```

完整可运行示例：`examples/stage2/00_advanced.py`

## 项目对照（agent-starter）

对照 agent-starter：/chat 现在是非流式 JSON。阶段2学完应能判断——流式输出用01、错误响应文档用06、鉴权用11-13、上线挂 Nginx 用18，而不是全堆进一个 main.py。

## 一问一答（自测题）

**问**：阶段2的⭐是哪节？为什么？

<details><summary>看答案</summary>
01-stream-data，Agent 回答要逐 token 推送。
</details>

**问**：直接返回 Response 后框架还帮你做什么？

<details><summary>看答案</summary>
基本只透传，不再做 response_model 校验与序列化。
</details>

**问**：Security 和 Depends 什么关系？

<details><summary>看答案</summary>
Security 是带安全方案声明的依赖注入。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

阶段2不是新框架，而是把阶段1的默认行为逐项打开：响应怎么发、依赖怎么组合、安全怎么细化、应用怎么挂载与部署在代理后。

- 把进阶总览当目录背诵，不落到项目接口上
- 一上来全用自定义 Response，丢掉 response_model 的字段过滤
