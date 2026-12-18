# AI 辅助开发（清单 阶段2 38-ai-development）

官方：https://fastapi.tiangolo.com/advanced/ai-development/
示例：`examples/stage2/38_ai_development.py`（本地生成上下文摘要，未调用任何大模型）

## 一句话
**类型、文档、OpenAPI 写得越规范，AI 工具读懂你项目的成本越低，生成的客户端/测试/代码越准。**

## 要点
- AI 辅助开发的地基是机器可读契约：**OpenAPI schema、类型注解、字段描述与示例**，正是前面各节的产物。
- 把 `/openapi.json` 或精简摘要喂给 AI，让它生成客户端调用、测试用例、接口文档，再人工审查。
- 字段 `description`/`examples`、接口 `summary`/`operation_id` 写清，AI 不用猜语义（示例已演示）。
- **AI 生成代码必须审查与测试**：它会编造不存在的字段/参数，契约越明确编造空间越小。
- 密钥、内部地址等敏感信息不要喂给外部 AI 工具；schema 本身也要评估是否含敏感路径。

## 和本项目对照
本项目本身就是 Agent 应用，又用 AI 辅助开发——两边都吃契约质量。给 /agent 写清 summary、operation_id、字段示例后，让 AI 生成调用方代码与测试会准得多。示例只生成上下文摘要并打印，没有调用任何大模型。

## 最小骨架
```python
class AgentIn(BaseModel):
    text: str = Field(description="用户输入", examples=["calc 1+1"])

@app.post("/agent", summary="运行 Agent", operation_id="run_agent")
def run_agent(body: AgentIn):
    """把自然语言交给 mock 模型，返回工具调用结果。"""
    ...
```

## 易错提醒
- AI 生成的代码先跑测试再用，字段/参数逐个对 schema 核对。
- 不要把真密钥、生产地址贴进提示词。

## 自测
1. AI 辅助开发的地基是什么？
2. 哪些写法能减少 AI 编造？
3. 生成代码上线前必须做什么？

<details><summary>答案</summary>

1. 机器可读契约：OpenAPI schema、类型注解、描述与示例。
2. 写清 description/examples/summary/operation_id 与完整类型。
3. 人工审查并跑测试，对 schema 核对字段参数。

</details>
