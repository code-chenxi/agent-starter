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

# ---- 容器泛型：嵌套从外往里读 ----
from collections.abc import Callable
from typing import Optional

def history() -> list[dict[str, str]]:
    """对话历史：字典列表，键值都是字符串。"""
    return [{"role": "user", "content": "你好"}]

def scores() -> dict[str, int]:
    return {"ada": 90, "bob": 85}

def point() -> tuple[int, int]:                # 定长定型
    return (200, 50)

def tags() -> set[str]:
    return {"python", "agent"}

def names() -> tuple[str, ...]:                # 不定长同型
    return ("ada", "bob", "cy")

assert history()[0]["role"] == "user"
assert scores()["ada"] == 90 and point() == (200, 50)
assert "python" in tags() and names()[0] == "ada"
print(history(), scores(), point(), names())

# ---- Callable：注解传进来的函数 ----
def apply_twice(fn: Callable[[int], int], value: int) -> int:
    return fn(fn(value))

assert apply_twice(lambda x: x + 1, 10) == 12
print(apply_twice(lambda x: x + 1, 10))

# ---- Optional：X | None 与老写法等价；调用处先判 None ----
def find_tool_opt(name: str) -> Optional[str]:
    return name if name in {"calculator"} else None

found = find_tool("calculator")
missing = find_tool("unknown")
assert found == "calculator" and missing is None
assert find_tool_opt("calculator") == "calculator"
print(found.upper() if found is not None else "没找到")   # 先判 None 再用

# ---- 注解不强制：存在 __annotations__ 里备查 ----
assert add.__annotations__ == {"a": int, "b": int, "return": int}
print(add.__annotations__)

print("07 跑完")
