# Schema 示例数据

清单：[阶段1 11-schema-extra-example](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/schema-extra-example/

## 本节目标

- 能给模型配完整请求体示例
- 知道三层示例的区别与取舍
- 知道示例不校验但必须自洽合法

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **字段级示例**：`Field(examples=['calc 1+1'])`，单个字段的示例值（第9节已见）。
- **模型级示例**：`model_config = ConfigDict(json_schema_extra={'examples': [{...完整对象...}]})`，给整个请求体一个可填充的样例。
- **参数级多示例**：Query/Body 的 `openapi_examples` 可给多个带名字和说明的示例，如「正常请求」「带温度」两套。
- **示例只进文档不参与校验**：示例写错类型也不会让接口报错，但会误导调用方，要保证示例本身合法。
- **示例即活文档**：给 /agent 配一个 calc 示例，别人打开 /docs 点 Try it out 就能跑通，比写十行说明强。
- **敏感数据别进示例**：示例会出现在公开的 openapi.json 里，不要放真密钥、真用户数据。

</details>

## 最小示例

```python
from pydantic import BaseModel, ConfigDict, Field

class AgentRequest(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{"text": "calc 12*8+5", "temperature": 0.7}]})
    text: str = Field(min_length=1, max_length=500)
    temperature: float = Field(0.7, ge=0, le=2)
```

完整可运行示例：`examples/stage1/11_schema_extra_example.py`（TestClient 自测，直接运行看输出）。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class AgentRequest(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;model_config = ConfigDict(<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">json_schema_extra</span>={<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">&quot;examples&quot;: [{&quot;text&quot;: &quot;calc 12*8+5&quot;,</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;temperature&quot;: 0.7}]})<br>
&nbsp;&nbsp;&nbsp;&nbsp;text: str = <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Field(examples=[&quot;calc 12*8+5&quot;])</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">json_schema_extra</b>：模型级示例，/docs 里请求体示例直接用它填充</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">examples</b>：完整请求示例，照抄就能调通，示例必须和校验规则一致</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Field examples</b>：字段级示例，显示在字段说明旁</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 给 AgentRequest 配 calc 示例后，/docs 试调零门槛，演示项目时直接点。
- 以后工具参数模型各配一个示例，等于给每个工具写了最小用法说明。
- 示例数据用假数据：text 用 calc 表达式，别把真实对话粘进去。

## 增补：一问一答（自测题）

1. 模型级示例写在哪？
   <details><summary>看答案</summary>
   model_config 的 json_schema_extra={'examples': [完整对象]}。
   </details>
2. 示例数据参与校验吗？
   <details><summary>看答案</summary>
   不参与，只进文档；但应保证示例本身合法。
   </details>
3. 多个带说明的示例用什么？
   <details><summary>看答案</summary>
   参数的 openapi_examples，可命名并加 summary/description。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**示例数据分模型级、字段级、接口级三层**。示例是给人抄的，必须能通过自己的校验，否则误导调用方。
