# 路径参数 ⭐

清单：[阶段1 02-path-params](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/path-params/

把 URL 里的一段变成函数参数：`/sessions/{session_id}`。类型注解决定它被转成 int 还是 str，转换失败自动 422，不用手写校验。

## 本节目标

- 能写 int 路径参数并预判非法值的 422
- 知道固定路径优先注册的原因
- 能用 Enum 限定合法取值
- 知道 :path 转换器的用途与代价

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **路径里 `{名字}` 与函数参数同名**，FastAPI 把该段字符串按注解类型转换后传入，如 `session_id: int` 收到的是整数。
- **转换失败返回 422** 并在 detail 里指出位置（loc 含 path），函数根本不会被执行。
- **固定路径必须写在参数路径前面**：先定义 `/sessions/me` 再定义 `/sessions/{session_id}`，否则 me 会被当成 session_id 去转 int 而 422。
- **枚举参数用 `Enum` 子类**：`class ModelName(str, Enum)`，传非法值 422，/docs 里自动变成下拉选项。
- **想捕获含斜杠的整段路径用 `:path` 转换器**：`/files/{file_path:path}` 能匹配 `a/b/c.txt`。
- **路径参数永远必填**——它在 URL 里，没有就不匹配路由（404），不存在「可选路径参数」的概念，可选就用查询参数。
- **和 Spring 对照**：`{session_id}` + 参数 ≈ `@GetMapping("/sessions/{id}")` + `@PathVariable`，只是 FastAPI 靠同名自动绑定。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

你可以使用与 Python 字符串格式化相同的语法声明路径“参数”或“变量”：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/{item_id}")
async def read_item(item_id):
    return {"item_id": item_id}
```

路径参数 `item_id` 的值会作为参数 `item_id` 传递给你的函数。

运行示例并访问 [http://127.0.0.1:8000/items/foo](http://127.0.0.1:8000/items/foo)，可获得如下响应：

```JSON
{"item_id":"foo"}
```

### 声明路径参数的类型 { #path-parameters-with-types }

使用 Python 标准类型注解，声明路径操作函数中路径参数的类型：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/items/{item_id}")
async def read_item(item_id: int):
    return {"item_id": item_id}
```

本例把 `item_id` 的类型声明为 `int`。

> **提示：提示**
>
>
> 类型声明将为函数提供错误检查、代码补全等编辑器支持。
>

### 数据<dfn title="也称为：序列化、解析、编组">转换</dfn> { #data-conversion }

运行示例并访问 [http://127.0.0.1:8000/items/3](http://127.0.0.1:8000/items/3)，返回的响应如下：

```JSON
{"item_id":3}
```

> **提示：提示**
>
>
> 注意，函数接收并返回的值是 `3`（ `int`），不是 `"3"`（`str`）。
>
> **FastAPI** 通过类型声明自动进行请求的<dfn title="将来自 HTTP 请求中的字符串转换为 Python 数据类型">“解析”</dfn>。
>

### 数据校验 { #data-validation }

通过浏览器访问 [http://127.0.0.1:8000/items/foo](http://127.0.0.1:8000/items/foo)，接收如下 HTTP 错误信息：

```JSON
{
  "detail": [
    {
      "type": "int_parsing",
      "loc": [
        "path",
        "item_id"
      ],
      "msg": "Input should be a valid integer, unable to parse string as an integer",
      "input": "foo"
    }
  ]
}
```

这是因为路径参数 `item_id` 的值（`"foo"`）的类型不是 `int`。

值的类型不是 `int` 而是浮点数（`float`）时也会显示同样的错误，比如： [http://127.0.0.1:8000/items/4.2](http://127.0.0.1:8000/items/4.2)

> **提示：提示**
>
>
> **FastAPI** 使用同样的 Python 类型声明实现了数据校验。
>
> 注意，上面的错误清晰地指出了未通过校验的具体位置。
>
> 这在开发调试与 API 交互的代码时非常有用。
>

### 文档 { #documentation }

访问 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)，查看自动生成的交互式 API 文档：

![官方示意图](../assets/02-path-params-official-image01.png)

> **提示：提示**
>
>
> 还是使用 Python 类型声明，**FastAPI** 提供了（集成 Swagger UI 的）自动交互式文档。
>
> 注意，路径参数的类型是整数。
>

### 基于标准的好处，备选文档 { #standards-based-benefits-alternative-documentation }

生成的 schema 基于 [OpenAPI](https://github.com/OAI/OpenAPI-Specification/blob/main/versions/3.1.0.md) 标准，所以能兼容很多工具。

因此，**FastAPI** 还内置了 ReDoc 生成的备选 API 文档，可在此查看 [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)：

![官方示意图](../assets/02-path-params-official-image02.png)

同样，还有很多兼容工具，包括多种语言的代码生成工具。

### Pydantic { #pydantic }

所有数据校验都由 [Pydantic](https://pydantic.dev/docs/) 在幕后完成，因此你能从中获得所有好处。而且你可以放心。

同样，`str`、`float`、`bool` 以及很多复合数据类型都可以使用类型声明。

接下来的章节会介绍其中的好几种。

### 顺序很重要 { #order-matters }

有时，*路径操作*中的路径是写死的。

比如要使用 `/users/me` 获取当前用户的数据。

然后还要使用 `/users/{user_id}`，通过用户 ID 获取指定用户的数据。

由于*路径操作*是按顺序依次运行的，因此，一定要在 `/users/{user_id}` 之前声明 `/users/me` ：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/users/me")
async def read_user_me():
    return {"user_id": "the current user"}

@app.get("/users/{user_id}")
async def read_user(user_id: str):
    return {"user_id": user_id}
```

否则，`/users/{user_id}` 将匹配 `/users/me`，FastAPI 会**认为**正在接收值为 `"me"` 的 `user_id` 参数。

同样，你不能重复定义一个路径操作：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/users")
async def read_users():
    return ["Rick", "Morty"]

@app.get("/users")
async def read_users2():
    return ["Bean", "Elfo"]
```

由于路径首先匹配，始终会使用第一个定义的。

### 预设值 { #predefined-values }

如果你的*路径操作*接收一个*路径参数*，但你希望可能有效的*路径参数*值是预设的，可以使用标准 Python <abbr title="Enumeration - 枚举">`Enum`</abbr>。

#### 创建 `Enum` 类 { #create-an-enum-class }

导入 `StrEnum` 并创建继承自它的子类。

`StrEnum` 成员也是字符串，因此 API 文档会知道值必须是 `string` 类型，并且能正确渲染。

然后，创建包含固定值的类属性，这些固定值是可用的有效值：

```python
from enum import StrEnum

from fastapi import FastAPI

class ModelName(StrEnum):
    alexnet = "alexnet"
    resnet = "resnet"
    lenet = "lenet"

app = FastAPI()

@app.get("/models/{model_name}")
async def get_model(model_name: ModelName):
    if model_name is ModelName.alexnet:
        return {"model_name": model_name, "message": "Deep Learning FTW!"}

    if model_name.value == "lenet":
        return {"model_name": model_name, "message": "LeCNN all the images"}

    return {"model_name": model_name, "message": "Have some residuals"}
```

> **提示：提示**
>
>
> 如果你好奇，"AlexNet"、"ResNet" 和 "LeNet" 只是机器学习<dfn title="技术上来说是深度学习模型架构">模型</dfn>的名字。
>

#### 声明*路径参数* { #declare-a-path-parameter }

使用你创建的枚举类（`ModelName`）创建带有类型注解的*路径参数*：

```python
from enum import StrEnum

from fastapi import FastAPI

class ModelName(StrEnum):
    alexnet = "alexnet"
    resnet = "resnet"
    lenet = "lenet"

app = FastAPI()

@app.get("/models/{model_name}")
async def get_model(model_name: ModelName):
    if model_name is ModelName.alexnet:
        return {"model_name": model_name, "message": "Deep Learning FTW!"}

    if model_name.value == "lenet":
        return {"model_name": model_name, "message": "LeCNN all the images"}

    return {"model_name": model_name, "message": "Have some residuals"}
```

#### 查看文档 { #check-the-docs }

由于*路径参数*的可用值是预定义的，交互式文档可以很好地显示它们：

![官方示意图](../assets/02-path-params-official-image03.png)

#### 使用 Python *枚举* { #working-with-python-enumerations }

*路径参数*的值是一个*枚举成员*。

##### 比较*枚举成员* { #compare-enumeration-members }

可以将其与你创建的枚举 `ModelName` 中的*枚举成员*进行比较：

```python
from enum import StrEnum

from fastapi import FastAPI

class ModelName(StrEnum):
    alexnet = "alexnet"
    resnet = "resnet"
    lenet = "lenet"

app = FastAPI()

@app.get("/models/{model_name}")
async def get_model(model_name: ModelName):
    if model_name is ModelName.alexnet:
        return {"model_name": model_name, "message": "Deep Learning FTW!"}

    if model_name.value == "lenet":
        return {"model_name": model_name, "message": "LeCNN all the images"}

    return {"model_name": model_name, "message": "Have some residuals"}
```

##### 获取*枚举值* { #get-the-enumeration-value }

使用 `model_name.value` 或通用的 `your_enum_member.value` 获取实际的值（本例中为 `str`）：

```python
from enum import StrEnum

from fastapi import FastAPI

class ModelName(StrEnum):
    alexnet = "alexnet"
    resnet = "resnet"
    lenet = "lenet"

app = FastAPI()

@app.get("/models/{model_name}")
async def get_model(model_name: ModelName):
    if model_name is ModelName.alexnet:
        return {"model_name": model_name, "message": "Deep Learning FTW!"}

    if model_name.value == "lenet":
        return {"model_name": model_name, "message": "LeCNN all the images"}

    return {"model_name": model_name, "message": "Have some residuals"}
```

> **提示：提示**
>
>
> 使用 `ModelName.lenet.value` 也能获取值 `"lenet"`。
>

##### 返回*枚举成员* { #return-enumeration-members }

即使嵌套在 JSON 响应体里（例如，`dict`），也可以从你的*路径操作*返回*枚举成员*。

返回给客户端之前，会把它们转换为对应的值（本例中为字符串）：

```python
from enum import StrEnum

from fastapi import FastAPI

class ModelName(StrEnum):
    alexnet = "alexnet"
    resnet = "resnet"
    lenet = "lenet"

app = FastAPI()

@app.get("/models/{model_name}")
async def get_model(model_name: ModelName):
    if model_name is ModelName.alexnet:
        return {"model_name": model_name, "message": "Deep Learning FTW!"}

    if model_name.value == "lenet":
        return {"model_name": model_name, "message": "LeCNN all the images"}

    return {"model_name": model_name, "message": "Have some residuals"}
```

客户端中的 JSON 响应如下：

```JSON
{
  "model_name": "alexnet",
  "message": "Deep Learning FTW!"
}
```

### 包含路径的路径参数 { #path-parameters-containing-paths }

假设你有一个路径为 `/files/{file_path}` 的*路径操作*。

但需要 `file_path` 本身也包含*路径*，比如，`home/johndoe/myfile.txt`。

因此，该文件的 URL 可能是这样的：`/files/home/johndoe/myfile.txt`。

#### OpenAPI 支持 { #openapi-support }

OpenAPI 不支持声明内部包含*路径*的*路径参数*，因为这会导致测试和定义更加困难。

不过，仍可使用 Starlette 内部工具之一在 **FastAPI** 中实现这一功能。

而且不影响文档正常运行，但是不会添加该参数应包含路径的说明。

#### 路径转换器 { #path-convertor }

直接使用 Starlette 的选项，就可以用如下 URL 声明包含*路径*的*路径参数*：

```
/files/{file_path:path}
```

本例中，参数名为 `file_path`，结尾部分的 `:path` 说明该参数应匹配任意*路径*。

用法如下：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/files/{file_path:path}")
async def read_file(file_path: str):
    return {"file_path": file_path}
```

> **提示：提示**
>
>
> 你可能需要参数包含 `/home/johndoe/myfile.txt`，即以斜杠（`/`）开头。
>
> 本例中的 URL 是 `/files//home/johndoe/myfile.txt`。注意，`files` 和 `home` 之间要使用双斜杠（`//`）。
>

### 小结 { #recap }

通过简短、直观的 Python 标准类型声明，**FastAPI** 可以获得：

* 编辑器支持：错误检查，代码自动补全等
* 数据 "<dfn title="将来自 HTTP 请求中的字符串转换为 Python 数据类型">解析</dfn>"
* 数据校验
* API 注解和自动文档

只需要声明一次即可。

这可能是除了性能以外，**FastAPI** 与其它框架相比的主要优势。

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/sessions/<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">{session_id}</span>&quot;)<br>
def get_session(<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">session_id: int</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;session_id&quot;: session_id}<br>
<br>
@app.get(&quot;/tools/{tool}&quot;)<br>
def get_tool(<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">tool: ToolName</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;tool&quot;: tool.value}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">{session_id}</b>：路径里的占位段，和函数参数同名对应</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">session_id: int</b>：类型注解即校验：传 abc 转不了 int，直接 422，函数不执行</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">ToolName 枚举</b>：限定合法取值，非法工具名在进函数前被拦下，约等于 Spring 的 @PathVariable + 枚举转换</span></div>
</div>
</div>

## 增补：一问一答

**问**：GET /sessions/abc 而 session_id: int，会发生什么？

<details><summary>看答案</summary>
422 校验错误，函数不执行；detail 的 loc 为 ['path','session_id']。
</details>

**问**：为什么 /sessions/me 要定义在 /sessions/{session_id} 前面？

<details><summary>看答案</summary>
路由按注册顺序匹配，me 若先被参数路由吞掉会转 int 失败 422，永远到不了 me 的函数。
</details>

**问**：路径参数能设默认值变可选吗？

<details><summary>看答案</summary>
不能；路径段不存在则路由不匹配 404。可选参数用查询参数。
</details>

## 增补：项目对照（agent-starter）

- 以后 Agent 要支持多会话时，`/sessions/{session_id}/messages` 就是典型路径参数用法。
- 工具名若放路径里，用 Enum 限定 calc/search 等合法工具，比拿到字符串再查 TOOLS 字典更早拦截非法值。
- app.py 现在没有路径参数；加「查某次调用记录 /calls/{call_id}」时 call_id 标 int，非法 id 自动 422。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 增补：动手任务

1. 写 /items/{item_id} int 参数，分别访问 /items/3、/items/foo 看 200 与 422。
2. 把固定路径 /items/me 写到参数路径后面，观察是否被吞。

## 总结

一句话：**路径参数靠同名绑定、靠类型注解校验**。固定路径（如 /sessions/me）必须写在参数路径前面，枚举能把非法取值挡在函数外。

## 本章自检

- [ ] 能写 int 路径参数并预判非法值的 422
- [ ] 知道固定路径优先注册的原因
- [ ] 能用 Enum 限定合法取值
- [ ] 知道 :path 转换器的用途与代价
