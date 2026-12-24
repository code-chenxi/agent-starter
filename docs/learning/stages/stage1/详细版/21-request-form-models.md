# 表单模型

清单：[阶段1 21-request-form-models](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/request-form-models/

## 本节目标

- 会把散写的 `Form()` 字段收进 Pydantic 模型并正确声明。
- 理解 `extra="forbid"` 的价值与表单模型的能力边界。
- 能判断什么时候用散字段、什么时候用模型。

## 核心要点速览

- 写法核心：`data: Annotated[FeedbackForm, Form()]`，模型每个字段就是一个表单字段。
- 约束写在模型里：`Field(min_length=2)`、`Field(ge=1, le=5)`，与 JSON 请求体模型完全同一套。
- 默认值即可选字段，`list[str]` 字段收同名重复值（如 `tags=快&tags=准`）。
- **`extra="forbid"` 值得开**：多传未声明字段直接 422，字段名拼错（如 `scroe`）不会被静默吞掉。
- 与 JSON 模型的区别只在编码：表单值全是字符串再转换，`score="5"` 变 `5`、`remember="true"` 变 `True`。
- 模型可复用：同一个 `LoginForm` 可被多个接口共用，也能脱离 HTTP 单独做单元测试。
- 函数签名只剩一个参数，字段增删只动模型，不动签名，接口层更干净。
- 客户端发送不变：`data=` 传字典，列表值自动展开成同名多值。
- 嵌套模型在表单里基本用不了：表单是扁平键值，需要嵌套就改 JSON。

## 1. 散字段的问题

上一节的反馈接口只有三个字段，散写没问题。但字段涨到八九个时，函数签名变成一长串 `Annotated[..., Form()]`，校验规则散在签名里，复用要复制粘贴，测试也要走 HTTP 才能验校验逻辑。
**表单模型把字段定义收回 Pydantic 模型**，和 JSON 请求体模型用同一套写法，只是声明处多一个 `Form()` 标记编码来源。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class FeedbackForm(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;model_config = ConfigDict(<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">extra=&quot;forbid&quot;</span>)<br>
&nbsp;&nbsp;&nbsp;&nbsp;topic: str = Field(min_length=1, max_length=50)<br>
&nbsp;&nbsp;&nbsp;&nbsp;score: int = <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">Field(ge=1, le=5)</span><br>
<br>
@app.post(&quot;/feedback&quot;)<br>
def feedback(form: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Annotated[FeedbackForm, Form()]</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return form.model_dump()
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">extra=&quot;forbid&quot;</b>：官方推荐：多传/拼错字段直接 422，不静默忽略</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">Field 约束</b>：表单字段同样带范围校验，和请求体模型一致</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Form() 注入模型</b>：一组表单字段打包成模型，约等于 Spring 表单对象绑定</span></div>
</div>
</div>

![FastAPI 官方文档示意图](../assets/21-request-form-models-image01.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/request-form-models/)（MIT 许可）</small>

**问**：表单模型和 JSON 请求体模型，声明写法差在哪？

<details><summary>看答案</summary>
表单模型要写 `Annotated[模型, Form()]`，JSON 模型直接写模型类型即可。
</details>

## 2. 声明写法

```python
from typing import Annotated
from fastapi import Form
from pydantic import BaseModel, ConfigDict, Field

class FeedbackForm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=2, max_length=20)
    score: int = Field(ge=1, le=5)
    comment: str = ""
    tags: list[str] = []

@app.post("/feedback")
def feedback(data: Annotated[FeedbackForm, Form()]):
    return data.model_dump()
```

- `Annotated[FeedbackForm, Form()]` 是关键：只写 `data: FeedbackForm` 会被当 JSON 请求体，表单数据绑不上。
- 模型字段名就是表单字段名，逐字对应；约束、默认值、列表字段的语义与 JSON 模型一致。
- 表单值先以字符串到达再转换：`score="5"` 转 `int`，`remember="true"` 转 `bool`，转不了 422 并指出字段。
- `list[str]` 收同名字段的重复值，客户端 `data={"tags": ["快", "准"]}` 自动展开。

**问**：`extra="forbid"` 防的是什么问题？

<details><summary>看答案</summary>
多传/拼错字段名被静默忽略；开了之后直接 422 暴露问题。
</details>

## 3. extra="forbid" 为什么值得开

Pydantic 默认忽略未声明字段。表单场景下这很危险：前端把 `score` 拼成 `scroe`，服务端不报错、字段取默认值，问题被静默吞掉，排查时还以为是后端逻辑错。
配上 `model_config = ConfigDict(extra="forbid")` 后，多传字段直接 422，错误立刻暴露。示例专门演示了多传 `scroe` 被拦。
代价是接口变严格：第三方回调可能带额外字段，这类场景就不要开。**自家表单开、外部回调不开**，按来源决定。

**问**：表单模型里能嵌套另一个模型吗，为什么？

<details><summary>看答案</summary>
基本不能，表单编码是扁平键值，没有嵌套结构，复杂数据改 JSON。
</details>

## 4. 与其他参数模型的统一思路

这不是表单独有的技巧。清单里 07 查询参数模型、15 Cookie 参数模型、16 请求头参数模型是同一模式：

- 查询：`Annotated[FilterParams, Query()]`
- 表单：`Annotated[FeedbackForm, Form()]`
- 请求头：`Annotated[CommonHeaders, Header()]`

共同点是把「一组同来源参数」建模，校验与文档自动生成。学会一个，其余照葫芦画瓢。
类比 Spring：`@ModelAttribute` 绑表单对象是同一角色，但 FastAPI 的模型自带校验与 OpenAPI 生成，省掉手写校验器。

## 5. 能力边界

- **不能嵌套**：表单编码是扁平键值，字段类型写成另一个 BaseModel 绑不上数据；需要嵌套结构就改 JSON 接口。
- 文件字段不进表单模型：文件用 `File()`/`UploadFile` 单独声明（23 节与表单同传）。
- 字段别名可用 `Field(alias=...)` 对接带连字符的表单名，但自家接口尽量让前后端同名，少一层映射。

## 6. 落到 agent-starter

- 将来登录接口用 `LoginForm`（username/password/remember）收表单，校验集中一处。
- 若做无 JS 调试页，表单模型可复用 `AgentRequest` 的长度与去空白规则，避免 JSON 与表单两套标准漂移。
- 判断标准：字段 ≤3 个且不复用，散写 `Form()` 更直白；字段多、要复用、要单测校验逻辑，就上模型。

## 7. 常见坑

- **忘写 `Form()`**：模型被当 JSON 请求体，表单提交全 422，先查声明。
- **开了 forbid 又接第三方回调**：对方多带字段就全挂，外部来源不要开。
- **指望嵌套模型**：表单扁平，嵌套字段永远绑不上。
- **布尔传 `"yes"/"on"`**：转换规则不认这类写法，前端统一 true/false；HTML 复选框默认提交 `on`，要特别处理或改字段类型。
- **字段名大小写不一致**：表单名与模型字段逐字对应，不自动折叠大小写。

## 8. 脱离 HTTP 单测校验

模型独立于接口，可以直接构造验证规则，不必起 TestClient：

```python
FeedbackForm(topic="速度", score=5)          # 通过
FeedbackForm(topic="速度", score=9)          # ValidationError: le=5
FeedbackForm(topic="速度", score=5, scroe=4) # ValidationError: extra=forbid
```

把校验规则的测试写在模型层、接口层只测绑定与状态码，两层职责分开，失败时定位更快。

## 总结

一句话：**表单字段打包成 BaseModel，用 Form() 注入**。和查询/Cookie/Header 模型同一思路，extra=forbid 值得开。

## 本章自检

- [ ] 能默写 `Annotated[模型, Form()]` 声明并说清漏写 Form 的后果。
- [ ] 能解释 extra=forbid 防什么、什么场景不开。
- [ ] 能说清表单模型与查询/请求头参数模型的共同模式。
- [ ] 运行示例，确认正常提交、多传字段 422、约束 422、布尔转换四处断言通过。
