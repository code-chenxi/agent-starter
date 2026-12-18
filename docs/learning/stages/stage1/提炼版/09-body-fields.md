# 请求体字段 Field（清单 阶段1 09-body-fields） ⭐

官方链接：https://fastapi.tiangolo.com/tutorial/body-fields/

`Field()` 是模型字段的控制台：默认值、长度/数值约束、描述、示例、别名全在这里。app.py 的 text 限长就是它。

## 核心要点

- **`Field(default, ...)` 第一个参数是默认值**；必填字段用 `Field(...)`（省略号表示必填）或干脆不写 Field。
- **字符串约束**：`Field(min_length=1, max_length=500)`；数值约束 gt/ge/lt/le 与 Path/Query 完全一致。
- **`description` 进文档**：写清字段含义、单位、取值说明，/docs 自动展示，是给调用方的说明书。
- **`examples` 给示例值**：`Field(examples=['calc 12*8+5'])`，文档里可一键填充试调。
- **可变默认值用 `default_factory`**：`Field(default_factory=dict/list)`，避免多实例共享同一对象（app.py 的 ToolCall.args 就是）。
- **别名 alias**：JSON 键想用 `user-name` 或驼峰时 `Field(alias='userName')`，配 populate_by_name 允许两种写法。
- **deprecated=True** 标记字段弃用；**exclude** 等序列化选项也在 Field 里控制。
- **Field 与 Query/Path 同构**：学会一套约束参数名，三处通用，这是 FastAPI 声明式校验的核心设计。

## 最小示例

```python
from pydantic import BaseModel, Field

class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500, description="用户输入", examples=["calc 12*8+5"])
    temperature: float = Field(0.7, ge=0, le=2, description="采样温度")
    tags: list[str] = Field(default_factory=list)
```

完整可运行示例：`examples/stage1/09_body_fields.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- app.py 已用 Field(min_length=1, max_length=500) 限 text，再加 description/examples 后 /docs 更友好。
- ToolCall.args 的 default_factory=dict 是标准写法，千万别写 args: dict = {}（共享可变默认值）。
- 以后加 max_tokens 用 Field(1024, ge=1, le=8192)，把成本上限写进校验层。

## 自测题

1. Field(...) 里的省略号表示什么？
   <details><summary>看答案</summary>
   该字段必填、无默认值。
   </details>
2. list/dict 默认值为什么用 default_factory？
   <details><summary>看答案</summary>
   避免所有实例共享同一个可变对象，改一个全变。
   </details>
3. description 和 examples 去哪了？
   <details><summary>看答案</summary>
   进 OpenAPI 文档，/docs 展示并可填充试调。
   </details>
