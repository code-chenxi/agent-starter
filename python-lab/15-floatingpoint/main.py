# 运行：python python-lab/15-floatingpoint/main.py
"""阶段 0 Python 学习 · 15：浮点算术：问题和限制（官方教程第 15 章）。

配套文档：docs/learning/stages/stage0/15-floatingpoint.md
复现本章关键例子：0.1 的表示性错误、格式化显示、math.isclose 比较、
decimal/fractions 精确运算、as_integer_ratio/hex、sum/math.fsum 求和。
"""

import math
from decimal import Decimal
from fractions import Fraction

# 0.1 无法精确表示：显示是舍入后的最短表示，实际存储值略大于 1/10
assert repr(0.1) == "0.1"
assert format(0.1, ".17f") == "0.10000000000000001"
assert Decimal.from_float(0.1) == Decimal(
    "0.1000000000000000055511151231257827021181583404541015625"
)
print("0.1 实际存储值:", Decimal.from_float(0.1))

# 三个 0.1 相加不等于 0.3，预先 round 也没用；用 isclose 做不精确比较
assert 0.1 + 0.1 + 0.1 != 0.3
assert round(0.1, 1) + round(0.1, 1) + round(0.1, 1) != round(0.3, 1)
assert math.isclose(0.1 + 0.1 + 0.1, 0.3)
assert round(math.pi, ndigits=2) == round(22 / 7, ndigits=2)
print("0.1+0.1+0.1 =", 0.1 + 0.1 + 0.1, "!= 0.3，但 isclose 为真")

# 格式化只是舍入显示，不改变机器值
assert format(math.pi, ".12g") == "3.14159265359"
assert format(math.pi, ".2f") == "3.14"
assert repr(math.pi) == "3.141592653589793"

# 精确运算：decimal 适合十进制，fractions 精确表示 1/3 这类有理数
assert Decimal("0.1") + Decimal("0.1") + Decimal("0.1") == Decimal("0.3")
assert Fraction(1, 3) * 3 == 1
assert Fraction.from_float(0.1) == Fraction(3602879701896397, 36028797018963968)

# 查看浮点数精确值：as_integer_ratio 与 hex 都可无损重建
x = 3.14159
assert x.as_integer_ratio() == (3537115888337719, 1125899906842624)
assert x == 3537115888337719 / 1125899906842624
assert x.hex() == "0x1.921f9f01b866ep+1"
assert x == float.fromhex("0x1.921f9f01b866ep+1")
print("x =", x, "as_integer_ratio:", x.as_integer_ratio(), "hex:", x.hex())

# 求和精度：sum 用扩展精度，math.fsum 只舍入一次
assert 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 != 1.0
assert sum([0.1] * 10) == 1.0
arr = [-0.10430216751806065, -266310978.67179024, 143401161448607.16,
       -143401161400469.7, 266262841.31058735, -0.003244936839808227]
assert math.fsum(arr) == float(sum(map(Fraction, arr))) == 8.042173697819788e-13
assert sum(arr) == 8.042178034628478e-13
total = 0.0
for value in arr:
    total += value
assert total == -0.0051575902860057365
print("fsum:", math.fsum(arr), "sum:", sum(arr), "直接加法:", total)

# 15.1 表示性错误：亲手推出 1/10 的最佳 IEEE 754 双精度近似
assert 2**52 <= 2**56 // 10 < 2**53
q, r = divmod(2**56, 10)
assert r == 6 and q + 1 == 7205759403792794
assert 0.1 * 2**55 == 3602879701896397.0
assert (0.1).as_integer_ratio() == (3602879701896397, 36028797018963968)
assert format(Decimal.from_float(0.1), ".17") == "0.10000000000000001"
print("1/10 最佳近似: 3602879701896397 / 2**55，略大于 1/10")
print("断言全部通过")
