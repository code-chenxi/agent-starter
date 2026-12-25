# 阶段 0-19 01-学习版：Pydantic 基础（清单 0.14）

02-复习版见 `../提炼版/19-pydantic.md`。配套代码：`examples/stage0/19_pydantic.py`。讲解均为自写。注：晨曦虚拟机未装 pydantic，示例代码做了降级演示；你本地项目环境里有，直接跑真校验。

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

**用类型注解定义结构，构造时自动校验和转换**。能转的转（字符串数字转 int），转不了抛 ValidationError，错误信息结构化：哪个字段、什么问题、输入是什么。`Field` 加约束：ge/le 范围、min_length/max_length、pattern 正则、description 说明（会进 API 文档）。

## 嵌套与列表

```python
class ToolCall(BaseModel):
    tool: str
    args: dict = {}

class AgentRequest(BaseModel):
    text: str
    calls: list[ToolCall] = []
```

字段是另一个 BaseModel 时，传入的字典自动递归校验成对象。模型输出的 JSON 解析成字典后 `AgentRequest(**data)` 一步完成结构校验，这正是项目校验模型输出的方式。

## 导出

`model_dump()` 转普通字典，`model_dump_json()` 转 JSON 字符串，`model_dump(exclude_none=True)` 去掉 None 字段。存库、发请求、写日志都靠导出。

## 校验器（进阶预览）

`@field_validator` 自定义单字段校验/清洗，如 strip 后判空；`@model_validator` 跨字段校验。项目第 1 周拦纯空白输入就是这类逻辑。先知道有这层，写到时再展开。

## 和普通类的区别

普通类注解不强制（清单 0.2），BaseModel 构造时真校验。代价是性能开销和严格性：多传未知字段默认忽略，可配置禁止。外部数据入口用 BaseModel，内部可信数据用普通类/dataclass 就够。

## 项目对照

AgentRequest.text 必填非空、ToolCall.tool 可空、args 字典，全部 BaseModel 定义。FastAPI 收到请求 JSON 自动校验成模型对象，失败返回 422+detail，你的路由函数拿到的一定是合法数据。

## 本章自检

1. Pydantic 和普通类注解的根本区别？
2. 嵌套模型传入字典时发生什么？
3. Field 的 ge 约束违反时怎样？

<details><summary>答案</summary>

1. BaseModel 构造时真校验转换，普通类不强制。
2. 递归校验成子模型对象。
3. 抛 ValidationError，指出字段和约束。

</details>
