# 嵌套模型（清单 阶段1 10-body-nested-models） ⭐

官方链接：https://fastapi.tiangolo.com/tutorial/body-nested-models/

真实数据是树状的：会话里有消息列表，消息里有工具调用。模型字段标另一个模型（或 list[模型]），校验自动递归下去。

## 核心要点

- **字段类型写另一个 BaseModel 即嵌套**：`user: User` 对应 JSON 里 user 键是对象，校验递归执行。
- **`list[Message]` 表示模型数组**：每个元素逐个校验，某个元素非法时 422 的 loc 精确到下标，如 ['body','messages',1,'role']。
- **`set[str]` 自动去重**：传 ['a','a','b'] 得到 {'a','b'}，序列化回 JSON 时变数组（顺序不保证）。
- **`dict[str, float]` 校验字典值类型**：键值类型都可约束，适合分数表、参数表这类动态键数据。
- **特殊类型直接当字段**：HttpUrl 校验 URL 格式、datetime 解析时间字符串，非法值 422。
- **嵌套模型可复用可组合**：Message 模型在请求、响应、存库三处共用，改一处全同步。
- **深层嵌套别过度**：超过三层考虑拆接口或扁平化，调用方组装和报错定位都会变难。

## 最小示例

```python
from pydantic import BaseModel

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: list[Message]
    tags: set[str] = set()

@app.post("/chat")
def chat(req: ChatRequest):
    return {"count": len(req.messages), "tags": sorted(req.tags)}
```

完整可运行示例：`examples/stage1/10_body_nested_models.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- 接真实 LLM 的 Chat Completions 时，请求就是 messages: list[Message]，每条含 role/content，正是嵌套模型。
- ToolCall 的 args 是 dict 型动态参数；工具参数结构固定后，可升级成每个工具自己的嵌套参数模型。
- 会话历史存取时，Session 模型嵌 list[Message]，一次校验整棵树。

## 自测题

1. list[Message] 里第二个元素非法，loc 长什么样？
   <details><summary>看答案</summary>
   ['body','messages',1,字段名]，精确到下标和字段。
   </details>
2. set 字段传重复值会怎样？
   <details><summary>看答案</summary>
   自动去重，返回 JSON 时是数组。
   </details>
3. dict[str, float] 校验什么？
   <details><summary>看答案</summary>
   所有键为字符串、值能转 float，否则 422。
   </details>
