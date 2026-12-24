# 请求体字段 Field ⭐

清单：[阶段1 09-body-fields](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/body-fields/

## 本节目标

- 能用 Field 写约束+描述+示例
- 知道必填的三种写法
- 会用 default_factory 处理可变默认值
- 知道 alias 与 populate_by_name 的配合

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **`Field(default, ...)` 第一个参数是默认值**；必填字段用 `Field(...)`（省略号表示必填）或干脆不写 Field。
- **字符串约束**：`Field(min_length=1, max_length=500)`；数值约束 gt/ge/lt/le 与 Path/Query 完全一致。
- **`description` 进文档**：写清字段含义、单位、取值说明，/docs 自动展示，是给调用方的说明书。
- **`examples` 给示例值**：`Field(examples=['calc 12*8+5'])`，文档里可一键填充试调。
- **可变默认值用 `default_factory`**：`Field(default_factory=dict/list)`，避免多实例共享同一对象（app.py 的 ToolCall.args 就是）。
- **别名 alias**：JSON 键想用 `user-name` 或驼峰时 `Field(alias='userName')`，配 populate_by_name 允许两种写法。
- **deprecated=True** 标记字段弃用；**exclude** 等序列化选项也在 Field 里控制。
- **Field 与 Query/Path 同构**：学会一套约束参数名，三处通用，这是 FastAPI 声明式校验的核心设计。

</details>

## 最小示例

```python
from pydantic import BaseModel, Field

class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500, description="用户输入", examples=["calc 12*8+5"])
    temperature: float = Field(0.7, ge=0, le=2, description="采样温度")
    tags: list[str] = Field(default_factory=list)
```

完整可运行示例：`examples/stage1/09_body_fields.py`（TestClient 自测，直接运行看输出）。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class AgentRequest(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;text: str = <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Field(min_length=1, max_length=500</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">description=&quot;用户输入&quot;</span>)<br>
&nbsp;&nbsp;&nbsp;&nbsp;temperature: float = <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Field(0.7, ge=0, le=2)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;tags: list[str] = Field(<span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">default_factory=list</span>)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Field 约束</b>：字段级校验：长度范围不满足 422，约等于 @Size/@Length</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">description</b>：写进 OpenAPI 文档，/docs 里直接能看到字段说明</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">默认值+范围</b>：第一个位置参数是默认值，ge/le 是取值范围</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">default_factory</b>：可变默认值必须用工厂函数，每实例一份新列表，避免共享</span></div>
</div>
</div>

## 项目对照（agent-starter）

- app.py 已用 Field(min_length=1, max_length=500) 限 text，再加 description/examples 后 /docs 更友好。
- ToolCall.args 的 default_factory=dict 是标准写法，千万别写 args: dict = {}（共享可变默认值）。
- 以后加 max_tokens 用 Field(1024, ge=1, le=8192)，把成本上限写进校验层。

## 增补：一问一答（自测题）

1. Field(...) 里的省略号表示什么？
   <details><summary>看答案</summary>
   该字段必填、无默认值。
   </details>
2. list/dict 默认值为什么用 default_factory？
   <details><summary>看答案</summary>
   避免所有实例共享同一个可变对象，改一个全变。
   </details>
3. description 和 examples 去哪了？
   <details><summary>看答案</summary>
   进 OpenAPI 文档，/docs 展示并可填充试调。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**Field 把默认值、校验、文档说明写在字段声明处**。可变默认值用 default_factory，永远别写 = []。
