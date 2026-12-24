# 查询参数模型

清单：[阶段1 07-query-param-models](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/query-param-models/

查询参数一多（分页+过滤+排序七八个），逐个写在函数签名里又长又难复用。把它们收进一个 BaseModel，用 `Annotated[Model, Query()]` 一次注入。

## 本节目标

- 能定义并注入查询参数模型
- 知道 extra='forbid' 的作用
- 能判断逐个参数与模型的取舍

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **查询参数模型 = 普通 BaseModel + `Annotated[FilterParams, Query()]`**，字段即查询参数，默认值/校验规则写在模型里。
- **模型里可用 Field 加约束**：`limit: int = Field(10, ge=1, le=100)`，和请求体字段同一套写法。
- **`model_config = ConfigDict(extra='forbid')`** 让未知查询参数直接 422，拼错参数名不再被静默忽略。
- **模型可跨接口复用**：多个列表接口共用同一套分页过滤参数，改一处全生效。
- **函数里拿到的是模型对象**：`params.limit`、`params.offset` 属性访问，有补全。
- **与逐个参数的取舍**：参数 ≤3 个逐个写更直白；成组出现、要复用、要 forbid 未知参数时用模型。
- **字段名即参数名**，要别名（如 order-by）用 Field(alias=...) 并配 populate_by_name。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

如果你有一组具有相关性的**查询参数**，你可以创建一个 **Pydantic 模型**来声明它们。

这将允许你在**多个地方**去**复用模型**，并且一次性为所有参数声明验证和元数据。😎

> **注意：注意**
>
>
> FastAPI 从 `0.115.0` 版本开始支持这个特性。🤓
>

### 使用 Pydantic 模型的查询参数 { #query-parameters-with-a-pydantic-model }

在一个 **Pydantic 模型**中声明你需要的**查询参数**，然后将参数声明为 `Query`：

```python
from typing import Annotated, Literal

from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

app = FastAPI()

class FilterParams(BaseModel):
    limit: int = Field(100, gt=0, le=100)
    offset: int = Field(0, ge=0)
    order_by: Literal["created_at", "updated_at"] = "created_at"
    tags: list[str] = []

@app.get("/items/")
async def read_items(filter_query: Annotated[FilterParams, Query()]):
    return filter_query
```

**FastAPI** 将会从请求的**查询参数**中**提取**出**每个字段**的数据，并将你定义的 Pydantic 模型提供给你。

### 查看文档 { #check-the-docs }

你可以在 `/docs` 页面的 UI 中查看查询参数：

![官方示意图](../assets/07-query-param-models-official-image01.png)

### 禁止额外的查询参数 { #forbid-extra-query-parameters }

在一些特殊的使用场景中（可能不是很常见），你可能希望**限制**你要接收的查询参数。

你可以使用 Pydantic 的模型配置来 `forbid` 任何 `extra` 字段：

```python
from typing import Annotated, Literal

from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

app = FastAPI()

class FilterParams(BaseModel):
    model_config = {"extra": "forbid"}

    limit: int = Field(100, gt=0, le=100)
    offset: int = Field(0, ge=0)
    order_by: Literal["created_at", "updated_at"] = "created_at"
    tags: list[str] = []

@app.get("/items/")
async def read_items(filter_query: Annotated[FilterParams, Query()]):
    return filter_query
```

假设有一个客户端尝试在**查询参数**中发送一些**额外的**数据，它将会收到一个**错误**响应。

例如，如果客户端尝试发送一个值为 `plumbus` 的 `tool` 查询参数，如：

```http
https://example.com/items/?limit=10&tool=plumbus
```

他们将收到一个**错误**响应，告诉他们查询参数 `tool` 是不允许的：

```json
{
    "detail": [
        {
            "type": "extra_forbidden",
            "loc": ["query", "tool"],
            "msg": "Extra inputs are not permitted",
            "input": "plumbus"
        }
    ]
}
```

### 组合参数模型 { #combine-parameter-models }

你可以声明多个查询参数模型，并将它们与单独的查询参数或依赖项组合使用。

```python
from typing import Annotated

from fastapi import FastAPI, Query
from pydantic import BaseModel, Field

app = FastAPI()

class Pagination(BaseModel):
    limit: int = Field(10, ge=1)
    offset: int = Field(0, ge=0)

class Filters(BaseModel):
    tags: list[str] = []

@app.get("/items/")
def read_items(
    pagination: Annotated[Pagination, Query()],
    filters: Annotated[Filters, Query()],
    search: str | None = None,
):
    return {"pagination": pagination, "filters": filters, "search": search}
```

请求参数仍处于同一层级。

```http
https://example.com/items/?limit=5&offset=10&tags=red&tags=blue&search=shirt
```

查询字符串中没有 `pagination` 或 `filters` 键。每个模型都使用自己的默认值、字段验证器和模型验证器独立验证查询参数。在依赖项中声明模型或单独的参数时也是如此。

如果模型共享参数名或别名，每个模型都会独立验证该请求参数。对于相互独立的值，请使用不同的名称或别名。OpenAPI 只会列出共享参数一次，就像处理与依赖项共享的参数一样，因此共享参数的声明应描述相同的类型和约束。

每个模型的 `extra` 配置都适用于所有查询参数，包括在其他模型或依赖项中声明的参数。使用 `extra="forbid"` 时，该模型之外的任何参数都会被拒绝。使用 `extra="allow"` 时，这些参数会作为模型的额外数据被包含在内。

这同样适用于 `Header` 和 `Cookie` 模型。

### 可选查询参数模型 { #optional-query-parameter-models }

声明查询参数模型时，使用 `| None` 并将默认值设为 `None`，即可使这组参数变为可选。

```python
from datetime import date
from typing import Annotated

from fastapi import FastAPI, Query
from pydantic import BaseModel

app = FastAPI()

class DateRange(BaseModel):
    start: date
    end: date

@app.get("/items/")
async def read_items(
    limit: int = 10,
    date_range: Annotated[DateRange | None, Query()] = None,
):
    return {"limit": limit, "date_range": date_range}
```

如果既未发送 `start` 也未发送 `end`，则 `date_range` 为 `None`。如果发送了其中任意一个，FastAPI 就会验证模型，并要求提供两个字段。

使用 `| None` 但不设置默认值时，该参数仍然是必需的。

额外参数遵循模型的 `extra` 配置。被忽略的额外参数不会使模型被视为已提供。

OpenAPI 会逐一列出这组参数的字段，并将它们标记为可选。

你也可以声明可选的 [header 参数模型](https://fastapi.tiangolo.com/zh/tutorial/header-param-models/#optional-header-parameter-models)和 [cookie 参数模型](https://fastapi.tiangolo.com/zh/tutorial/cookie-param-models/#optional-cookie-parameter-models)。

### 总结 { #summary }

你可以使用 **Pydantic 模型**在 **FastAPI** 中声明**查询参数**。😎

> **提示：提示**
>
>
> 剧透警告：你也可以使用 Pydantic 模型来声明 cookie 和 headers，但你将在本教程的后面部分阅读到这部分内容。🤫
>

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class PageParams(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;model_config = ConfigDict(<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">extra=&quot;forbid&quot;</span>)<br>
&nbsp;&nbsp;&nbsp;&nbsp;limit: int = <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">Field(10, ge=1, le=100)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;offset: int = Field(0, ge=0)<br>
&nbsp;&nbsp;&nbsp;&nbsp;keyword: str | None = None<br>
<br>
@app.get(&quot;/calls&quot;)<br>
def list_calls(params: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Annotated[PageParams, Query()]</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return params.model_dump()
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">extra=&quot;forbid&quot;</b>：多传未知参数直接 422，拼写错误当场暴露</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">Field 约束</b>：默认值和范围写在一起，模型字段自带校验</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Query() 注入模型</b>：一组查询参数打包成模型注入，约等于 Spring 的 @ModelAttribute</span></div>
</div>
</div>

## 增补：一问一答

**问**：查询参数模型怎么注入函数？

<details><summary>看答案</summary>
参数标注 Annotated[模型类, Query()]。
</details>

**问**：extra='forbid' 解决什么问题？

<details><summary>看答案</summary>
未知/拼错的查询参数直接 422，而不是被忽略用默认值。
</details>

**问**：什么时候不值得用模型？

<details><summary>看答案</summary>
参数很少且不复用时，逐个写更直白。
</details>

## 增补：项目对照（agent-starter）

- Agent 调用历史、会话列表、工具列表将来都用同一套分页参数，抽 PageParams 模型复用正合适。
- extra='forbid' 能抓出调用方把 limit 拼成 limt 的错误，而不是默默返回默认 10 条让人困惑。
- 排序字段 order_by 若限定取值，可在模型里用 Literal['time','tool'] 约束。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**一组查询参数打包成 BaseModel，用 Annotated[..., Query()] 注入**。分页参数这类组合复用最划算，extra=forbid 防拼写错误。

## 本章自检

- [ ] 能定义并注入查询参数模型
- [ ] 知道 extra='forbid' 的作用
- [ ] 能判断逐个参数与模型的取舍
