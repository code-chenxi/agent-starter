# 请求体 ⭐

清单：[阶段1 04-body](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/body/

POST/PUT 传结构化 JSON 数据时，把数据形状声明成 Pydantic `BaseModel`，函数参数标这个模型，FastAPI 自动解析+校验+转成对象。

## 本节目标

- 能声明 BaseModel 并在 POST 接口接收
- 知道必填/可选字段的判定与 422 结构
- 会用 model_dump / exclude_unset
- 能说清三类参数的自动分拣规则

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **请求体 = BaseModel 子类**：字段即 JSON 的键，类型注解即校验规则；参数标模型类型就自动从请求体取数。
- **字段无默认值 = 必填，缺失或类型不对返回 422**，detail 精确到字段名，函数不执行。
- **字段有默认值 = 可选**：`description: str | None = None` 不传就是 None。
- **拿到的是模型对象不是 dict**：用 `req.text` 属性访问；要转回 dict 用 `req.model_dump()`，排除未传字段用 `model_dump(exclude_unset=True)`。
- **请求体与路径/查询参数可同接口共存**：PUT /sessions/{id}?notify=true + JSON 体，FastAPI 自动分拣。
- **数字字段传字符串数字会被转换**（如 price 传 "9.9" 转 float），这是 Pydantic 的宽松模式；要严格拒绝需另配。
- **和 Spring 对照**：BaseModel ≈ DTO 类，参数标模型 ≈ `@RequestBody`，校验失败 422 ≈ `@Valid` 失败的 400（状态码不同）。

</details>

## 最小示例

```python
from pydantic import BaseModel

class AgentRequest(BaseModel):
    text: str
    temperature: float = 0.7

@app.post("/agent")
def agent(req: AgentRequest):
    return {"text": req.text, "temperature": req.temperature}
```

完整可运行示例：`examples/stage1/04_body.py`（TestClient 自测，直接运行看输出）。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class AgentRequest(<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">BaseModel</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">text: str</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">temperature: float = 0.7</span><br>
<br>
@app.post(&quot;/agent&quot;)<br>
def agent(<span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">req: AgentRequest</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;text&quot;: req.text}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">BaseModel</b>：Pydantic 模型声明请求体结构，约等于 Spring 的 @RequestBody DTO</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">text: str</b>：无默认值 = 必填字段，缺了或类型不对直接 422</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">= 0.7</b>：有默认值 = 可选字段，不传用默认值</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">req: AgentRequest</b>：参数类型是模型 = 从请求体 JSON 解析，函数里用 req.text 取属性</span></div>
</div>
</div>

## 项目对照（agent-starter）

- app.py 的 AgentRequest 就是这一节的标准用法：text 必填、Field 限长、validator 去空白。
- ToolCall 模型校验 mock_llm 的输出，说明 BaseModel 不只校验 HTTP 请求，任何 dict 都能 model_validate。
- 以后加 temperature、max_tokens 等生成参数，就往 AgentRequest 加带默认值的字段，老调用方不受影响。

## 增补：一问一答（自测题）

1. 请求体缺必填字段返回什么？
   <details><summary>看答案</summary>
   422，detail 指出缺哪个字段，函数不执行。
   </details>
2. 模型对象怎么转 dict 且只含调用方传过的字段？
   <details><summary>看答案</summary>
   req.model_dump(exclude_unset=True)。
   </details>
3. price: float 传 "9.9" 字符串会怎样？
   <details><summary>看答案</summary>
   被 Pydantic 转换为 9.9 通过校验（宽松模式）。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**请求体用 BaseModel 声明，参数标模型类型就自动解析校验**。必填看有没有默认值，函数里拿到的是对象不是 dict。
