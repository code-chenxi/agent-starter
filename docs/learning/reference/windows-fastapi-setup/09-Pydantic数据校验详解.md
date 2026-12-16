# Pydantic 数据校验详解

- 整理日期：2026-12-09
- 适用环境：Python 3.13、Pydantic 2.14.4、FastAPI、uv
- 学习起点：FastAPI 请求体中的 `class Item(BaseModel)`。
- 官方资料：[Pydantic 官方文档](https://docs.pydantic.dev/latest/)、[Models](https://docs.pydantic.dev/latest/concepts/models/)、[Fields](https://docs.pydantic.dev/latest/concepts/fields/)、[Validators](https://docs.pydantic.dev/latest/concepts/validators/)、[Serialization](https://docs.pydantic.dev/latest/concepts/serialization/)、[Errors](https://docs.pydantic.dev/latest/errors/errors/)。
- FastAPI 关联：[请求体](https://fastapi.tiangolo.com/zh/tutorial/body/)。

## 一、Pydantic 是什么

Pydantic 是一个使用 Python 类型注解定义数据结构，并在运行时解析、校验和转换数据的库。它常用于 API 请求与响应、配置文件、消息队列数据和外部服务返回值。

Python 类型注解本身主要为编辑器、静态检查工具和开发者提供信息；普通 Python 函数不会仅因为写了 `age: int` 就自动检查传入值。Pydantic 的 `BaseModel` 则会在创建模型实例时执行运行时校验。

可以把它先理解成：**用类描述数据形状，把不可信的输入变成经过检查的 Python 对象。**

## 二、安装与版本确认

FastAPI 项目通常已经通过依赖安装了 Pydantic。进入 `ai-lab` 项目目录后查看版本：

```powershell
uv run python -c "import pydantic; print(pydantic.__version__)"
```

如果是在独立项目中使用 Pydantic，可添加依赖：

```powershell
uv add pydantic
```

本笔记示例按 Pydantic v2 编写，使用 `model_dump()`、`model_validate()` 等 v2 API。不要把旧版 Pydantic v1 的 `.dict()`、`.parse_obj()` 当作新代码的首选写法。

## 三、定义模型并校验数据

```python
from pydantic import BaseModel


class User(BaseModel):
    name: str
    age: int


user = User(name="Ada", age="37")
print(user)
print(user.name)
print(user.age, type(user.age).__name__)
```

默认情况下，Pydantic 会尝试把可转换的输入解析为字段声明的类型。因此这里传入的字符串 `"37"` 会被解析为整数 `37`。如果输入无法解析，例如 `age="many"`，创建实例时就会抛出 `ValidationError`。

校验成功后，`user` 是 `User` 实例，字段通过属性访问：`user.name`、`user.age`。校验失败时，不应把原始输入当成有效模型继续使用。

## 四、必填字段、可选字段和默认值

```python
class Product(BaseModel):
    name: str
    description: str | None = None
    price: float
    in_stock: bool = True
```

- `name: str`：必填，值应解析为字符串。
- `description: str | None = None`：可以省略，省略时值为 `None`；提供时可以是字符串或 `None`。
- `price: float`：必填。
- `in_stock: bool = True`：可以省略，省略时使用 `True`。

类型是否允许 `None` 与字段是否可以省略是两个概念：

```python
class Example(BaseModel):
    required_but_nullable: str | None  # 必须提供；值可以是 str 或 None
    optional_text: str | None = None  # 可以不提供；省略时为 None
```

在 Pydantic v2 中，仅写 `str | None` 并不会自动给字段提供默认值；要允许缺省，通常需要显式写 `= None`。

> 可变默认值（如 `list`、`dict`）在 Pydantic 模型中有专门的副本处理机制，但显式使用 `Field(default_factory=...)` 更清晰，也便于表达“每个实例各自创建默认值”。

## 五、用 `Field` 声明约束和元数据

`Field` 可以为字段提供默认值工厂、数值范围、字符串长度限制、标题、说明等信息：

```python
from pydantic import BaseModel, Field


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=80, title="商品名称")
    price: float = Field(gt=0, description="价格必须大于 0")
    quantity: int = Field(default=1, ge=1, le=1000)
    tags: list[str] = Field(default_factory=list)
```

常见约束：

| 参数 | 含义 | 示例 |
|---|---|---|
| `min_length` / `max_length` | 最短 / 最长字符数或集合长度 | `Field(max_length=80)` |
| `gt` / `ge` | 大于 / 大于等于 | `Field(gt=0)` |
| `lt` / `le` | 小于 / 小于等于 | `Field(le=100)` |
| `default` | 缺省时使用的值 | `Field(default=1)` |
| `default_factory` | 每次创建模型时生成默认值 | `Field(default_factory=list)` |
| `title` / `description` | 字段说明元数据 | `Field(description="...")` |

也可以把 `Field` 放在 `Annotated` 中，使类型和校验元数据更清晰：

```python
from typing import Annotated
from pydantic import BaseModel, Field


PositivePrice = Annotated[float, Field(gt=0)]


class Item(BaseModel):
    price: PositivePrice
```

## 六、嵌套模型与集合

模型字段可以是列表、字典或另一个模型，适合描述 JSON 中的嵌套结构：

```python
from pydantic import BaseModel, Field


class Address(BaseModel):
    city: str
    country: str = "China"


class Customer(BaseModel):
    name: str
    addresses: list[Address] = Field(default_factory=list)
    labels: dict[str, str] = Field(default_factory=dict)


customer = Customer.model_validate({
    "name": "Lin",
    "addresses": [{"city": "Shanghai"}],
    "labels": {"level": "gold"},
})
print(customer.addresses[0].city)
print(customer.addresses[0].country)
```

嵌套的字典会继续按 `Address` 模型校验，模型内部字段的错误也会出现在校验错误的位置路径中。

## 七、解析数据与严格模式

常见入口有：

```python
from pydantic import BaseModel


class User(BaseModel):
    name: str
    age: int


payload = {"name": "Ada", "age": "37"}
user = User.model_validate(payload)
user_from_json = User.model_validate_json('{"name": "Ada", "age": 37}')
```

- `Model(...)`：直接用关键字参数创建模型。
- `Model.model_validate(data)`：校验 Python 字典或其他支持的数据。
- `Model.model_validate_json(json_text)`：解析并校验 JSON 文本。

默认模式会进行一些合理的类型转换。有些边界场景需要拒绝转换，可以启用严格模式：

```python
strict_user = User.model_validate({"name": "Ada", "age": "37"}, strict=True)
```

严格模式下，字符串形式的 `"37"` 不会被当作整数接受，会产生校验错误。严格模式是否适合，取决于输入格式：JSON 传输中数字常以 JSON number 表示，表单和查询参数则天然以文本形式传输，盲目全局严格校验可能拒绝本来希望接受的输入。

## 八、序列化：模型转字典或 JSON

```python
user = User(name="Ada", age=37)

python_data = user.model_dump()
json_text = user.model_dump_json()
only_name = user.model_dump(include={"name"})
without_none = user.model_dump(exclude_none=True)
```

- `model_dump()` 返回 Python 字典，嵌套 Pydantic 模型默认也会继续转换为字典。
- `model_dump_json()` 返回 JSON 字符串。
- `include` / `exclude` 可选择字段。
- `exclude_none=True` 可省略值为 `None` 的字段。

不要混淆 Python 字典与 JSON 字符串：把数据交给通常接受 Python 对象的代码时用 `model_dump()`；需要 JSON 文本时用 `model_dump_json()`。

## 九、自定义校验器

简单约束优先用 `Field`。需要自定义规则时可以使用字段校验器：

```python
from typing import Any
from pydantic import BaseModel, field_validator


class Signup(BaseModel):
    username: str

    @field_validator("username")
    @classmethod
    def username_must_be_trimmed(cls, value: str) -> str:
        if value != value.strip():
            raise ValueError("用户名首尾不能包含空格")
        return value
```

字段校验器应返回校验后的值；校验失败时可以抛出 `ValueError` 等异常，Pydantic 会将其整合为 `ValidationError`。不要在校验器中直接抛出 `ValidationError`。

需要检查多个字段之间的关系时，可以使用模型校验器：

```python
from typing import Self
from pydantic import BaseModel, model_validator


class DateRange(BaseModel):
    start: int
    end: int

    @model_validator(mode="after")
    def end_must_not_precede_start(self) -> Self:
        if self.end < self.start:
            raise ValueError("end 不能早于 start")
        return self
```

`mode="after"` 的模型校验器在字段校验后运行，接收模型实例并返回它。避免把可用 `Field` 清楚表达的规则写成复杂校验器。

## 十、在 FastAPI 中使用 Pydantic

FastAPI 使用 Pydantic 模型声明请求体，并自动完成解析、校验和 OpenAPI 文档生成：

```python
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    price: float = Field(gt=0)
    description: str | None = None


@app.post("/items/", response_model=Item)
async def create_item(item: Item) -> Item:
    return item
```

客户端发送 JSON 时，FastAPI 会先依据 `Item` 校验输入。缺少必填字段或价格小于等于 0 时会返回请求验证错误；成功后，路由函数收到的是 `Item` 实例。`response_model=Item` 则声明和过滤响应输出结构。

路径参数、查询参数和请求体的来源由 FastAPI 的路由定义与参数类型共同决定。一般来说，Pydantic 模型参数用于请求体，简单类型参数通常用于路径或查询参数。参见 [FastAPI 官方请求体教程](https://fastapi.tiangolo.com/zh/tutorial/body/)与[查询参数和字符串校验教程](https://fastapi.tiangolo.com/zh/tutorial/query-params-str-validations/)。

## 十一、错误处理

Pydantic 校验失败时会抛出 `ValidationError`。可以使用 `errors()` 查看结构化错误列表：

```python
from pydantic import ValidationError

try:
    User(name="Ada", age="many")
except ValidationError as exc:
    for error in exc.errors():
        print(error["loc"], error["type"], error["msg"])
```

错误信息包含字段位置、错误类型和可读说明。处理不可信输入时，可以把错误转成适合调用方阅读的响应或日志；注意不要把敏感输入原样写进公开日志。

## 十二、常见误区

1. **类型注解不等于运行时校验。** 普通函数的 `age: int` 不会自动验证；Pydantic 模型实例化会。
2. **Pydantic 默认会解析部分类型。** 校验不仅是“拒绝”，也可能包含转换；需要时再启用严格模式。
3. **可空不代表可省略。** `str | None` 仍可能是必填字段；`= None` 才提供缺省值。
4. **`model_dump()` 和 `model_dump_json()` 结果不同。** 一个返回 Python 字典，一个返回 JSON 文本。
5. **避免把 Pydantic 模型当作数据库实体。** 请求/响应数据模型与持久化层模型职责不同，复杂项目通常应明确分层。
6. **不要把所有规则都塞进校验器。** 能用类型和 `Field` 表达的约束优先用声明式写法。

## 十三、在 ai-lab 中练习

在项目目录新建 `pydantic_demo.py`，写入下面的完整示例：

```python
from pydantic import BaseModel, Field, ValidationError


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    price: float = Field(gt=0)
    tags: list[str] = Field(default_factory=list)
    description: str | None = None


item = Item.model_validate({
    "name": "Notebook",
    "price": "12.5",
    "tags": ["study", "python"],
})
print(item.model_dump())
print(item.model_dump_json())

try:
    Item(name="", price=-1)
except ValidationError as exc:
    print(exc.errors())
```

在 PowerShell 中运行：

```powershell
cd 'D:\Dev\dais-work\06-学习笔记\AI大模型应用开发\02-code\ai-lab'
uv run python pydantic_demo.py
```

观察 `"12.5"` 如何被解析为浮点数、缺省字段如何赋值，以及无效商品名称和价格如何产生校验错误。

## 十四、官方资料与关联笔记

- [Pydantic 官方文档](https://docs.pydantic.dev/latest/)
- [Models：定义、解析与校验模型](https://docs.pydantic.dev/latest/concepts/models/)
- [Fields：默认值与字段约束](https://docs.pydantic.dev/latest/concepts/fields/)
- [Validators：字段与模型校验器](https://docs.pydantic.dev/latest/concepts/validators/)
- [Serialization：模型序列化](https://docs.pydantic.dev/latest/concepts/serialization/)
- [Errors：校验错误](https://docs.pydantic.dev/latest/errors/errors/)
- [FastAPI 官方：请求体](https://fastapi.tiangolo.com/zh/tutorial/body/)

- [本地：08-Python 标准类型注解详解](08-Python标准类型注解详解-20261207.md)

---

本文按 Pydantic v2 编写。项目依赖更新后，具体 API 和行为请以 Pydantic 官方文档及本机安装版本为准。
