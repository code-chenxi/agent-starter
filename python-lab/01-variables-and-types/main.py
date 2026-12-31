# 运行：python python-lab/01-variables-and-types/main.py
"""阶段0 Python 学习 · 01：变量和简单的数据类型（清单 0.1；参考《从入门到实践》第 2 章结构）。

配套文档：docs/learning/stages/stage0/01-variables-and-types.md
"""

# ---- 变量：赋值即创建，类型跟着值走 ----
message = "Hello Python world!"
print(message)
message = "Hello Python Crash Course world!"   # 重新赋值，旧值被替换
print(message)

# 命名：蛇形命名 user_name；不能以数字开头；全大写视为常量（约定，不强制）
user_name = "chenxi"
MAX_RETRIES = 3
print(user_name, MAX_RETRIES)

# 赋值写法：链式、解包、交换、复合赋值
x = y = z = 0
a, b = 1, 2
a, b = b, a
print(x, y, z, a, b)
count = 0
count += 1
print(count, type(count), isinstance(count, int))

# 可变类型别名坑：b = a 后改 b，a 也变（列表详见 02 篇）
list_a = [1, 2]
list_b = list_a
list_b.append(3)
print(list_a, list_b)

# ---- 字符串：单双引号都行，内部有引号时换一种 ----
print("It's a string.")
print('He said "hello".')

name = "ada lovelace"
print(name.title())      # 每个单词首字母大写
print(name.upper())      # 全大写
print(name.lower())      # 全小写
print(name)              # 方法不改变原字符串，要保存就重新赋值
name = name.title()
print(name)

# f-string 拼字符串（首选）
first_name, last_name = "ada", "lovelace"   # 一行给多个变量赋值
full_name = f"{first_name} {last_name}"
print(f"Hello, {full_name.title()}!")

# 空白：\t 制表符，\n 换行；strip 去空白（不改原串）
print("Languages:\n\tPython\n\tC\n\tJavaScript")
favorite = " python "
print(repr(favorite.strip()), repr(favorite.lstrip()), repr(favorite.rstrip()))
# removeprefix / removesuffix 去前缀后缀
url = "https://example.com"
print(url.removeprefix("https://"))

# 切片与常用操作
text = "calc 12*8+5"
print(text[0], text[-1], text[5:], text[:4], len(text))
print(text.startswith("calc "), "a,b,c".split(","), ",".join(["a", "b"]))

# ---- 数：int / float，运算中有 float 结果就是 float ----
print(2 + 3, 3 - 2, 2 * 3, 3 / 2)     # / 永远是 float
print(3 ** 2, 3 ** 3, 10 // 3, 10 % 3)  # 乘方、整除、取余
print(0.1 + 0.2)                       # 浮点误差：0.30000000000000004
print(1_000_000)                       # 下划线分隔大数字，读起来清楚
x, y, z = 0, 0, 0                      # 多重赋值
print(x, y, z)

# bool 与 None
print(True, False, None, type(True), True + 1)  # bool 是 int 子类

# ---- 注释与类型转换 ----
age = 28
print("age=" + str(age))   # 字符串拼接要先 str() 转换，f-string 不用
print(int("42") + 1, float("3.5") * 2)
# int("3.5") 会报错 ValueError；用户输入永远是字符串，转换前先想清楚

# f-string 格式说明：冒号后面控制小数位、百分比、补零、对齐
price = 3.14159
print(f"{price:.2f}", f"{price:.0f}", f"{0.856:.1%}", f"{42:05d}")
print(repr(f"{42:5d}"), repr(f"{'hi':<6}"), repr(f"{'hi':^6}"))
print(f"{1000000:,}", f"{3.5:+.1f}")
print(f"{age=}")          # 调试写法：连变量名一起显示

# 运算顺序：括号优先，其次乘方、乘除、加减
print((2 + 3) * 4, 2 + 3 * 4, 2 ** 3 * 2)
# 三引号多行字符串
poem = """line one
line two"""
print(poem)

# ---- 字符串方法四件套：split / join / replace / find ----
cmd = "calc 12*8+5"
parts = cmd.split()
print(parts)                                   # ['calc', '12*8+5']
assert parts == ["calc", "12*8+5"]
assert "a,b,c".split(",") == ["a", "b", "c"]
assert "a,b,c".split(",", 1) == ["a", "b,c"]
assert ",".join(["a", "b"]) == "a,b"
assert "-".join(["2026", "12", "31"]) == "2026-12-31"
assert ",".join(str(n) for n in [1, 2]) == "1,2"   # join 元素须是字符串
greeting = "hello world"
assert greeting.replace("world", "python") == "hello python"
assert greeting == "hello world"               # replace 不改原串
assert "aaa".replace("a", "b", 2) == "bba"
assert cmd.find("12") == 5
assert cmd.find("x") == -1                     # 没找到返回 -1，不报错
assert cmd.find("c") == 0                      # 位置 0 是假值，判断要用 != -1
assert "calc" in cmd and cmd.startswith("calc ")
print("split/join/replace/find ok")

# ---- 数制与 round ----
assert 0b1010 == 10 and 0o17 == 15 and 0xFF == 255
assert bin(10) == "0b1010" and hex(255) == "0xff"
assert int("ff", 16) == 255 and int("1010", 2) == 10
assert f"{255:#x}" == "0xff" and f"{10:b}" == "1010"
print(0b1010, 0xFF, bin(10), hex(255))
assert round(3.14159, 2) == 3.14
assert round(2.5) == 2 and round(3.5) == 4     # 银行家舍入：一半向偶数靠
assert round(1234, -2) == 1200                 # 负数位：四舍五入到百位
print(round(2.5), round(3.5), round(1234, -2), f"{2.675:.2f}")

print("01 跑完")
