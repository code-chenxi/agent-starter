# 运行：python python-lab/19-pydantic/main.py
# 阶段0 Python 学习 · 19：Pydantic 基础（清单 0.14）
from pydantic import BaseModel, Field, ValidationError


class User(BaseModel):
    name: str = Field(min_length=1)              # 非空
    age: int = Field(default=0, ge=0, le=150)    # 范围约束
    tags: list[str] = []
    note: str | None = None


# 构造即校验转换："28" 自动转 int
user = User(name="ada", age="28")
print(user, "| age 类型:", type(user.age).__name__)

# Field 约束违反：错误结构化，看 loc/msg/type/input
for bad in [{"name": "ada", "age": -1}, {"name": "", "age": 3}, {"age": 3}]:
    try:
        User(**bad)
    except ValidationError as e:
        err = e.errors()[0]
        print("校验失败 loc:", err["loc"], "| type:", err["type"], "| msg:", err["msg"], "| input:", err["input"])


# 嵌套模型：传入的字典自动递归校验成子对象
class ToolCall(BaseModel):
    tool: str
    args: dict = {}


class AgentRequest(BaseModel):
    text: str = Field(min_length=1)
    calls: list[ToolCall] = []


# model_validate 从字典进（模型输出的 JSON 解析后就走这条）
req = AgentRequest.model_validate({"text": "查天气", "calls": [{"tool": "weather", "args": {"city": "上海"}}]})
print("嵌套校验:", req, "| calls[0] 类型:", type(req.calls[0]).__name__)

# model_validate_json：JSON 字符串解析+校验一步完成
req2 = AgentRequest.model_validate_json('{"text": "你好"}')
print("JSON 直进:", req2)

# 导出：model_dump 转字典，exclude_none 去掉 None，model_dump_json 转 JSON 字符串
print("model_dump:", user.model_dump())
print("exclude_none:", user.model_dump(exclude_none=True))
print("model_dump_json:", user.model_dump_json())
print("19 跑完")
