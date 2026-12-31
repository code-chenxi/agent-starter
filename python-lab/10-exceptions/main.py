# 运行：python python-lab/10-exceptions/main.py
# 阶段0 Python 学习 · 10：异常处理（清单 0.5）
class ToolError(Exception):
    pass


def calculator(expr):
    if not expr.strip():
        raise ToolError("表达式不能为空")
    return eval(expr)  # 示例简化，真实项目用安全求值


for expr in ["1+2", "", "1/0"]:
    try:
        print(expr, calculator(expr))
    except ToolError as e:
        print("工具错误：", e)
    except ZeroDivisionError:
        print("除数不能为零")
    finally:
        print("---")

try:
    int("abc")
except ValueError as e:
    print("ValueError:", e)
print("10 跑完")
