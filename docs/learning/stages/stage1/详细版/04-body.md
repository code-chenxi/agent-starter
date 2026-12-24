# 请求体 ⭐

清单：[阶段1 04-body](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/body/

POST/PUT 传结构化 JSON 数据时，把数据形状声明成 Pydantic `BaseModel`，函数参数标这个模型，FastAPI 自动解析+校验+转成对象。

## 本节目标

- 能声明 BaseModel 并在 POST 接口接收
- 知道必填/可选字段的判定与 422 结构
- 会用 model_dump / exclude_unset
- 能说清三类参数的自动分拣规则

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **请求体 = BaseModel 子类**：字段即 JSON 的键，类型注解即校验规则；参数标模型类型就自动从请求体取数。
- **字段无默认值 = 必填，缺失或类型不对返回 422**，detail 精确到字段名，函数不执行。
- **字段有默认值 = 可选**：`description: str | None = None` 不传就是 None。
- **拿到的是模型对象不是 dict**：用 `req.text` 属性访问；要转回 dict 用 `req.model_dump()`，排除未传字段用 `model_dump(exclude_unset=True)`。
- **请求体与路径/查询参数可同接口共存**：PUT /sessions/{id}?notify=true + JSON 体，FastAPI 自动分拣。
- **数字字段传字符串数字会被转换**（如 price 传 "9.9" 转 float），这是 Pydantic 的宽松模式；要严格拒绝需另配。
- **和 Spring 对照**：BaseModel ≈ DTO 类，参数标模型 ≈ `@RequestBody`，校验失败 422 ≈ `@Valid` 失败的 400（状态码不同）。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

当你需要从客户端（比如浏览器）向你的 API 发送数据时，会把它作为**请求体**发送。

**请求体**是客户端发送给你的 API 的数据。**响应体**是你的 API 发送给客户端的数据。

你的 API 几乎总是需要发送**响应体**。但客户端不一定总是要发送**请求体**，有时它们只请求某个路径，可能带一些查询参数，但不会发送请求体。

使用 [Pydantic](https://pydantic.dev/docs/) 模型来声明**请求体**，能充分利用它的功能和优点。

> **注意：注意**
>
>
> 发送数据应使用以下之一：`POST`（最常见）、`PUT`、`DELETE` 或 `PATCH`。
>
> 规范中没有定义用 `GET` 请求发送请求体的行为，但 FastAPI 仍支持这种方式，只用于非常复杂/极端的用例。
>
> 由于不推荐，在使用 `GET` 时，Swagger UI 的交互式文档不会显示请求体的文档，而且中间的代理可能也不支持它。
>

### 导入 Pydantic 的 `BaseModel` { #import-pydantics-basemodel }

首先，你需要从 `pydantic` 中导入 `BaseModel`：

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.post("/items/")
async def create_item(item: Item):
    return item
```

### 创建数据模型 { #create-your-data-model }

然后，把数据模型声明为继承 `BaseModel` 的类。

使用 Python 标准类型声明所有属性：

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.post("/items/")
async def create_item(item: Item):
    return item
```

与声明查询参数一样，包含默认值的模型属性是可选的，否则就是必选的。把默认值设为 `None` 可使其变为可选。

例如，上述模型声明如下 JSON "`object`"（即 Python `dict`）：

```JSON
{
    "name": "Foo",
    "description": "An optional description",
    "price": 45.2,
    "tax": 3.5
}
```

...由于 `description` 和 `tax` 是可选的（默认值为 `None`），下面的 JSON "`object`" 也有效：

```JSON
{
    "name": "Foo",
    "price": 45.2
}
```

### 声明为参数 { #declare-it-as-a-parameter }

使用与声明路径和查询参数相同的方式，把它添加至*路径操作*：

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.post("/items/")
async def create_item(item: Item):
    return item
```

...并把其类型声明为你创建的模型 `Item`。

### 结果 { #results }

仅使用这些 Python 类型声明，**FastAPI** 就可以：

* 以 JSON 形式读取请求体。
* （在必要时）把请求体转换为对应的类型。
* 校验数据。
    * 数据无效时返回清晰的错误信息，并指出错误数据的确切位置和内容。
* 把接收的数据赋值给参数 `item`。
    * 因为你把函数中的参数类型声明为 `Item`，所以还能获得所有属性及其类型的编辑器支持（补全等）。
* 为你的模型生成 [JSON Schema](https://json-schema.org) 定义，如果对你的项目有意义，还可以在其他地方使用它们。
* 这些 schema 会成为生成的 OpenAPI Schema 的一部分，并被自动文档的 <abbr title="User Interfaces - 用户界面">UIs</abbr> 使用。

### 自动文档 { #automatic-docs }

你的模型的 JSON Schema 会成为生成的 OpenAPI Schema 的一部分，并显示在交互式 API 文档中：

![官方示意图](../assets/04-body-official-image01.png)

并且，还会用于需要它们的每个*路径操作*的 API 文档中：

![官方示意图](../assets/04-body-official-image02.png)

### 编辑器支持 { #editor-support }

在编辑器中，函数内部你会在各处得到类型提示与补全（如果接收的不是 Pydantic 模型，而是 `dict`，就不会有这样的支持）：

![官方示意图](../assets/04-body-official-image03.png)

还支持检查错误的类型操作：

![官方示意图](../assets/04-body-official-image04.png)

这并非偶然，整个框架都是围绕这种设计构建的。

并且在设计阶段、实现之前就进行了全面测试，以确保它能在所有编辑器中正常工作。

我们甚至对 Pydantic 本身做了一些改动以支持这些功能。

上面的截图来自 [Visual Studio Code](https://code.visualstudio.com)。

但使用 [PyCharm](https://www.jetbrains.com/pycharm/) 和大多数其他 Python 编辑器，你也会获得相同的编辑器支持：

![官方示意图](../assets/04-body-official-image05.png)

> **提示：提示**
>
>
> 如果你使用 [PyCharm](https://www.jetbrains.com/pycharm/) 作为编辑器，可以使用 [Pydantic PyCharm 插件](https://github.com/koxudaxi/pydantic-pycharm-plugin/)。
>
> 它能改进对 Pydantic 模型的编辑器支持，包括：
>
> * 自动补全
> * 类型检查
> * 代码重构
> * 查找
> * 代码审查
>

### 使用模型 { #use-the-model }

在函数内部直接访问模型对象的所有属性：

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.post("/items/")
async def create_item(item: Item):
    item_dict = item.model_dump()
    if item.tax is not None:
        price_with_tax = item.price + item.tax
        item_dict.update({"price_with_tax": price_with_tax})
    return item_dict
```

### 请求体 + 路径参数 { #request-body-path-parameters }

可以同时声明路径参数和请求体。

**FastAPI** 能识别与**路径参数**匹配的函数参数应该**从路径中获取**，而声明为 Pydantic 模型的函数参数应该**从请求体中获取**。

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item):
    return {"item_id": item_id, **item.model_dump()}
```

### 请求体 + 路径 + 查询参数 { #request-body-path-query-parameters }

也可以同时声明**请求体**、**路径**和**查询**参数。

**FastAPI** 会分别识别它们，并从正确的位置获取数据。

```python
from fastapi import FastAPI
from pydantic import BaseModel

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None

app = FastAPI()

@app.put("/items/{item_id}")
async def update_item(item_id: int, item: Item, q: str | None = None):
    result = {"item_id": item_id, **item.model_dump()}
    if q:
        result.update({"q": q})
    return result
```

函数参数按如下规则进行识别：

* 如果该参数也在**路径**中声明了，它就是路径参数。
* 如果该参数是（`int`、`float`、`str`、`bool` 等）**单一类型**，它会被当作**查询**参数。
* 如果该参数的类型声明为 **Pydantic 模型**，它会被当作请求**体**。

> **注意：注意**
>
>
> FastAPI 会根据默认值 `= None` 知道 `q` 的值不是必填的。
>
> `str | None` 并不是 FastAPI 用来判断是否必填的依据；是否必填由是否有默认值 `= None` 决定。
>
> 但添加这些类型注解可以让你的编辑器提供更好的支持并检测错误。
>

### 不使用 Pydantic { #without-pydantic }

即便不使用 Pydantic 模型也能使用 **Body** 参数。详见[请求体 - 多参数：请求体中的单值](https://fastapi.tiangolo.com/zh/tutorial/body-multiple-params/#singular-values-in-body)。

## 增补：标注图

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

## 增补：一问一答

**问**：请求体缺必填字段返回什么？

<details><summary>看答案</summary>
422，detail 指出缺哪个字段，函数不执行。
</details>

**问**：模型对象怎么转 dict 且只含调用方传过的字段？

<details><summary>看答案</summary>
req.model_dump(exclude_unset=True)。
</details>

**问**：price: float 传 "9.9" 字符串会怎样？

<details><summary>看答案</summary>
被 Pydantic 转换为 9.9 通过校验（宽松模式）。
</details>

## 增补：项目对照（agent-starter）

- app.py 的 AgentRequest 就是这一节的标准用法：text 必填、Field 限长、validator 去空白。
- ToolCall 模型校验 mock_llm 的输出，说明 BaseModel 不只校验 HTTP 请求，任何 dict 都能 model_validate。
- 以后加 temperature、max_tokens 等生成参数，就往 AgentRequest 加带默认值的字段，老调用方不受影响。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**请求体用 BaseModel 声明，参数标模型类型就自动解析校验**。必填看有没有默认值，函数里拿到的是对象不是 dict。

## 本章自检

- [ ] 能声明 BaseModel 并在 POST 接口接收
- [ ] 知道必填/可选字段的判定与 422 结构
- [ ] 会用 model_dump / exclude_unset
- [ ] 能说清三类参数的自动分拣规则
