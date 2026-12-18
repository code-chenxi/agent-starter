# 请求体多参数（清单 阶段1 08-body-multiple-params）

官方链接：https://fastapi.tiangolo.com/tutorial/body-multiple-params/

一个请求体里塞多个模型、或模型加单个标量时，FastAPI 默认把每个参数当请求体的一个键。用 `Body()` 控制嵌入方式与单值接收。

## 核心要点

- **多个模型参数时，每个参数名成为请求体的键**：`def f(a: ModelA, b: ModelB)` 期望 `{"a": {...}, "b": {...}}`。
- **单个模型默认不嵌入**：`def f(req: AgentRequest)` 期望请求体直接是字段对象，而不是 `{"req": {...}}`。
- **想让单模型也嵌入用 `Body(embed=True)`**：`Annotated[AgentRequest, Body(embed=True)]` 后请求体要带参数名键。
- **请求体里的单个标量用 `Body()` 标注**：`importance: Annotated[int, Body()]` 表示它来自请求体键而非查询参数。
- **Body() 同样带校验与文档参数**：gt/ge、examples、description 与 Query/Field 一致。
- **路径、查询、请求体多参数可任意组合**，判定规则不变：模型/Body 标注进请求体，简单类型默认进查询。
- **设计建议**：对外接口优先单模型不嵌入（调用方少套一层）；多模型场景多见于内部接口或批量操作。

## 最小示例

```python
from typing import Annotated
from fastapi import Body

@app.post("/agent/run")
def run(req: AgentRequest, importance: Annotated[int, Body(ge=1, le=5)]):
    return {"text": req.text, "importance": importance}
# 请求体: {"req": {"text": "..."}, "importance": 3}  # 注意 req 被嵌入
```

完整可运行示例：`examples/stage1/08_body_multiple_params.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- 若 /agent 将来要同时传请求和上下文（如 user 模型+request 模型），就是多参数请求体，调用方要按参数名套键。
- 只加一个标量开关（如 stream: bool）时，用 Body() 标注它进请求体，避免被当查询参数。
- 更常见做法是把标量直接加进 AgentRequest 字段，结构更扁平；多参数是备选不是首选。

## 自测题

1. 两个模型参数时请求体长什么样？
   <details><summary>看答案</summary>
   以参数名为键的对象：{"a": {...}, "b": {...}}。
   </details>
2. 单模型想嵌入参数名键怎么办？
   <details><summary>看答案</summary>
   Annotated[Model, Body(embed=True)]。
   </details>
3. 请求体里的单个 int 怎么声明？
   <details><summary>看答案</summary>
   Annotated[int, Body()]，否则会被当查询参数。
   </details>
