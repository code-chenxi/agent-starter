# 请求体 ⭐

清单：[阶段1 04-body](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/body/

POST/PUT 传结构化 JSON 数据时，把数据形状声明成 Pydantic `BaseModel`，函数参数标这个模型，FastAPI 自动解析+校验+转成对象。

## 本节目标

- 能声明 BaseModel 并在 POST 接口接收
- 知道必填/可选字段的判定与 422 结构
- 会用 model_dump / exclude_unset
- 能说清三类参数的自动分拣规则

## 核心要点速览

- **请求体 = BaseModel 子类**：字段即 JSON 的键，类型注解即校验规则；参数标模型类型就自动从请求体取数。
- **字段无默认值 = 必填，缺失或类型不对返回 422**，detail 精确到字段名，函数不执行。
- **字段有默认值 = 可选**：`description: str | None = None` 不传就是 None。
- **拿到的是模型对象不是 dict**：用 `req.text` 属性访问；要转回 dict 用 `req.model_dump()`，排除未传字段用 `model_dump(exclude_unset=True)`。
- **请求体与路径/查询参数可同接口共存**：PUT /sessions/{id}?notify=true + JSON 体，FastAPI 自动分拣。
- **数字字段传字符串数字会被转换**（如 price 传 "9.9" 转 float），这是 Pydantic 的宽松模式；要严格拒绝需另配。
- **和 Spring 对照**：BaseModel ≈ DTO 类，参数标模型 ≈ `@RequestBody`，校验失败 422 ≈ `@Valid` 失败的 400（状态码不同）。

## 1. BaseModel 声明与解析

继承 BaseModel 后，类属性注解定义字段；没有默认值的字段必填，有默认值的可选，顺序上必填在前可选在后（或用 Field 绕开）。

FastAPI 看到参数类型是 BaseModel 子类，就把请求体 JSON 交给它校验；Content-Type 应为 application/json。

多传的未知字段默认被忽略；想拒绝多余字段在模型配置里设 extra='forbid'（第7节查询模型会用到）。

```python
class AgentRequest(BaseModel):
    text: str                 # 必填
    temperature: float = 0.7  # 可选，默认 0.7
```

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

![FastAPI 官方文档示意图](../assets/04-body-image01.png)

![FastAPI 官方文档示意图](../assets/04-body-image02.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/body/)（MIT 许可）</small>

**问**：请求体缺必填字段返回什么？

<details><summary>看答案</summary>
422，detail 指出缺哪个字段，函数不执行。
</details>

## 2. 模型对象的使用

属性访问 req.text 有编辑器补全和类型检查，比 dict['text'] 安全；拼错属性名会在开发期暴露。

`model_dump()` 转 dict 用于存库/转发；`model_dump_json()` 直接转 JSON 字符串。

`exclude_unset=True` 只保留调用方显式传的字段，是 PATCH 部分更新的关键（第27节）。

模型可再校验：`AgentRequest.model_validate(some_dict)`，app.py 对模型输出就是这么做的。

**问**：模型对象怎么转 dict 且只含调用方传过的字段？

<details><summary>看答案</summary>
req.model_dump(exclude_unset=True)。
</details>

## 3. 与路径/查询参数组合

PUT /items/{item_id} + 查询参数 q + 请求体模型，三者可同时出现在一个函数签名里，顺序不限（有默认值的靠后）。

判定规则再复习：路径模板同名→路径参数；BaseModel→请求体；其余简单类型→查询参数。

GET 请求一般不带请求体（规范不禁止但工具支持差），查询条件放查询参数。

**问**：price: float 传 "9.9" 字符串会怎样？

<details><summary>看答案</summary>
被 Pydantic 转换为 9.9 通过校验（宽松模式）。
</details>

## 4. 完整示例

运行 `examples/stage1/04_body.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from pydantic import BaseModel

class AgentRequest(BaseModel):
    text: str
    temperature: float = 0.7

@app.post("/agent")
def agent(req: AgentRequest):
    return {"text": req.text, "temperature": req.temperature}
```

## 5. 常见坑

- 把请求体参数写成 dict 类型，失去校验和文档生成。
- 字段顺序必填在可选之后又不给默认值，类定义直接报错。
- 以为多传字段会报错——默认忽略，敏感接口要 extra='forbid'。
- 在函数里手动 json 解析请求体，绕开框架校验。

## 6. 项目对照（agent-starter）

- app.py 的 AgentRequest 就是这一节的标准用法：text 必填、Field 限长、validator 去空白。
- ToolCall 模型校验 mock_llm 的输出，说明 BaseModel 不只校验 HTTP 请求，任何 dict 都能 model_validate。
- 以后加 temperature、max_tokens 等生成参数，就往 AgentRequest 加带默认值的字段，老调用方不受影响。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 总结

一句话：**请求体用 BaseModel 声明，参数标模型类型就自动解析校验**。必填看有没有默认值，函数里拿到的是对象不是 dict。

## 本章自检

- [ ] 能声明 BaseModel 并在 POST 接口接收
- [ ] 知道必填/可选字段的判定与 422 结构
- [ ] 会用 model_dump / exclude_unset
- [ ] 能说清三类参数的自动分拣规则
