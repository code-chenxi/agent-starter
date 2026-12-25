# 阶段 0-19：Pydantic 基础（清单 0.14）

02-复习版。01-学习版见 `../详细版/19-pydantic.md`。配套代码：`examples/stage0/19_pydantic.py`（未装 pydantic 时提示安装并演示等价校验）。

- **BaseModel 用类型注解定义数据结构并自动校验**：字段类型、必填、默认值一次写清。
- 定义：`class User(BaseModel): name: str; age: int = 0`；构造 `User(name="ada", age=28)`，类型不对抛 ValidationError。
- 能自动转换的会转：`"28"` 给 int 字段变 28；转不了的报错，错误信息结构化列出哪个字段什么问题。
- `Field(default=..., ge=0, max_length=...)` 加约束：范围、长度、正则、说明。
- 嵌套模型：字段类型是另一个 BaseModel，字典自动递归校验。
- 导出：`model_dump()` 转字典，`model_dump_json()` 转 JSON 字符串。
- 可选字段：`str | None = None`；列表字段 `list[str] = []`（Pydantic 处理了可变默认值共享问题）。
- 项目对照：AgentRequest、ToolCall 都是 BaseModel，FastAPI 靠它把请求 JSON 校验成对象，失败自动 422。

## 自测题

1. age 传 "28" 会怎样？传 "abc" 呢？
2. model_dump 和 model_dump_json 区别？
3. 校验失败在 FastAPI 里变成什么？

<details><summary>答案</summary>

1. 转成整数 28；abc 抛 ValidationError。
2. 前者字典，后者 JSON 字符串。
3. 自动 422+detail 错误信息。

</details>
