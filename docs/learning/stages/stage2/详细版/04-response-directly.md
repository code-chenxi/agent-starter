# 直接返回响应

清单：[阶段2 04-response-directly](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/response-directly/（MIT 许可）

## 本节目标

- 能说清接管后框架不再做什么
- 会手动挑字段防泄露
- 知道何时该接管何时默认

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **接管即全责**：直接返回 JSONResponse 时，response_model 的字段过滤、类型校验全部跳过
- **适合非 JSON 与特殊格式**：纯文本、重定向、文件、已序列化好的字节串都走这条路
- **别把内部字段漏出去**：默认路径靠 response_model 挡 password 等字段，接管后自己把关
- **文档可能与实际脱节**：装饰器声明的 response_model 还在文档里，实际返回却绕过它
- **能默认就默认**：只有默认行为确实不够时才接管，这是进阶不是常态

</details>

当你创建一个 **FastAPI** *路径操作* 时，你可以正常返回以下任意一种数据：`dict`，`list`，Pydantic 模型，数据库模型等等。

如果你声明了 [响应模型](https://fastapi.tiangolo.com/zh/.tutorial/response-model/)，FastAPI 会使用它通过 Pydantic 将数据序列化为 JSON。

如果你没有声明响应模型，**FastAPI** 会使用在 [JSON 兼容编码器](https://fastapi.tiangolo.com/zh/.tutorial/encoder/) 中阐述的 `jsonable_encoder`。
然后，**FastAPI** 会将其放入一个 `JSONResponse` 中。

你也可以直接创建一个 `JSONResponse` 并返回它。

> **提示：提示**
>
>
> 通常使用 [响应模型](https://fastapi.tiangolo.com/zh/.tutorial/response-model/) 会比直接返回 `JSONResponse` 拥有更好的性能，因为它会在 Rust 中使用 Pydantic 序列化数据。
>

### 返回 `Response` { #return-a-response }

你可以返回一个 `Response` 或其任意子类。

> **注意：注意**
>
>
> `JSONResponse` 本身是一个 `Response` 的子类。
>

当你返回一个 `Response` 时，**FastAPI** 会直接传递它。

**FastAPI** 不会用 Pydantic 模型做任何数据转换，不会将响应内容转换成任何类型，等等。

这种特性给你极大的可扩展性。你可以返回任何数据类型，重写任何数据声明或者校验，等等。

这也带来了很大的责任。你必须确保你返回的数据是正确的、格式正确、可被序列化，等等。

### 在 `Response` 中使用 `jsonable_encoder` { #using-the-jsonable-encoder-in-a-response }

由于 **FastAPI** 并未对你返回的 `Response` 做任何改变，你必须确保你已经准备好响应内容。

例如，如果不首先将 Pydantic 模型转换为 `dict`，并将所有数据类型（如 `datetime`、`UUID` 等）转换为兼容 JSON 的类型，则不能将其放入 `JSONResponse` 中。

对于这些情况，在将数据传递给响应之前，你可以使用 `jsonable_encoder` 来转换你的数据：

```python
from datetime import datetime

from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel

class Item(BaseModel):
    title: str
    timestamp: datetime
    description: str | None = None

app = FastAPI()

@app.put("/items/{id}")
def update_item(id: str, item: Item):
    json_compatible_item_data = jsonable_encoder(item)
    return JSONResponse(content=json_compatible_item_data)
```

> **注意：技术细节**
>
>
> 你也可以使用 `from starlette.responses import JSONResponse`。
>
> 出于方便，**FastAPI** 会提供与 `starlette.responses` 相同的 `fastapi.responses` 给开发者。但是大多数可用的响应都直接来自 Starlette。
>

### 返回自定义 `Response` { #returning-a-custom-response }

上面的例子展示了需要的所有部分，但还不够实用，因为你本可以只是直接返回 `item`，而 **FastAPI** 默认帮你把这个 `item` 放到 `JSONResponse` 中，又默认将其转换成了 `dict` 等等。

现在，让我们看看你如何才能返回一个自定义的响应。

假设你想要返回一个 [XML](https://en.wikipedia.org/wiki/XML) 响应。

你可以把你的 XML 内容放到一个字符串中，放到一个 `Response` 中，然后返回：

```python
from fastapi import FastAPI, Response

app = FastAPI()

@app.get("/legacy/")
def get_legacy_data():
    data = """<?xml version="1.0"?>
    <shampoo>
    <Header>
        Apply shampoo here.
    </Header>
    <Body>
        You'll have to use soap here.
    </Body>
    </shampoo>
    """
    return Response(content=data, media_type="application/xml")
```

### 响应模型如何工作 { #how-a-response-model-works }

当你在路径操作中声明一个 [响应模型 - 返回类型](https://fastapi.tiangolo.com/zh/.tutorial/response-model/) 时，**FastAPI** 会使用它通过 Pydantic 将数据序列化为 JSON。

```python
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Item(BaseModel):
    name: str
    description: str | None = None
    price: float
    tax: float | None = None
    tags: list[str] = []

@app.post("/items/")
async def create_item(item: Item) -> Item:
    return item

@app.get("/items/")
async def read_items() -> list[Item]:
    return [
        Item(name="Portal Gun", price=42.0),
        Item(name="Plumbus", price=32.0),
    ]
```

由于这些工作会在 Rust 侧完成，性能将比在常规 Python 中配合 `JSONResponse` 类完成要好得多。

当使用 `response_model` 或返回类型时，FastAPI 不会使用 `jsonable_encoder` 来转换数据（那样会更慢），也不会使用 `JSONResponse` 类。

相反，它会采用使用该响应模型（或返回类型）由 Pydantic 生成的 JSON 字节，并直接返回一个具有正确 JSON 媒体类型（`application/json`）的 `Response`。

### 说明 { #notes }

当你直接返回 `Response` 时，它的数据既没有校验，又不会进行转换（序列化），也不会自动生成文档。

但是你仍可以参考 [OpenAPI 中的额外响应](https://fastapi.tiangolo.com/zh/additional-responses/) 给响应编写文档。

在后续的章节中你可以了解到如何使用/声明这些自定义的 `Response` 的同时还保留自动化的数据转换和文档等。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
from fastapi.responses import <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">JSON</span>Response, PlainTextResponse, RedirectResponse<br>
return PlainTextResponse(&#x27;hello&#x27;)<br>
return RedirectResponse(&#x27;/docs&#x27;)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">适合非 JSON 与特殊格式</b>：纯文本、重定向、文件、已序列化好的字节串都走这条路</span></div>
</div>
</div>

## 一问一答

**问**：直接返回 JSONResponse 还过 response_model 吗？

<details><summary>看答案</summary>
不过，完全绕过。
</details>

**问**：透传上游 JSON 字节用什么？

<details><summary>看答案</summary>
Response(content=raw, media_type='application/json')。
</details>

**问**：RedirectResponse 默认状态码？

<details><summary>看答案</summary>
307。
</details>

## 项目对照（agent-starter）

对照 agent-starter：/chat 正常返回走 response_model 挡内部字段；导出对话记录为 .txt 下载、或跳转到文档页时才直接返回 Response。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

return 一个 Response 对象就是接管：框架不再做 response_model 过滤与序列化，内容、状态码、响应头全归你。

- 接管后漏出内部字段
- 文档声明与实际返回不一致，联调时吵架

## 本章自检

- [ ] 能说清接管后框架不再做什么
- [ ] 会手动挑字段防泄露
- [ ] 知道何时该接管何时默认
- [ ] 示例 `examples/stage2/04_response_directly.py` 能独立跑通并看懂每条断言
