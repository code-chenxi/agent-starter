# dataclass 支持

清单：[阶段2 15-dataclasses](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/dataclasses/（MIT 许可）

## 本节目标

- 能用 dataclass 收请求体
- 知道与 BaseModel 的取舍
- 可变默认值用 default_factory

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **dataclass 可作模型**：请求体、响应模型都能用，字段类型注解驱动校验
- **校验强度弱于 BaseModel**：嵌套、约束、别名等高级能力不如 Pydantic 原生模型
- **field(default_factory=...)**：可变默认值照 dataclass 规矩写，别用 =[]
- **与 BaseModel 互转**：新代码优先 BaseModel；老 dataclass 不必为 FastAPI 重写
- **响应过滤同样生效**：response_model=SomeDataclass 时多余字段被挡

</details>

FastAPI 基于 **Pydantic** 构建，我已经向你展示过如何使用 Pydantic 模型声明请求与响应。

但 FastAPI 也支持以相同方式使用 [`dataclasses`](https://docs.python.org/3/library/dataclasses.html)：

```python
from dataclasses import dataclass

from fastapi import FastAPI

@dataclass
class Item:
    name: str
    price: float
    description: str | None = None
    tax: float | None = None

app = FastAPI()

@app.post("/items/")
async def create_item(item: Item):
    return item
```

这仍然得益于 **Pydantic**，因为它对 [`dataclasses` 的内置支持](https://pydantic.dev/docs/validation/latest/concepts/dataclasses/#usage-of-stdlib-dataclasses-with-basemodel)。

因此，即便上面的代码没有显式使用 Pydantic，FastAPI 也会使用 Pydantic 将那些标准数据类转换为 Pydantic 风格的 dataclasses。

并且，它仍然支持以下功能：

* 数据验证
* 数据序列化
* 数据文档等

这与使用 Pydantic 模型时的工作方式相同。而且底层实际上也是借助 Pydantic 实现的。

> **注意：注意**
>
>
> 请注意，数据类不能完成 Pydantic 模型能做的所有事情。
>
> 因此，你可能仍然需要使用 Pydantic 模型。
>
> 但如果你已有一堆数据类，这个技巧可以让它们很好地为使用 FastAPI 的 Web API 所用。🤓
>

### 在 `response_model` 中使用数据类 { #dataclasses-in-response-model }

你也可以在 `response_model` 参数中使用 `dataclasses`：

```python
from dataclasses import dataclass, field

from fastapi import FastAPI

@dataclass
class Item:
    name: str
    price: float
    tags: list[str] = field(default_factory=list)
    description: str | None = None
    tax: float | None = None

app = FastAPI()

@app.get("/items/next", response_model=Item)
async def read_next_item():
    return {
        "name": "Island In The Moon",
        "price": 12.99,
        "description": "A place to be playin' and havin' fun",
        "tags": ["breater"],
    }
```

该数据类会被自动转换为 Pydantic 的数据类。

这样，它的模式会显示在 API 文档界面中：

![官方示意图](../assets/15-dataclasses-official-image01.png)

### 在嵌套数据结构中使用数据类 { #dataclasses-in-nested-data-structures }

你也可以把 `dataclasses` 与其它类型注解组合在一起，创建嵌套数据结构。

在某些情况下，你可能仍然需要使用 Pydantic 的 `dataclasses` 版本。例如，如果自动生成的 API 文档出现错误。

在这种情况下，你可以直接把标准的 `dataclasses` 替换为 `pydantic.dataclasses`，它是一个可直接替换的实现：

```python
from dataclasses import field  # (1)

from fastapi import FastAPI
from pydantic.dataclasses import dataclass  # (2)

@dataclass
class Item:
    name: str
    description: str | None = None

@dataclass
class Author:
    name: str
    items: list[Item] = field(default_factory=list)  # (3)

app = FastAPI()

@app.post("/authors/{author_id}/items/", response_model=Author)  # (4)
async def create_author_items(author_id: str, items: list[Item]):  # (5)
    return {"name": author_id, "items": items}  # (6)

@app.get("/authors/", response_model=list[Author])  # (7)
def get_authors():  # (8)
    return [  # (9)
        {
            "name": "Breaters",
            "items": [
                {
                    "name": "Island In The Moon",
                    "description": "A place to be playin' and havin' fun",
                },
                {"name": "Holy Buddies"},
            ],
        },
        {
            "name": "System of an Up",
            "items": [
                {
                    "name": "Salt",
                    "description": "The kombucha mushroom people's favorite",
                },
                {"name": "Pad Thai"},
                {
                    "name": "Lonely Night",
                    "description": "The mostests lonliest nightiest of allest",
                },
            ],
        },
    ]
```

1. 我们仍然从标准库的 `dataclasses` 导入 `field`。
2. `pydantic.dataclasses` 是 `dataclasses` 的可直接替换版本。
3. `Author` 数据类包含一个由 `Item` 数据类组成的列表。
4. `Author` 数据类被用作 `response_model` 参数。
5. 你可以将其它标准类型注解与数据类一起用作请求体。

   在本例中，它是一个 `Item` 数据类列表。
6. 这里我们返回一个字典，里面的 `items` 是一个数据类列表。

   FastAPI 仍然能够将数据<dfn title="把数据转换为可以传输的格式">序列化</dfn>为 JSON。
7. 这里的 `response_model` 使用了 “`Author` 数据类列表” 的类型注解。

   同样，你可以将 `dataclasses` 与标准类型注解组合使用。
8. 注意，这个 *路径操作函数* 使用的是常规的 `def` 而不是 `async def`。

   一如既往，在 FastAPI 中你可以按需组合 `def` 和 `async def`。

   如果需要回顾何时用哪一个，请查看关于 [`async` 和 `await`](https://fastapi.tiangolo.com/zh/.async/#in-a-hurry) 的文档中的 _“急不可待？”_ 一节。
9. 这个 *路径操作函数* 返回的不是数据类（当然也可以返回数据类），而是包含内部数据的字典列表。

   FastAPI 会使用（包含数据类的）`response_model` 参数来转换响应。

你可以将 `dataclasses` 与其它类型注解以多种不同方式组合，来构建复杂的数据结构。

更多细节请参考上面代码中的内联注释提示。

### 深入学习 { #learn-more }

你还可以把 `dataclasses` 与其它 Pydantic 模型组合、从它们继承、把它们包含到你自己的模型中等。

想了解更多，请查看 [Pydantic 关于 dataclasses 的文档](https://pydantic.dev/docs/validation/latest/concepts/dataclasses/)。

### 版本 { #version }

自 FastAPI 版本 `0.67.0` 起可用。🔖

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
from <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">dataclass</span>es import dataclass<br>
<br>
@dataclass<br>
class Item:<br>
&nbsp;&nbsp;&nbsp;&nbsp;name: str<br>
&nbsp;&nbsp;&nbsp;&nbsp;price: float = 0.0<br>
<br>
@app.post(&#x27;/items&#x27;)<br>
def create(item: Item): return item
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">dataclass 可作模型</b>：请求体、响应模型都能用，字段类型注解驱动校验</span></div>
</div>
</div>

## 一问一答

**问**：dataclass 能作 response_model 吗？

<details><summary>看答案</summary>
能，同样过滤字段。
</details>

**问**：新项目选 dataclass 还是 BaseModel？

<details><summary>看答案</summary>
BaseModel，校验能力完整。
</details>

**问**：list 默认值怎么写？

<details><summary>看答案</summary>
field(default_factory=list)。
</details>

## 项目对照（agent-starter）

对照 agent-starter：项目模型已是 Pydantic BaseModel，不必换；将来接车载模拟的老代码若满是 dataclass，可直接挂接口不用先改造。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

标准库 dataclass 也能当请求/响应模型：框架借 Pydantic 的适配层给它加校验，适合已有 dataclass 代码的项目渐进接入。

- 可变默认值写 =[] 共享状态
- 以为 dataclass 有 BaseModel 全部校验能力

## 本章自检

- [ ] 能用 dataclass 收请求体
- [ ] 知道与 BaseModel 的取舍
- [ ] 可变默认值用 default_factory
- [ ] 示例 `examples/stage2/15_dataclasses.py` 能独立跑通并看懂每条断言
