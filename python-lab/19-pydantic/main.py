# 运行：python python-lab/19-pydantic/main.py
# 阶段0 Python 学习 · 19：Pydantic 基础（清单 0.14）
try:
    from pydantic import BaseModel, Field, ValidationError

    class User(BaseModel):
        name: str
        age: int = Field(default=0, ge=0)
        tags: list[str] = []

    user = User(name="ada", age="28")  # 字符串自动转 int
    print(user, user.model_dump())
    try:
        User(name="ada", age=-1)
    except ValidationError as e:
        print("校验失败:", e.errors()[0]["msg"])
except ImportError:
    print("当前环境未装 pydantic：pip install pydantic 后重跑")
    print("等价思路：字段类型+必填+范围校验，失败抛结构化错误")
print("19 跑完")
