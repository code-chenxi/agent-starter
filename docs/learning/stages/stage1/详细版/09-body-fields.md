# 请求体字段 Field ⭐

清单：[阶段1 09-body-fields](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/body-fields/

`Field()` 是模型字段的控制台：默认值、长度/数值约束、描述、示例、别名全在这里。app.py 的 text 限长就是它。

## 本节目标

- 能用 Field 写约束+描述+示例
- 知道必填的三种写法
- 会用 default_factory 处理可变默认值
- 知道 alias 与 populate_by_name 的配合

## 核心要点速览

- **`Field(default, ...)` 第一个参数是默认值**；必填字段用 `Field(...)`（省略号表示必填）或干脆不写 Field。
- **字符串约束**：`Field(min_length=1, max_length=500)`；数值约束 gt/ge/lt/le 与 Path/Query 完全一致。
- **`description` 进文档**：写清字段含义、单位、取值说明，/docs 自动展示，是给调用方的说明书。
- **`examples` 给示例值**：`Field(examples=['calc 12*8+5'])`，文档里可一键填充试调。
- **可变默认值用 `default_factory`**：`Field(default_factory=dict/list)`，避免多实例共享同一对象（app.py 的 ToolCall.args 就是）。
- **别名 alias**：JSON 键想用 `user-name` 或驼峰时 `Field(alias='userName')`，配 populate_by_name 允许两种写法。
- **deprecated=True** 标记字段弃用；**exclude** 等序列化选项也在 Field 里控制。
- **Field 与 Query/Path 同构**：学会一套约束参数名，三处通用，这是 FastAPI 声明式校验的核心设计。

## 1. 默认值与必填的三种写法

`text: str` 必填；`text: str = 'hi'` 有默认值；`text: str = Field(..., min_length=1)` 必填且带约束。

可选字段惯用 `str | None = None`，或 `Field(None, max_length=100)` 带约束的可选。

字段顺序：必填在前、有默认值在后是 Python 类的硬规则，Field(...) 也算必填。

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

**问**：Field(...) 里的省略号表示什么？

<details><summary>看答案</summary>
该字段必填、无默认值。
</details>

## 2. 约束与文档信息

约束类参数（min_length、gt 等）参与校验，非法 422；文档类参数（description、examples、title）只进 OpenAPI。

examples 在 Pydantic v2 是列表，传多个示例值；文档里展示第一个或可切换。

约束写进模型的好处：无论数据从 HTTP、数据库还是模型输出来，校验规则只有一份。

```python
text: str = Field(min_length=1, max_length=500,
                  description='用户输入文本', examples=['calc 1+1'])
```

**问**：list/dict 默认值为什么用 default_factory？

<details><summary>看答案</summary>
避免所有实例共享同一个可变对象，改一个全变。
</details>

## 3. default_factory 与别名

`default_factory=list/dict/set` 每次新建空容器；也可传自定义函数如 `default_factory=lambda: uuid4().hex` 生成默认 id。

alias 场景：对接外部 JSON 键名不合 Python 习惯时映射；`model_config = ConfigDict(populate_by_name=True)` 后字段名和别名都能传。

序列化输出默认用字段名，要输出别名需 model_dump(by_alias=True)。

**问**：description 和 examples 去哪了？

<details><summary>看答案</summary>
进 OpenAPI 文档，/docs 展示并可填充试调。
</details>

## 4. 完整示例

运行 `examples/stage1/09_body_fields.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from pydantic import BaseModel, Field

class AgentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500, description="用户输入", examples=["calc 12*8+5"])
    temperature: float = Field(0.7, ge=0, le=2, description="采样温度")
    tags: list[str] = Field(default_factory=list)
```

## 5. 常见坑

- 可变默认值写 = [] / = {} 共享对象。
- 必填字段写在有默认值字段后面，类定义报错。
- description 写了却以为参与校验——它只是文档。
- alias 后没开 populate_by_name，自己传字段名反而 422。

## 6. 项目对照（agent-starter）

- app.py 已用 Field(min_length=1, max_length=500) 限 text，再加 description/examples 后 /docs 更友好。
- ToolCall.args 的 default_factory=dict 是标准写法，千万别写 args: dict = {}（共享可变默认值）。
- 以后加 max_tokens 用 Field(1024, ge=1, le=8192)，把成本上限写进校验层。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 总结

一句话：**Field 把默认值、校验、文档说明写在字段声明处**。可变默认值用 default_factory，永远别写 = []。

## 本章自检

- [ ] 能用 Field 写约束+描述+示例
- [ ] 知道必填的三种写法
- [ ] 会用 default_factory 处理可变默认值
- [ ] 知道 alias 与 populate_by_name 的配合
