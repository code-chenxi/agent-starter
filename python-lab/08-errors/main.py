# 运行：python python-lab/08-errors/main.py
"""阶段 0 Python 学习 · 08：8. 错误和异常（官方教程第 8 章配套代码）。

配套文档：docs/learning/stages/stage0/08-errors.md
覆盖：语法错误与异常的区别、try/except/else/finally、raise、异常链、
用户自定义异常、with 预定义清理、ExceptionGroup/except*、add_note()。
纯标准库，带断言自检（需要 Python 3.11+ 的 ExceptionGroup 与 add_note）。
"""

import io
import tempfile
from pathlib import Path


def parse_int(text):
    """把文本转整数；失败时返回 None（演示 except ValueError）。"""
    try:
        return int(text)
    except ValueError:
        return None


# ---- 8.1 语法错误 / 8.2 异常 ----
# 语法错误在解析阶段就被发现；可用 compile() 演示而不真的写错代码：
try:
    compile("while True print('Hello world')", "<stdin>", "exec")
except SyntaxError as err:
    print("语法错误示例：", err.msg)
else:
    raise AssertionError("缺少冒号应触发 SyntaxError")

# 执行时检测到的错误称为异常
for expr, exc_type in [
    (lambda: 10 * (1 / 0), ZeroDivisionError),
    (lambda: "2" + 2, TypeError),
]:
    try:
        expr()
    except exc_type as err:
        print(f"异常示例 {exc_type.__name__}：", err)
    else:
        raise AssertionError(f"应触发 {exc_type.__name__}")

# ---- 8.3 异常的处理 ----
assert parse_int("42") == 42
assert parse_int("abc") is None  # Oops! That was no valid number.


# except 子句的类匹配其本身或派生类的实例；顺序颠倒结果不同
class B(Exception):
    pass


class C(B):
    pass


class D(C):
    pass


matched = []
for cls in [B, C, D]:
    try:
        raise cls()
    except D:
        matched.append("D")
    except C:
        matched.append("C")
    except B:
        matched.append("B")
assert matched == ["B", "C", "D"]

# except ... as inst：异常参数保存在 .args 中
try:
    raise Exception("spam", "eggs")
except Exception as inst:
    assert type(inst) is Exception
    assert inst.args == ("spam", "eggs")
    ex, ey = inst.args  # 解包 args
    assert (ex, ey) == ("spam", "eggs")
    print("异常参数：", inst.args)

# 一个 except 子句可以指定多个异常（元组形式）
def safe_divide_text(text):
    """把文本转数再取倒数；多种失败统一返回 None。"""
    try:
        return 1 / int(text)
    except (ValueError, ZeroDivisionError):
        return None


assert safe_divide_text("4") == 0.25
assert safe_divide_text("0") is None and safe_divide_text("x") is None


# try/except/else：else 只在 try 子句没有引发异常时执行
def count_lines(path):
    """统计文件行数；打不开时返回 None。"""
    try:
        f = open(path, encoding="utf-8")
    except OSError:
        return None
    else:
        try:
            return len(f.readlines())
        finally:
            f.close()


with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "myfile.txt"
    p.write_text("one\ntwo\nthree\n", encoding="utf-8")
    assert count_lines(p) == 3
    assert count_lines(Path(tmp) / "不存在.txt") is None

# 处理器也会处理 try 子句中调用的函数里发生的异常
def this_fails():
    """必然触发 ZeroDivisionError（演示用）。"""
    return 1 / 0


try:
    this_fails()
except ZeroDivisionError as err:
    assert str(err) == "division by zero"
    print("Handling run-time error:", err)

# ---- 8.4 触发异常 ----
try:
    raise NameError("HiThere")
except NameError as err:
    assert str(err) == "HiThere"

# 只判断是否触发、不处理时，用裸 raise 重新触发
reraised = False
try:
    try:
        raise NameError("HiThere")
    except NameError:
        print("An exception flew by!")
        raise
except NameError:
    reraised = True
assert reraised

# ---- 8.5 异常链 ----
def load_database():
    """打开不存在的数据库文件，把 OSError 转换成 RuntimeError（raise ... from）。"""
    try:
        open("database.sqlite", encoding="utf-8")
    except OSError as exc:
        raise RuntimeError("Failed to open database") from exc


try:
    load_database()
except RuntimeError as err:
    assert isinstance(err.__cause__, FileNotFoundError)  # 直接原因
    print("异常链：", err, "| cause:", type(err.__cause__).__name__)

# from None 禁用自动异常链
try:
    try:
        open("database.sqlite", encoding="utf-8")
    except OSError:
        raise RuntimeError("unable to handle error") from None
except RuntimeError as err:
    assert err.__cause__ is None and err.__suppress_context__

# ---- 8.6 用户自定义异常 ----
class InputError(Exception):
    """用户输入不合法时触发（自定义异常，命名以 Error 结尾）。"""

    def __init__(self, expression, message):
        super().__init__(message)
        self.expression = expression
        self.message = message


try:
    raise InputError("x + y", "表达式不合法")
except InputError as err:
    assert err.expression == "x + y" and err.message == "表达式不合法"
    print("自定义异常：", err.expression, err.message)

# ---- 8.7 定义清理操作：finally 无论如何都会执行 ----
def divide(x, y):
    """演示 try/except/else/finally 的执行路径，返回 (结果或 None, finally 是否执行)。"""
    finally_ran = False
    try:
        result = x / y
    except ZeroDivisionError:
        print("division by zero!")
        result = None
    else:
        print("result is", result)
    finally:
        finally_ran = True
        print("executing finally clause")
    return result, finally_ran


assert divide(2, 1) == (2.0, True)
assert divide(2, 0) == (None, True)
try:
    divide("2", "1")  # TypeError 不被 except 处理，finally 后重新触发
except TypeError:
    pass
else:
    raise AssertionError("字符串相除应触发 TypeError")

# ---- 8.8 预定义的清理操作：with ----
buf = io.StringIO("line1\nline2\n")
with buf as f:
    assert [line.strip() for line in f] == ["line1", "line2"]
assert buf.closed  # with 语句执行完毕后自动关闭

# ---- 8.9 引发和处理多个不相关的异常：ExceptionGroup / except* ----
def raise_group():
    """打包多个不相关的异常一起引发。"""
    excs = [OSError("error 1"), SystemError("error 2")]
    raise ExceptionGroup("there were problems", excs)


try:
    raise_group()
except Exception as e:  # ExceptionGroup 本身也是异常，可被捕获
    assert isinstance(e, ExceptionGroup)
    assert len(e.exceptions) == 2
    print(f"caught {type(e)}: {e}")

caught_kinds = []
try:
    raise ExceptionGroup(
        "group1",
        [OSError(1), SystemError(2), ExceptionGroup("group2", [OSError(3), RecursionError(4)])],
    )
except* OSError:
    caught_kinds.append("OSError")
except* SystemError:
    caught_kinds.append("SystemError")
except* RecursionError:
    caught_kinds.append("RecursionError")
assert caught_kinds == ["OSError", "SystemError", "RecursionError"]
print("except* 分别处理：", caught_kinds)

# ---- 8.10 用注释细化异常情况：add_note() ----
try:
    raise TypeError("bad type")
except Exception as e:
    e.add_note("Add some information")
    e.add_note("Add some more information")
    assert e.__notes__ == ["Add some information", "Add some more information"]
    print("异常注释：", e.__notes__)

print("全部断言通过：08-errors")
