# 嵌套模型 ⭐

清单：[阶段1 10-body-nested-models](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/body-nested-models/

真实数据是树状的：会话里有消息列表，消息里有工具调用。模型字段标另一个模型（或 list[模型]），校验自动递归下去。

## 本节目标

- 能写两层嵌套模型并预判 loc
- 知道 list/set/dict 字段的校验行为
- 能判断 dict 与模型的取舍

## 核心要点速览

- **字段类型写另一个 BaseModel 即嵌套**：`user: User` 对应 JSON 里 user 键是对象，校验递归执行。
- **`list[Message]` 表示模型数组**：每个元素逐个校验，某个元素非法时 422 的 loc 精确到下标，如 ['body','messages',1,'role']。
- **`set[str]` 自动去重**：传 ['a','a','b'] 得到 {'a','b'}，序列化回 JSON 时变数组（顺序不保证）。
- **`dict[str, float]` 校验字典值类型**：键值类型都可约束，适合分数表、参数表这类动态键数据。
- **特殊类型直接当字段**：HttpUrl 校验 URL 格式、datetime 解析时间字符串，非法值 422。
- **嵌套模型可复用可组合**：Message 模型在请求、响应、存库三处共用，改一处全同步。
- **深层嵌套别过度**：超过三层考虑拆接口或扁平化，调用方组装和报错定位都会变难。

## 1. 嵌套与递归校验

校验是递归的：外层字段类型、内层每个字段、列表每个元素，任一非法整体 422，不会半通过。

loc 路径把出错位置完整给出，前端可直接高亮对应输入框，这是声明式校验比手写 if 强的地方。

嵌套模型同样支持默认值：`user: User | None = None` 表示整块可选。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class Message(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;role: str<br>
&nbsp;&nbsp;&nbsp;&nbsp;content: str<br>
<br>
class ChatRequest(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;messages: <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">list[Message]</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;tags: <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">set[str]</span> = set()<br>
<br>
@app.post(&quot;/chat&quot;)<br>
def chat(req: ChatRequest):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;count&quot;: len(<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">req.messages</span>)}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">list[Message]</b>：嵌套模型列表，逐项递归校验，错在哪一项 422 指到哪一项</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">set[str]</b>：集合类型自动去重，JSON 里仍是数组</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">req.messages</b>：函数里拿到的是 Message 对象列表，用属性访问不用下标查 dict</span></div>
</div>
</div>

![FastAPI 官方文档示意图](../assets/10-body-nested-models-image01.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/body-nested-models/)（MIT 许可）</small>

**问**：list[Message] 里第二个元素非法，loc 长什么样？

<details><summary>看答案</summary>
['body','messages',1,字段名]，精确到下标和字段。
</details>

## 2. 集合与字典类型

list 保序可重复；set 去重无序，适合标签、权限集合；frozenset 不可变版。

dict[str, X] 适合键不固定的数据（工具参数、元数据）；键固定就该用模型，享受字段级校验和文档。

元组 tuple[int, str] 定长定型，JSON 数组按位置校验，少用但知道有。

```python
scores: dict[str, float]   # {'calc': 0.9, 'search': 0.7}
tags: set[str] = set()     # 自动去重
```

**问**：set 字段传重复值会怎样？

<details><summary>看答案</summary>
自动去重，返回 JSON 时是数组。
</details>

## 3. 特殊类型字段

HttpUrl/AnyUrl 校验 URL 并提供 .host 等属性；EmailStr 需额外装 email-validator。

datetime/date/time 字段接受 ISO 格式字符串并转成时间对象，序列化自动转回 ISO 字符串。

UUID 字段校验格式并转 UUID 对象，做 id 类型比 str 更严谨（第12节展开）。

**问**：dict[str, float] 校验什么？

<details><summary>看答案</summary>
所有键为字符串、值能转 float，否则 422。
</details>

## 4. 完整示例

运行 `examples/stage1/10_body_nested_models.py`，它用 TestClient 自测并打印结果，核心片段：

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

## 5. 常见坑

- 嵌套太深调用方组装困难、报错看不懂。
- 该用模型的地方用 dict，失去字段校验。
- set 字段指望保序——它无序，返回前自己 sorted。
- 列表元素非法以为会跳过——整体 422。

## 6. 项目对照（agent-starter）

- 接真实 LLM 的 Chat Completions 时，请求就是 messages: list[Message]，每条含 role/content，正是嵌套模型。
- ToolCall 的 args 是 dict 型动态参数；工具参数结构固定后，可升级成每个工具自己的嵌套参数模型。
- 会话历史存取时，Session 模型嵌 list[Message]，一次校验整棵树。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 总结

一句话：**模型里套模型，校验递归进行**。list[Message] 逐项验，函数里全程对象属性访问。

## 本章自检

- [ ] 能写两层嵌套模型并预判 loc
- [ ] 知道 list/set/dict 字段的校验行为
- [ ] 能判断 dict 与模型的取舍
