# 请求体多参数

清单：[阶段1 08-body-multiple-params](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/body-multiple-params/

一个请求体里塞多个模型、或模型加单个标量时，FastAPI 默认把每个参数当请求体的一个键。用 `Body()` 控制嵌入方式与单值接收。

## 本节目标

- 能预判单/多模型参数的请求体结构
- 会用 Body() 接收标量并校验
- 知道加参数会改变请求体结构的连带影响

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **多个模型参数时，每个参数名成为请求体的键**：`def f(a: ModelA, b: ModelB)` 期望 `{"a": {...}, "b": {...}}`。
- **单个模型默认不嵌入**：`def f(req: AgentRequest)` 期望请求体直接是字段对象，而不是 `{"req": {...}}`。
- **想让单模型也嵌入用 `Body(embed=True)`**：`Annotated[AgentRequest, Body(embed=True)]` 后请求体要带参数名键。
- **请求体里的单个标量用 `Body()` 标注**：`importance: Annotated[int, Body()]` 表示它来自请求体键而非查询参数。
- **Body() 同样带校验与文档参数**：gt/ge、examples、description 与 Query/Field 一致。
- **路径、查询、请求体多参数可任意组合**，判定规则不变：模型/Body 标注进请求体，简单类型默认进查询。
- **设计建议**：对外接口优先单模型不嵌入（调用方少套一层）；多模型场景多见于内部接口或批量操作。

</details>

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

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&quot;/agent/run&quot;)<br>
def run(<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">req: AgentRequest</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;importance: Annotated[int, <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">Body(ge=1, le=5)</span>]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;text&quot;: req.text, &quot;importance&quot;: importance}<br>
# 请求体: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">{&quot;req&quot;: {&quot;text&quot;: &quot;...&quot;}, &quot;importance&quot;: 3}</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">模型参数</b>：多个请求体参数时，模型被嵌入一层，键名就是参数名 req</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">Body(...)</b>：单值也要从请求体取时用 Body 声明，还能带范围校验</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">嵌入结构</b>：注意 req 多了一层嵌套，这是多参数时的固定规则</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 若 /agent 将来要同时传请求和上下文（如 user 模型+request 模型），就是多参数请求体，调用方要按参数名套键。
- 只加一个标量开关（如 stream: bool）时，用 Body() 标注它进请求体，避免被当查询参数。
- 更常见做法是把标量直接加进 AgentRequest 字段，结构更扁平；多参数是备选不是首选。

## 增补：一问一答（自测题）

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

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**请求体里有多个参数时，模型按参数名嵌入一层**。单值用 Body() 声明并带校验，别和查询参数混淆。
