# 运行：python python-lab/04-controlflow/main.py
"""阶段 0 Python 学习 · 04：4. 更多控制流工具。

对应文档：docs/learning/stages/stage0/04-controlflow.md
（Python 官方教程 3.15 中文版第 4 章）
把本章示例改写成可运行脚本（input 改为预置值），用断言核对结果。
"""

import io
from enum import Enum

# ---- 4.1 if 语句 ----
def describe(x):
    if x < 0:
        x = 0
        return "Negative changed to zero"
    elif x == 0:
        return "Zero"
    elif x == 1:
        return "Single"
    else:
        return "More"


assert describe(-5) == "Negative changed to zero"
assert describe(0) == "Zero"
assert describe(1) == "Single"
assert describe(42) == "More"
print("if:", describe(42))

# ---- 4.2 for 语句：在任意序列的元素上迭代 ----
words = ["cat", "window", "defenestrate"]
lengths = [(w, len(w)) for w in words]
for w in words:
    print(w, len(w))
assert lengths == [("cat", 3), ("window", 6), ("defenestrate", 12)]

# 迭代多项集时不要直接修改它：迭代副本，或创建新多项集
users = {"Hans": "active", "Éléonore": "inactive", "景太郎": "active"}
for user, status in users.copy().items():  # 策略：迭代一个副本
    if status == "inactive":
        del users[user]
assert users == {"Hans": "active", "景太郎": "active"}
active_users = {}
for user, status in users.items():  # 策略：创建一个新多项集
    if status == "active":
        active_users[user] = status
assert active_users == users

# ---- 4.3 range() 函数 ----
assert list(range(5)) == [0, 1, 2, 3, 4]  # 不包括给定的终止值
assert list(range(5, 10)) == [5, 6, 7, 8, 9]
assert list(range(0, 10, 3)) == [0, 3, 6, 9]
assert list(range(-10, -100, -30)) == [-10, -40, -70]  # 负数步长
a = ["Mary", "had", "a", "little", "lamb"]
by_index = [(i, a[i]) for i in range(len(a))]
assert by_index == list(enumerate(a))  # enumerate() 更方便
assert repr(range(10)) == "range(0, 10)"
assert sum(range(4)) == 6  # 0 + 1 + 2 + 3，range 是 iterable
print("range:", list(range(0, 10, 3)), sum(range(4)))

# ---- 4.4 break 和 continue 语句 ----
equals = []
for n in range(2, 10):
    for x in range(2, n):
        if n % x == 0:
            equals.append(f"{n} equals {x} * {n // x}")
            break  # 跳出最近的一层循环
assert equals == ["4 equals 2 * 2", "6 equals 2 * 3",
                  "8 equals 2 * 4", "9 equals 3 * 3"]
found = []
for num in range(2, 10):
    if num % 2 == 0:
        found.append(f"Found an even number {num}")
        continue  # 继续执行循环的下一次迭代
    found.append(f"Found an odd number {num}")
assert found[0] == "Found an even number 2"
assert found[1] == "Found an odd number 3"
assert len(found) == 8
print("\n".join(found))

# ---- 4.5 循环的 else 子句：未执行 break 时执行 ----
results = []
for n in range(2, 10):
    for x in range(2, n):
        if n % x == 0:
            results.append(f"{n} equals {x} * {n // x}")
            break
    else:
        # 循环到底未找到一个因数
        results.append(f"{n} is a prime number")
assert results == [
    "2 is a prime number", "3 is a prime number", "4 equals 2 * 2",
    "5 is a prime number", "6 equals 2 * 3", "7 is a prime number",
    "8 equals 2 * 4", "9 equals 3 * 3",
]
print("\n".join(results))

# ---- 4.6 pass 语句：不执行任何动作，占位符 ----
class MyEmptyClass:
    pass


def initlog(*args):
    pass  # 记得实现这个！


assert MyEmptyClass() is not None
assert initlog(1, 2) is None

# ---- 4.7 match 语句 ----
def http_error(status):
    match status:
        case 400:
            return "Bad request"
        case 404:
            return "Not found"
        case 418:
            return "I'm a teapot"
        case _:  # 通配符必定会匹配成功
            return "Something's wrong with the internet"


assert http_error(400) == "Bad request"
assert http_error(404) == "Not found"
assert http_error(418) == "I'm a teapot"
assert http_error(500) == "Something's wrong with the internet"


def http_error_or(status):
    match status:
        case 401 | 403 | 404:  # 用 | 组合多个字面值
            return "Not allowed"
        case _:
            return "allowed"


assert http_error_or(403) == "Not allowed"
assert http_error_or(200) == "allowed"


def describe_point(point):
    # point 是一个 (x, y) 元组；形如解包赋值的模式可被用于绑定变量
    match point:
        case (0, 0):
            return "Origin"
        case (0, y):
            return f"Y={y}"
        case (x, 0):
            return f"X={x}"
        case (x, y):
            return f"X={x}, Y={y}"
        case _:
            raise ValueError("Not a point")


assert describe_point((0, 0)) == "Origin"
assert describe_point((0, 5)) == "Y=5"
assert describe_point((3, 0)) == "X=3"
assert describe_point((3, 5)) == "X=3, Y=5"


class Point:
    __match_args__ = ("x", "y")  # 为属性指定位置，模式里可用位置参数

    def __init__(self, x, y):
        self.x = x
        self.y = y


def where_is(point):
    match point:
        case Point(x=0, y=0):
            return "Origin"
        case Point(x=0, y=y):
            return f"Y={y}"
        case Point(x=x, y=0):
            return f"X={x}"
        case Point():
            return "Somewhere else"
        case _:
            return "Not a point"


assert where_is(Point(0, 0)) == "Origin"
assert where_is(Point(0, 2)) == "Y=2"
assert where_is(Point(2, 0)) == "X=2"
assert where_is(Point(2, 2)) == "Somewhere else"
assert where_is("nope") == "Not a point"


def describe_points(points):
    match points:  # 模式可以任意嵌套
        case []:
            return "No points"
        case [Point(0, 0)]:
            return "The origin"
        case [Point(x, y)]:
            return f"Single point {x}, {y}"
        case [Point(0, y1), Point(0, y2)]:
            return f"Two on the Y axis at {y1}, {y2}"
        case _:
            return "Something else"


assert describe_points([]) == "No points"
assert describe_points([Point(0, 0)]) == "The origin"
assert describe_points([Point(1, 2)]) == "Single point 1, 2"
assert describe_points([Point(0, 1), Point(0, 3)]) == "Two on the Y axis at 1, 3"


def diagonal(point):
    match point:
        case Point(x, y) if x == y:  # 守卫子句：先捕获，再求值
            return f"Y=X at {x}"
        case Point(x, y):
            return "Not on the diagonal"


assert diagonal(Point(2, 2)) == "Y=X at 2"
assert diagonal(Point(2, 3)) == "Not on the diagonal"

# 序列模式支持扩展解包；映射模式从字典中捕获值
match [1, 2, 3, 4]:
    case [x, y, *rest]:
        assert (x, y, rest) == (1, 2, [3, 4])
match {"bandwidth": 100, "latency": 5, "extra": True}:
    case {"bandwidth": b, "latency": latency}:
        assert (b, latency) == (100, 5)  # 额外的键会被忽略


class Color(Enum):
    RED = "red"
    GREEN = "green"
    BLUE = "blue"


def describe_color(color):
    match color:  # 具名常量必须是带点号的名称
        case Color.RED:
            return "I see red!"
        case Color.GREEN:
            return "Grass is green"
        case Color.BLUE:
            return "I'm feeling the blues :("


assert describe_color(Color("red")) == "I see red!"
assert describe_color(Color.BLUE) == "I'm feeling the blues :("
print("match:", http_error(418), describe_point((3, 5)), where_is(Point(0, 2)))

# ---- 4.8 定义函数 ----
def fib(n):  # 打印小于 n 的斐波那契数列
    """Print a Fibonacci series less than n."""
    a, b = 0, 1
    while a < n:
        print(a, end=" ")
        a, b = b, a + b
    print()


fib(2000)
f = fib  # 其他名称也可以指向同一个函数对象
f(100)
assert fib(0) is None  # 没有 return 的函数返回 None
print(fib(0))


def fib2(n):  # 返回斐波那契数组直到 n
    """Return a list containing the Fibonacci series up to n."""
    result = []
    a, b = 0, 1
    while a < n:
        result.append(a)  # 列表对象 result 的方法
        a, b = b, a + b
    return result


f100 = fib2(100)  # 调用它
assert f100 == [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89]
print(f100)

# ---- 4.9.1 默认值参数 ----
def ask_ok(replies, retries=4, reminder="Please try again!"):
    # 原例用 input(prompt) 读回复；这里传入预置回复列表，逻辑不变
    for reply in replies:
        if reply in {"y", "ye", "yes"}:  # in 确认序列中是否包含某个值
            return True
        if reply in {"n", "no", "nop", "nope"}:
            return False
        retries = retries - 1
        if retries < 0:
            raise ValueError("invalid user response")
        print(reminder)
    raise ValueError("invalid user response")


assert ask_ok(["yes"]) is True
assert ask_ok(["no"], 2) is False
assert ask_ok(["maybe", "ye"], 2, "Come on, only yes or no!") is True

i = 5


def f_default(arg=i):  # 默认值在定义作用域里的函数定义中求值
    return arg


i = 6
assert f_default() == 5


def f_shared(a, L=[]):  # 重要警告：默认值只计算一次，可变默认值会被共享
    L.append(a)
    return L


assert f_shared(1) == [1]
assert f_shared(2) == [1, 2]
assert f_shared(3) == [1, 2, 3]


def f_fresh(a, L=None):  # 不想共享默认值时这样写
    if L is None:
        L = []
    L.append(a)
    return L


assert f_fresh(1) == [1]
assert f_fresh(2) == [2]

# ---- 4.9.2 关键字参数 ----
def parrot(voltage, state="a stiff", action="voom", type="Norwegian Blue"):
    print("-- This parrot wouldn't", action, end=" ")
    print("if you put", voltage, "volts through it.")
    print("-- Lovely plumage, the", type)
    print("-- It's", state, "!")


parrot(1000)  # 1 个位置参数
parrot(voltage=1000)  # 1 个关键字参数
parrot(voltage=1000000, action="VOOOOOM")  # 2 个关键字参数
parrot(action="VOOOOOM", voltage=1000000)  # 关键字参数顺序并不重要
parrot("a million", "bereft of life", "jump")  # 3 个位置参数
parrot("a thousand", state="pushing up the daisies")  # 1 个位置 + 1 个关键字


def function(a):
    pass


try:
    function(0, a=0)  # 不能对同一个参数多次赋值
except TypeError as e:
    print("TypeError:", e)
else:
    raise AssertionError("function(0, a=0) 应抛出 TypeError")


def cheeseshop(kind, *arguments, **keywords):
    lines = [f"-- Do you have any {kind} ?",
             f"-- I'm sorry, we're all out of {kind}"]
    lines.extend(arguments)
    lines.append("-" * 40)
    for kw in keywords:  # 顺序与调用函数时的顺序一致
        lines.append(f"{kw} : {keywords[kw]}")
    return lines


shop_lines = cheeseshop(
    "Limburger", "It's very runny, sir.",
    "It's really very, VERY runny, sir.",
    shopkeeper="Michael Palin",
    client="John Cleese",
    sketch="Cheese Shop Sketch",
)
print("\n".join(shop_lines))
assert shop_lines[-3:] == [
    "shopkeeper : Michael Palin",
    "client : John Cleese",
    "sketch : Cheese Shop Sketch",
]

# ---- 4.9.3 特殊参数：/ 之前仅限位置，* 之后仅限关键字 ----
def standard_arg(arg):
    return arg


def pos_only_arg(arg, /):
    return arg


def kwd_only_arg(*, arg):
    return arg


def combined_example(pos_only, /, standard, *, kwd_only):
    return pos_only, standard, kwd_only


assert standard_arg(2) == 2 and standard_arg(arg=2) == 2
assert pos_only_arg(1) == 1
assert kwd_only_arg(arg=3) == 3
assert combined_example(1, 2, kwd_only=3) == (1, 2, 3)
assert combined_example(1, standard=2, kwd_only=3) == (1, 2, 3)
for bad_call in (
    lambda: pos_only_arg(arg=1),
    lambda: kwd_only_arg(3),
    lambda: combined_example(1, 2, 3),
    lambda: combined_example(pos_only=1, standard=2, kwd_only=3),
):
    try:
        bad_call()
    except TypeError:
        pass
    else:
        raise AssertionError("该调用应抛出 TypeError")


def foo(name, /, **kwds):  # 加上 / 后，'name' 也可以作为关键字参数的键
    return "name" in kwds


assert foo(1, **{"name": 2}) is True

# ---- 4.9.4 任意实参列表 ----
def write_multiple_items(file, separator, *args):
    file.write(separator.join(args))


buf = io.StringIO()
write_multiple_items(buf, "/", "earth", "mars", "venus")
assert buf.getvalue() == "earth/mars/venus"


def concat(*args, sep="/"):  # *args 后的形参只能是仅限关键字参数
    return sep.join(args)


assert concat("earth", "mars", "venus") == "earth/mars/venus"
assert concat("earth", "mars", "venus", sep=".") == "earth.mars.venus"

# ---- 4.9.5 解包实参列表 ----
assert list(range(3, 6)) == [3, 4, 5]  # 附带两个参数的正常调用
args = [3, 6]
assert list(range(*args)) == [3, 4, 5]  # 用 * 把实参从列表解包


def parrot2(voltage, state="a stiff", action="voom"):
    print("-- This parrot wouldn't", action, end=" ")
    print("if you put", voltage, "volts through it.", end=" ")
    print("E's", state, "!")


d = {"voltage": "four million", "state": "bleedin' demised", "action": "VOOM"}
parrot2(**d)  # 字典可以用 ** 操作符传递关键字参数

# ---- 4.9.6 Lambda 表达式 ----
def make_incrementor(n):
    return lambda x: x + n  # lambda 可以引用包含作用域中的变量


increment = make_incrementor(42)
assert increment(0) == 42
assert increment(1) == 43
pairs = [(1, "one"), (2, "two"), (3, "three"), (4, "four")]
pairs.sort(key=lambda pair: pair[1])  # 传入小函数作为参数
assert pairs == [(4, "four"), (1, "one"), (3, "three"), (2, "two")]
print("lambda:", increment(1), pairs)

# ---- 4.9.7 文档字符串 ----
def my_function():
    """Do nothing, but document it.

    No, really, it doesn't do anything:

        >>> my_function()
        >>>
    """
    pass


print(my_function.__doc__)
assert my_function.__doc__.startswith("Do nothing, but document it.")

# ---- 4.9.8 函数注解 ----
def annotated(ham: str, eggs: str = "eggs") -> str:
    print("Annotations:", annotated.__annotations__)
    print("Arguments:", ham, eggs)
    return ham + " and " + eggs


assert annotated("spam") == "spam and eggs"
assert annotated.__annotations__ == {"ham": str, "eggs": str, "return": str}

# ---- 4.10 小插曲：编码风格（PEP 8）----
# 缩进用 4 个空格；一行不超过 79 个字符；运算符前后、逗号后加空格；
# 类名 UpperCamelCase，函数名 lowercase_with_underscores；使用文档字符串。
assert 1 + 2 == 3

print("04-controlflow 跑完")
