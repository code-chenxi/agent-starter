# 请求体多参数（清单 阶段1 08-body-multiple-params）

官方链接：https://fastapi.tiangolo.com/tutorial/body-multiple-params/

一个请求体里塞多个模型、或模型加单个标量时，FastAPI 默认把每个参数当请求体的一个键。用 `Body()` 控制嵌入方式与单值接收。

## 本节目标

- 能预判单/多模型参数的请求体结构
- 会用 Body() 接收标量并校验
- 知道加参数会改变请求体结构的连带影响

## 核心要点速览

- **多个模型参数时，每个参数名成为请求体的键**：`def f(a: ModelA, b: ModelB)` 期望 `{"a": {...}, "b": {...}}`。
- **单个模型默认不嵌入**：`def f(req: AgentRequest)` 期望请求体直接是字段对象，而不是 `{"req": {...}}`。
- **想让单模型也嵌入用 `Body(embed=True)`**：`Annotated[AgentRequest, Body(embed=True)]` 后请求体要带参数名键。
- **请求体里的单个标量用 `Body()` 标注**：`importance: Annotated[int, Body()]` 表示它来自请求体键而非查询参数。
- **Body() 同样带校验与文档参数**：gt/ge、examples、description 与 Query/Field 一致。
- **路径、查询、请求体多参数可任意组合**，判定规则不变：模型/Body 标注进请求体，简单类型默认进查询。
- **设计建议**：对外接口优先单模型不嵌入（调用方少套一层）；多模型场景多见于内部接口或批量操作。

## 嵌入规则的来龙去脉

FastAPI 的规则：只有一个请求体参数且没 embed 时，整个请求体就是它；出现多个请求体参数时，必须用键区分，于是每个参数名成为键。

这解释了为什么给接口加第二个模型参数后，老调用方突然 422——请求体结构变了，要提前沟通或版本化。

标量 Body 参数同理：一旦它加入，单模型也会被嵌入（见示例代码注释），这是最容易踩的连带变化。

## Body() 的校验与示例

`Body(ge=1, le=5)` 对标量做范围校验；`Body(examples=[...])` 给文档示例（第11节细讲）。

Body 的参数集与 Query/Field 基本一致，Annotated 模式统一，不用重新学。

必填标量不给默认值；给了默认值则请求体可不带该键。

```python
importance: Annotated[int, Body(ge=1, le=5)]  # 请求体键 importance, 1~5
```

## 设计取舍

多模型嵌入让请求体多套一层，对外 API 不友好；能合并成一个大模型（字段含嵌套模型，第10节）通常更好。

多参数适合：两个模型来自不同模块、各自独立复用，强行合并反而耦合。

无论哪种，/docs 会展示准确结构，改结构前先看文档变化再通知调用方。

## 完整示例

运行 `examples/stage1/08_body_multiple_params.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from typing import Annotated
from fastapi import Body

@app.post("/agent/run")
def run(req: AgentRequest, importance: Annotated[int, Body(ge=1, le=5)]):
    return {"text": req.text, "importance": importance}
# 请求体: {"req": {"text": "..."}, "importance": 3}  # 注意 req 被嵌入
```

## 常见坑

- 加第二个请求体参数后忘了通知调用方结构已嵌入。
- 标量忘了 Body() 被当查询参数，请求体里传了却不生效。
- embed=True 与多参数混用导致键套两层。
- 对外接口滥用多模型，调用方套娃。

## 项目对照（agent-starter）

- 若 /agent 将来要同时传请求和上下文（如 user 模型+request 模型），就是多参数请求体，调用方要按参数名套键。
- 只加一个标量开关（如 stream: bool）时，用 Body() 标注它进请求体，避免被当查询参数。
- 更常见做法是把标量直接加进 AgentRequest 字段，结构更扁平；多参数是备选不是首选。

## 本章自检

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

- [ ] 能预判单/多模型参数的请求体结构
- [ ] 会用 Body() 接收标量并校验
- [ ] 知道加参数会改变请求体结构的连带影响
