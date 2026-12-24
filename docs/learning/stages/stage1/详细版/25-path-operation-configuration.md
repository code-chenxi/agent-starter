# 路径操作配置

清单：[阶段1 25-path-operation-configuration](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/path-operation-configuration/

## 本节目标

- 会用 tags/summary/description/response_description 写可读的接口文档。
- 理解 deprecated 与 include_in_schema 的作用与边界。
- 知道 operation_id 对生成客户端的意义。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- `tags=["tasks"]`：文档里按组折叠，接口多了靠它找；一个接口可挂多个 tag。
- `summary` 是短标题，`description` 是长说明；不写 summary 时默认由函数名生成，往往是英文蛇形，不好看。
- 函数 docstring 会自动成为 description；显式写了 `description=` 时以显式为准，二选一别两处维护。
- `response_description` 说明成功响应是什么，与 `response_model` 的结构说明互补。
- `deprecated=True`：文档标灰提示弃用，**接口仍可调用**，迁移期给调用方留缓冲。
- `include_in_schema=False`：接口存在但不进文档，内部/调试接口常用；注意它只是不展示，不是鉴权。
- `operation_id`：生成客户端代码时的方法名，默认自动生成，跨语言对接时显式指定更稳。
- 这些配置只影响文档与生成代码，不改变接口行为；改配置不用改实现。
- 文档质量就是对接效率：summary 写人话、description 写清边界与错误情况，比事后补 wiki 可靠。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

*路径操作装饰器*支持多种配置参数。

> **警告：警告**
>
>
> 注意：以下参数应直接传递给*路径操作装饰器*，不能传递给*路径操作函数*。
>

### 响应状态码 { #response-status-code }

可以在*路径操作*的响应中定义（HTTP）`status_code`。

可以直接传递 `int` 代码，比如 `404`。

如果记不住数字码的含义，也可以用 `status` 的快捷常量：

```python
from fastapi import FastAPI, status
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post("/items/", status_code=status.HTTP_201_CREATED)
async def create_item(item: Item) -> Item:
    return item
```

该状态码会用于响应中，并会被添加到 OpenAPI 概图。

> **注意：技术细节**
>
>
> 也可以使用 `from starlette import status` 导入状态码。
>
> **FastAPI** 提供的 `fastapi.status` 与 `starlette.status` 相同，方便你作为开发者使用。实际上它直接来自 Starlette。
>

### 标签 { #tags }

可以通过传入由 `str` 组成的 `list`（通常只有一个 `str`）的参数 `tags`，为*路径操作*添加标签：

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post("/items/", tags=["items"])
async def create_item(item: Item) -> Item:
    return item

@app.get("/items/", tags=["items"])
async def read_items():
    return [{"name": "Foo", "price": 42}]

@app.get("/users/", tags=["users"])
async def read_users():
    return [{"username": "johndoe"}]
```

OpenAPI 概图会自动添加标签，供 API 文档接口使用：

![官方示意图](../assets/25-path-operation-configuration-official-image01.png)

#### 使用 Enum 的标签 { #tags-with-enums }

如果你的应用很大，可能会积累出很多标签，你会希望确保相关的*路径操作*始终使用相同的标签。

这种情况下，把标签存放在 `Enum` 中会更合适。

**FastAPI** 对此的支持与使用普通字符串相同：

```python
from enum import Enum

from fastapi import FastAPI

app = FastAPI()

class Tags(Enum):
    items = "items"
    users = "users"

@app.get("/items/", tags=[Tags.items])
async def get_items():
    return ["Portal gun", "Plumbus"]

@app.get("/users/", tags=[Tags.users])
async def read_users():
    return ["Rick", "Morty"]
```

### 摘要和描述 { #summary-and-description }

可以添加 `summary` 和 `description`：

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post(
    "/items/",
    summary="Create an item",
    description="Create an item with all the information, name, description, price, tax and a set of unique tags",
)
async def create_item(item: Item) -> Item:
    return item
```

### 从 docstring 获取描述 { #description-from-docstring }

描述内容比较长且占用多行时，可以在函数的 <dfn title="作为函数内部的第一个表达式（不赋给任何变量）的多行字符串，用于文档用途">文档字符串</dfn> 中声明*路径操作*的描述，**FastAPI** 会从中读取。

文档字符串支持 [Markdown](https://en.wikipedia.org/wiki/Markdown)，能正确解析和显示 Markdown 的内容，但要注意文档字符串的缩进。

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post("/items/", summary="Create an item")
async def create_item(item: Item) -> Item:
    """
    Create an item with all the information:

    - **name**: each item must have a name
    - **description**: a long description
    - **price**: required
    - **tax**: if the item doesn't have tax, you can omit this
    - **tags**: a set of unique tag strings for this item
    """
    return item
```

它会在交互式文档中使用：

![官方示意图](../assets/25-path-operation-configuration-official-image02.png)

### 响应描述 { #response-description }

`response_description` 参数用于定义响应的描述说明：

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: set[str] = set()

@app.post(
    "/items/",
    summary="Create an item",
    response_description="The created item",
)
async def create_item(item: Item) -> Item:
    """
    Create an item with all the information:

    - **name**: each item must have a name
    - **description**: a long description
    - **price**: required
    - **tax**: if the item doesn't have tax, you can omit this
    - **tags**: a set of unique tag strings for this item
    """
    return item
```

> **注意：注意**
>
>
> 注意，`response_description` 只用于描述响应，`description` 一般则用于描述*路径操作*。
>

> **提示：提示**
>
>
> OpenAPI 规定每个*路径操作*都要有响应描述。
>
> 如果没有定义响应描述，**FastAPI** 则自动生成内容为 "Successful response" 的响应描述。
>

![官方示意图](../assets/25-path-operation-configuration-official-image03.png)

### 弃用*路径操作* { #deprecate-a-path-operation }

如果需要把*路径操作*标记为<dfn title="过时，建议不要使用">弃用</dfn>，但不删除它，可以传入 `deprecated` 参数：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/", tags=["items"])
async def read_items():
    return [{"name": "Foo", "price": 42}]

@app.get("/users/", tags=["users"])
async def read_users():
    return [{"username": "johndoe"}]

@app.get("/elements/", tags=["items"], deprecated=True)
async def read_elements():
    return [{"item_id": "Foo"}]
```

API 文档会把该路径操作标记为弃用：

![官方示意图](../assets/25-path-operation-configuration-official-image04.png)

下图显示了正常*路径操作*与弃用*路径操作* 的区别：

![官方示意图](../assets/25-path-operation-configuration-official-image05.png)

### 小结 { #recap }

通过传递参数给*路径操作装饰器*，即可轻松地配置*路径操作*、添加元数据。

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/items/&quot;, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">tags=[&quot;items&quot;]</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">summary=&quot;Read items&quot;</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;description=&quot;Get a list of items.&quot;,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">deprecated=False</span>)<br>
def read_items():<br>
&nbsp;&nbsp;&nbsp;&nbsp;return [{&quot;name&quot;: &quot;Foo&quot;}]
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">tags</b>：官方：文档页按 tags 分组，约等于 Swagger 的 @Tag</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">summary</b>：文档里接口标题一行，description 是详细说明</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">deprecated</b>：标记弃用，文档里划线显示；include_in_schema=False 可隐藏</span></div>
</div>
</div>

## 增补：一问一答

**问**：summary 与 description 分工是什么？

<details><summary>看答案</summary>
summary 是列表里的短标题，description 是展开后的长说明。
</details>

**问**：`deprecated=True` 后接口还能调用吗？

<details><summary>看答案</summary>
能，只是文档标灰提示迁移，行为不变。
</details>

**问**：`include_in_schema=False` 能当安全措施吗？

<details><summary>看答案</summary>
不能，只是不进文档，知道路径的人照样能调，鉴权要另做。
</details>

## 增补：项目对照（agent-starter）

- 给 `/health`、`/agent` 补 tags 与中文 summary/description，`/docs` 打开即可演示与自测。
- 接口增长后按域分组：agent（对话）、tools（工具清单）、sessions（会话）、admin（管理）；admin 组接口考虑隐藏或加鉴权。
- 旧接口迁移先 deprecated 后删除，summary 里写明替代路径。
- 文档写清错误情况：`/agent` 的 description 应列明三类 422 的 code（24 节），调用方照文档写分支。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**文档即配置：tags 分组、summary/description 说明、deprecated 弃用**。都写在装饰器里，OpenAPI 自动生成。

## 本章自检

- [ ] 能写出带 tags/summary/description 的接口并在 /docs 里核对效果。
- [ ] 能说清 deprecated 与 include_in_schema 的区别及各自边界。
- [ ] 知道 operation_id 何时需要显式指定。
- [ ] 运行示例，确认 openapi.json 相关断言通过。
