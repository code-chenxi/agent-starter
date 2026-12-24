# 表单模型

清单：[阶段1 21-request-form-models](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/request-form-models/

## 本节目标

- 会把散写的 `Form()` 字段收进 Pydantic 模型并正确声明。
- 理解 `extra="forbid"` 的价值与表单模型的能力边界。
- 能判断什么时候用散字段、什么时候用模型。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 写法核心：`data: Annotated[FeedbackForm, Form()]`，模型每个字段就是一个表单字段。
- 约束写在模型里：`Field(min_length=2)`、`Field(ge=1, le=5)`，与 JSON 请求体模型完全同一套。
- 默认值即可选字段，`list[str]` 字段收同名重复值（如 `tags=快&tags=准`）。
- **`extra="forbid"` 值得开**：多传未声明字段直接 422，字段名拼错（如 `scroe`）不会被静默吞掉。
- 与 JSON 模型的区别只在编码：表单值全是字符串再转换，`score="5"` 变 `5`、`remember="true"` 变 `True`。
- 模型可复用：同一个 `LoginForm` 可被多个接口共用，也能脱离 HTTP 单独做单元测试。
- 函数签名只剩一个参数，字段增删只动模型，不动签名，接口层更干净。
- 客户端发送不变：`data=` 传字典，列表值自动展开成同名多值。
- 嵌套模型在表单里基本用不了：表单是扁平键值，需要嵌套就改 JSON。

</details>

## 最小示例

```python
class FeedbackForm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    topic: str = Field(min_length=2, max_length=20)
    score: int = Field(ge=1, le=5)
    comment: str = ""

@app.post("/feedback")
def feedback(data: Annotated[FeedbackForm, Form()]):
    return data.model_dump()
```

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

## 项目对照（agent-starter）

- 将来登录接口的 `username/password` 用 `LoginForm` 模型收，比散字段好维护，也方便加「记住我」等字段。
- 若做无 JS 调试页提交 prompt，表单模型可与 `AgentRequest` 共用校验规则（如长度、去空白），避免两套标准。
- 类比 Spring：`@ModelAttribute` 绑定的表单对象就是这个角色，FastAPI 额外给了 Pydantic 校验。
- 判断标准：字段 ≤3 个散写 `Form()` 即可，更多或要复用就上模型。

## 增补：一问一答（自测题）

1. 表单模型和 JSON 请求体模型，声明写法差在哪？
   <details><summary>看答案</summary>
   表单模型要写 `Annotated[模型, Form()]`，JSON 模型直接写模型类型即可。
   </details>
2. `extra="forbid"` 防的是什么问题？
   <details><summary>看答案</summary>
   多传/拼错字段名被静默忽略；开了之后直接 422 暴露问题。
   </details>
3. 表单模型里能嵌套另一个模型吗，为什么？
   <details><summary>看答案</summary>
   基本不能，表单编码是扁平键值，没有嵌套结构，复杂数据改 JSON。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**表单字段打包成 BaseModel，用 Form() 注入**。和查询/Cookie/Header 模型同一思路，extra=forbid 值得开。

## 延伸

查询参数、Cookie、请求头也有同样的模型化写法（07/15/16 节），思路一致。
