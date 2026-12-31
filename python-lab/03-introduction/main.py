# 运行：python python-lab/03-introduction/main.py
"""阶段 0 Python 学习 · 03：3. Python 速览。

对应文档：docs/learning/stages/stage0/03-introduction.md
（Python 官方教程 3.15 中文版第 3 章）
把本章交互式示例改写成可运行脚本，用断言核对每个结果。
"""

from decimal import Decimal
from fractions import Fraction

# ---- 注释：# 开头到行尾；字符串里的 # 不是注释 ----
spam = 1  # 而这是第二条注释
text = "# 这不是注释因为它是在引号之内。"
assert spam == 1 and text.startswith("#")

# ---- 3.1.1 数字：Python 用作计算器 ----
assert 2 + 2 == 4
assert 50 - 5 * 6 == 20
assert (50 - 5 * 6) / 4 == 5.0
assert 8 / 5 == 1.6  # 除法运算总是返回一个浮点数
assert isinstance(2, int) and isinstance(5.0, float)
assert 17 / 3 == 5.666666666666667
assert 17 // 3 == 5  # 向下取整除法运算会丢弃小数部分
assert 17 % 3 == 2  # % 运算返回相除的余数
assert 5 * 3 + 2 == 17  # 向下取整的商 * 除数 + 余数
assert 5**2 == 25 and 2**7 == 128  # ** 计算乘方
width = 20
height = 5 * 9
assert width * height == 900
assert 4 * 3.75 - 1 == 14.0  # 混合类型运算会把整数转换为浮点数
# 交互模式下上次输出的表达式赋给 _；脚本里用普通变量演示同样的计算
tax = 12.5 / 100
price = 100.50
assert price * tax == 12.5625
assert price + price * tax == 113.0625
assert round(price + price * tax, 2) == 113.06
# 其他数字类型：Decimal、Fraction、复数
assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
assert Fraction(1, 3) + Fraction(1, 6) == Fraction(1, 2)
assert (3 + 5j) + (1 - 2j) == 4 + 3j
print("数字 ok:", 17 / 3, 17 // 3, 17 % 3, round(price + price * tax, 2))

# ---- 3.1.2 文本 ----
assert "spam eggs" == 'spam eggs'  # 单引号、双引号结果完全相同
assert '1975' != 1975  # 引号中的数字也是字符串
assert 'doesn\'t' == "doesn't"
assert '"Yes," they said.' == "\"Yes,\" they said."
s = "First line.\nSecond line."  # \n 表示换行符
print(s)
assert r"C:\this\name" == "C:\\this\\name"  # 原始字符串不转义
usage = """\
Usage: thingy [OPTIONS]
     -h                        Display this usage message
     -H hostname               Hostname to connect to
"""
print(usage, end="")
assert 3 * "un" + "ium" == "unununium"  # + 合并、* 重复
assert "Py" "thon" == "Python"  # 相邻字符串字面值自动合并
joined = (
    "Put several strings within parentheses "
    "to have them joined together."
)
assert joined == "Put several strings within parentheses to have them joined together."
prefix = "Py"
assert prefix + "thon" == "Python"  # 合并变量与字面值要用 +
word = "Python"
assert word[0] == "P" and word[5] == "n"  # 索引从 0 开始
assert word[-1] == "n" and word[-2] == "o" and word[-6] == "P"  # 负数从右边计数
assert word[0:2] == "Py" and word[2:5] == "tho"  # 切片含头不含尾
assert word[:2] == "Py" and word[4:] == "on" and word[-2:] == "on"
assert word[:2] + word[2:] == word and word[:4] + word[4:] == word
assert len(word[1:3]) == 2
assert word[4:42] == "on" and word[42:] == ""  # 切片自动处理越界索引
# 字符串不可修改，要生成不同的字符串应新建一个
assert "J" + word[1:] == "Jython"
assert word[:2] + "py" == "Pypy"
assert len("supercalifragilisticexpialidocious") == 34
print("文本 ok:", word, word[:2], word[-2:])

# ---- 3.1.3 列表 ----
squares = [1, 4, 9, 16, 25]
assert squares[0] == 1 and squares[-1] == 25
assert squares[-3:] == [9, 16, 25]  # 切片返回新列表
assert squares + [36, 49, 64, 81, 100] == [1, 4, 9, 16, 25, 36, 49, 64, 81, 100]
cubes = [1, 8, 27, 65, 125]  # 这里有点问题
assert 4**3 == 64  # 4 的立方是 64，不是 65！
cubes[3] = 64  # 列表是 mutable 类型，内容可以改变
cubes.append(216)  # 添加 6 的立方
cubes.append(7**3)  # 和 7 的立方
assert cubes == [1, 8, 27, 64, 125, 216, 343]
# 简单赋值绝不会复制数据：两个变量引用同一个列表
rgb = ["Red", "Green", "Blue"]
rgba = rgb
assert id(rgb) == id(rgba)
rgba.append("Alph")
assert rgb == ["Red", "Green", "Blue", "Alph"]
# 切片返回浅拷贝
correct_rgba = rgba[:]
correct_rgba[-1] = "Alpha"
assert correct_rgba == ["Red", "Green", "Blue", "Alpha"]
assert rgba == ["Red", "Green", "Blue", "Alph"]
# 切片赋值可以改变列表大小，甚至清空整个列表
letters = ["a", "b", "c", "d", "e", "f", "g"]
letters[2:5] = ["C", "D", "E"]
assert letters == ["a", "b", "C", "D", "E", "f", "g"]
letters[2:5] = []
assert letters == ["a", "b", "f", "g"]
letters[:] = []
assert letters == []
letters = ["a", "b", "c", "d"]
assert len(letters) == 4
# 嵌套列表
a = ["a", "b", "c"]
n = [1, 2, 3]
x = [a, n]
assert x == [["a", "b", "c"], [1, 2, 3]]
assert x[0] == ["a", "b", "c"] and x[0][1] == "b"
print("列表 ok:", cubes, correct_rgba)

# ---- 3.2 走向编程的第一步：斐波那契数列 ----
fib = []
a, b = 0, 1  # 多重赋值
while a < 10:
    fib.append(a)
    a, b = b, a + b  # 右边先全部求值，再同时赋值
assert fib == [0, 1, 1, 2, 3, 5, 8]
print(*fib, sep="\n")
i = 256 * 256
print("The value of i is", i)
assert i == 65536
fib1000 = []
a, b = 0, 1
while a < 1000:
    print(a, end=",")  # end 取消输出后面的换行
    fib1000.append(a)
    a, b = b, a + b
print()
assert fib1000 == [0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987]

print("03-introduction 跑完")
