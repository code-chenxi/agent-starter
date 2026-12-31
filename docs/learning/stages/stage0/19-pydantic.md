# 阶段0 Python 学习 · 19：Pydantic 基础（清单 0.14）

> 参考来源：Pydantic 官方文档（v2）的模型、字段与校验说明；配套代码：`python-lab/19-pydantic/main.py`（需要装有 pydantic 的环境运行）。本文为原创表述，仅借鉴概念框架，不复制原文。

## 本节目标

- 用 BaseModel 定义数据结构，理解「构造即校验」；
- 用 Field 给字段加约束；
- 掌握 model_validate / model_dump 两个方向的转换；
- 看懂校验错误的结构，能定位是哪个字段出了什么问题。

## BaseModel：注解即规格

```python
from pydantic import BaseModel, Field

class User(BaseModel):
    name: str
    age: int = Field(default=0, ge=0)
    tags: list[str] = []
    note: str | None = None

user = User(name="ada", age="28")   # "28" 自动转 28
print(user.age, type(user.age))     # 28 <class 'int'>
User(name="ada", age="abc")         # ValidationError
User(age=3)                        # ValidationError，缺 name
```

**用类型注解定义结构，构造时自动校验和转换**。能转的转（字符串数字转 int），转不了抛 ValidationError，错误信息结构化：哪个字段、什么问题、输入是什么。

## Field 约束

`Field` 在类型之外加约束，违反同样抛 ValidationError：

- 数值范围：`ge`/`le`（大于等于/小于等于）、`gt`/`lt`（严格大于/小于）；
- 长度：`min_length`/`max_length`，字符串和列表都能用，如 `Field(min_length=1)` 拦空字符串；
- 格式：`pattern` 正则，如手机号、编号格式；
- 其他：`default` 默认值、`description` 说明（会进 API 文档）。

注意 `tags: list[str] = []` 这种可变默认值在普通函数里是坑，在 Pydantic 里没事——它会为每个实例拷贝一份。必填字段没有默认值，传参时必须给；有默认值的可省略。

## 嵌套与列表

```python
class ToolCall(BaseModel):
    tool: str
    args: dict = {}

class AgentRequest(BaseModel):
    text: str
    calls: list[ToolCall] = []
```

字段是另一个 BaseModel 时，传入的字典自动递归校验成对象。模型输出的 JSON 解析成字典后一步完成结构校验，这正是项目校验模型输出的方式。

## 校验与导出

两个方向各有一对方法：

- **进**：`User(name=..., age=...)` 直接构造；已有字典时用 `User.model_validate(data)`（等价于 `User(**data)`，但语义更明确）；拿到的是 JSON 字符串时用 `User.model_validate_json(s)`，解析+校验一步完成。
- **出**：`model_dump()` 转普通字典，`model_dump_json()` 转 JSON 字符串，`model_dump(exclude_none=True)` 去掉 None 字段。存库、发请求、写日志都靠导出。

## 校验错误结构

ValidationError 不是一句话报错，`e.errors()` 返回结构化列表，每个错误是一个字典：

```python
try:
    User(name="ada", age=-1)
except ValidationError as e:
    print(e.errors())
    # [{'type': 'greater_than_equal', 'loc': ('age',),
    #   'msg': 'Input should be greater than or equal to 0', 'input': -1, ...}]
```

关键字段：`loc` 是出错位置（嵌套时是路径元组，如 `('calls', 0, 'tool')`），`msg` 是人话说明，`type` 是错误类别，`input` 是实际传入的值。FastAPI 的 422 响应体就是把这份结构放进 `detail`，排查时先看 loc 定位字段，再看 msg。

## 校验器（进阶预览）

`@field_validator` 自定义单字段校验/清洗，如 strip 后判空；`@model_validator` 跨字段校验。项目第 1 周拦纯空白输入就是这类逻辑。先知道有这层，写到时再展开。

## 和普通类的区别

普通类注解不强制（清单 0.2），BaseModel 构造时真校验。代价是性能开销和严格性：多传未知字段默认忽略，可配置禁止。外部数据入口用 BaseModel，内部可信数据用普通类/dataclass 就够。

## 动手练习

1. 跑 `python-lab/19-pydantic/main.py`，看约束违反时打印出的错误结构；
2. 给示例的 User 加一个 `Field(pattern=...)` 约束或把 age 上限设为 le=150，故意传错看报错；
3. 把一个字典用 model_validate 转成模型，再 model_dump(exclude_none=True) 导回来，对比差异。

## 常见坑

- 以为写了类型注解就有校验——普通类不校验，只有 BaseModel 构造时才真校验；
- 多传了未知字段以为会报错，默认是忽略的，拼错字段名会静默丢失，需要时配置禁止；
- 把 ValidationError 当服务器故障返回 500，它是客户端数据问题，应对应 422；
- 校验失败只打印 str(e) 糊成一团，排查时用 e.errors() 看 loc 和 msg。

## 项目对照

AgentRequest.text 必填非空、ToolCall.tool 可空、args 字典，全部 BaseModel 定义。FastAPI 收到请求 JSON 自动校验成模型对象，失败返回 422+detail，你的路由函数拿到的一定是合法数据。

## 小结

Pydantic 把类型注解变成可执行的规格：构造即校验转换，Field 加约束，model_validate 进、model_dump 出，错误结构化可定位。外部数据入口用它把关，内部可信数据不必。

## 本章自检

1. Pydantic 和普通类注解的根本区别？
2. 嵌套模型传入字典时发生什么？
3. Field 的 ge 约束违反时怎样？
4. model_validate 和直接构造 `User(**data)` 有什么关系？
5. 校验错误里 loc、msg、input 分别是什么？

<details><summary>答案</summary>

1. BaseModel 构造时真校验转换，普通类不强制。
2. 递归校验成子模型对象。
3. 抛 ValidationError，指出字段和约束。
4. 等价，都是从字典构造并校验；model_validate 语义更明确，JSON 字符串用 model_validate_json。
5. loc 出错字段路径，msg 错误说明，input 实际传入的值。

</details>
