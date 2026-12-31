# 运行：python python-lab/10-exceptions/main.py
# 阶段0 Python 学习 · 10：异常处理（清单 0.5）
# 内容：else/finally 时机 / 异常层级 / raise from 异常链 / 上下文抑制
from contextlib import suppress


# ---- 自定义异常层级：基类 + 子类 + 结构化字段 ----
class ToolError(Exception):
    """工具层错误基类。"""


class ToolInputError(ToolError):
    def __init__(self, field, message):
        super().__init__(f"{field}: {message}")
        self.field = field


class ToolTimeoutError(ToolError):
    pass


def calculator(expr):
    if not expr.strip():
        raise ToolInputError("expr", "表达式不能为空")
    try:
        return eval(expr)  # 示例简化，真实项目用安全求值
    except ZeroDivisionError as e:
        # 翻译成业务异常，from e 保留根因（异常链）
        raise ToolError("除数不能为零") from e


# ---- else / finally 时机 ----
events = []
for expr in ["1+2", "", "1/0"]:
    try:
        result = calculator(expr)
    except ToolInputError as e:
        events.append(f"输入错误[{e.field}]: {e}")
        print("输入错误：", e)
    except ToolError as e:
        events.append(f"工具错误: {e}（根因 {type(e.__cause__).__name__}）")
        print("工具错误：", e, "| 根因:", repr(e.__cause__))
    else:
        events.append(f"成功: {expr} = {result}")  # 没抛异常才跑
        print(expr, "=", result)
    finally:
        events.append("---")  # 无论如何都跑
        print("---")

assert events[0].startswith("成功") and events[1] == "---"  # 成功走 else
assert "输入错误[expr]" in events[2] and events[3] == "---"
assert "ZeroDivisionError" in events[4] and events[5] == "---"

# 接基类能接住子类
try:
    raise ToolTimeoutError("模型超时")
except ToolError as e:
    print("基类接住子类:", e)
else:
    raise AssertionError("不该走到 else")


# ---- 异常链：raise from / from None ----
def parse_age(text):
    try:
        return int(text)
    except ValueError as e:
        raise ToolInputError("age", "不是数字") from e


try:
    parse_age("abc")
except ToolInputError as e:
    assert isinstance(e.__cause__, ValueError)  # 显式链
    print("异常链根因:", e.__cause__)


def parse_age_quiet(text):
    try:
        return int(text)
    except ValueError:
        raise ToolInputError("age", "不是数字") from None  # 抑制上下文


try:
    parse_age_quiet("abc")
except ToolInputError as e:
    assert e.__cause__ is None and e.__suppress_context__
    print("上下文已抑制，只显示:", e)


# ---- suppress：明确忽略指定异常（下一章细讲）----
with suppress(FileNotFoundError):
    open("不存在的文件.txt", encoding="utf-8")
print("suppress 忽略了 FileNotFoundError")

# 裸 raise：记录后原样重抛
try:
    try:
        int("abc")
    except ValueError:
        print("记录日志后重抛")
        raise
except ValueError as e:
    print("外层接到原异常:", e)

print("10 跑完")
