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

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

与在*路径操作函数*中使用 `Query`、`Path` 、`Body` 声明校验与元数据的方式一样，可以使用 Pydantic 的 `Field` 在 Pydantic 模型内部声明校验和元数据。

### 导入 `Field` { #import-field }

首先，从 Pydantic 中导入 `Field`：

```python
from typing import Annotated

from fastapi import Body, FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = Field(
        default=None, title="The description of the item", max_length=300
    )
    price: float = Field(gt=0, description="The price must be greater than zero")
    tax: float | None = None

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Annotated[Item, Body(embed=True)]):
    results = {"item_id": item_id, "item": item}
    return results
```

> **警告：警告**
>
>
> 注意，与从 `fastapi` 导入 `Query`，`Path`、`Body` 不同，要直接从 `pydantic` 导入 `Field` 。
>

### 声明模型属性 { #declare-model-attributes }

然后，使用 `Field` 定义模型的属性：

```python
from typing import Annotated

from fastapi import Body, FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = Field(
        default=None, title="The description of the item", max_length=300
    )
    price: float = Field(gt=0, description="The price must be greater than zero")
    tax: float | None = None

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Annotated[Item, Body(embed=True)]):
    results = {"item_id": item_id, "item": item}
    return results
```

`Field` 的工作方式和 `Query`、`Path`、`Body` 相同，参数也相同。

> **注意：技术细节**
>
>
> 实际上，`Query`、`Path` 以及你接下来会看到的其它对象，会创建公共 `Param` 类的子类的对象，而 `Param` 本身是 Pydantic 中 `FieldInfo` 的子类。
>
> Pydantic 的 `Field` 返回也是 `FieldInfo` 的类实例。
>
> `Body` 直接返回的也是 `FieldInfo` 的子类的对象。后文还会介绍一些 `Body` 的子类。
>
> 注意，从 `fastapi` 导入的 `Query`、`Path` 等对象实际上都是返回特殊类的函数。
>

> **提示：提示**
>
>
> 注意，模型属性的类型、默认值及 `Field` 的代码结构与*路径操作函数*的参数相同，只不过是用 `Field` 替换了`Path`、`Query`、`Body`。
>

### 添加更多信息 { #add-extra-information }

可以在 `Field`、`Query`、`Body` 等对象里使用 `json_schema_extra` 声明更多信息，并且生成的 JSON Schema 中也会集成这些信息。

*声明示例*一章中将详细介绍添加更多信息的知识。

> **警告：警告**
>
>
> 在 `json_schema_extra` 中传递的额外键也会出现在你的应用生成的 OpenAPI 架构中。
> 由于这些键不一定属于 OpenAPI 规范的一部分，某些 OpenAPI 工具（例如 [OpenAPI 验证器](https://validator.swagger.io/)）可能无法处理你生成的架构。
>

### 小结 { #recap }

Pydantic 的 `Field` 可以为模型属性声明更多校验和元数据。

还可以使用 `json_schema_extra` 传递额外的 JSON Schema 元数据。

## 增补：标注图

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

## 增补：一问一答

**问**：Field(...) 里的省略号表示什么？

<details><summary>看答案</summary>
该字段必填、无默认值。
</details>

**问**：list/dict 默认值为什么用 default_factory？

<details><summary>看答案</summary>
避免所有实例共享同一个可变对象，改一个全变。
</details>

**问**：description 和 examples 去哪了？

<details><summary>看答案</summary>
进 OpenAPI 文档，/docs 展示并可填充试调。
</details>

## 增补：项目对照（agent-starter）

- app.py 已用 Field(min_length=1, max_length=500) 限 text，再加 description/examples 后 /docs 更友好。
- ToolCall.args 的 default_factory=dict 是标准写法，千万别写 args: dict = {}（共享可变默认值）。
- 以后加 max_tokens 用 Field(1024, ge=1, le=8192)，把成本上限写进校验层。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**Field 把默认值、校验、文档说明写在字段声明处**。可变默认值用 default_factory，永远别写 = []。

## 本章自检

- [ ] 能用 Field 写约束+描述+示例
- [ ] 知道必填的三种写法
- [ ] 会用 default_factory 处理可变默认值
- [ ] 知道 alias 与 populate_by_name 的配合
