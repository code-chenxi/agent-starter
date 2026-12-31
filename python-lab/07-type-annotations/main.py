# 运行：python python-lab/07-type-annotations/main.py
"""阶段0 Python 学习 · 07：类型注解（清单 0.2；书中未覆盖，为 FastAPI/Pydantic 打底）。

配套文档：docs/learning/stages/stage0/07-type-annotations.md
"""

# 格式：参数名: 类型，-> 返回类型。注解运行时默认不强制，
# 写给人、编辑器、FastAPI/Pydantic 看。


def calculator(expr: str) -> str:
    return f"计算: {expr}"


def add(a: int, b: int) -> int:
    return a + b


def find_tool(name: str) -> str | None:
    """str | None：字符串或 None。项目 ToolCall.tool 就是这么写的。"""
    tools = {"calculator", "make_todo"}
    return name if name in tools else None


def list_tools() -> list[str]:
    return ["calculator", "make_todo"]


def tool_args() -> dict[str, str]:
    return {"expr": "12*8+5"}


def greet(name: str) -> None:
    """-> None 表示没有返回值（只有副作用，如打印）。"""
    print(f"hi {name}")


print(calculator("12*8+5"), add(2, 3))
print(find_tool("calculator"), find_tool("unknown"))
print(list_tools(), tool_args())
greet("小明")

# 注解不强制：传错类型照常运行，编辑器会标黄
print(calculator(123))          # 先预测：报错还是照常输出？
print(add("a", "b"))           # 注解 int，传 str 也能跑，结果是拼接

# 变量也能注解
count: int = 0
reply: str | None = None
print(count, reply)

# 真正强制校验的是框架：FastAPI/Pydantic 读注解校验请求，
# 类型不对、缺字段直接 422。项目 AgentRequest / ToolCall 就是例子。

print("07 跑完")
