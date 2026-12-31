# 运行：python python-lab/03-if-statements/main.py
"""阶段0 Python 学习 · 03：if 语句（清单 0.1；参考《从入门到实践》第 5 章结构）。

配套文档：docs/learning/stages/stage0/03-if-statements.md
"""

# ---- 条件测试：== 相等，!= 不等，大小写敏感 ----
car = "bmw"
print(car == "bmw", car == "audi", car != "audi")
print("Audi" == "audi", "Audi".lower() == "audi")   # 忽略大小写先 lower
age = 18
print(age == 18, age < 21, age >= 18)

# and / or 组合条件；in / not in 检查列表
print(age >= 18 and age < 65, age < 18 or age >= 65)
requested_toppings = ["mushrooms", "onions", "pineapple"]
print("mushrooms" in requested_toppings, "pepperoni" not in requested_toppings)

# ---- if / elif / else ----
age = 12
if age < 4:
    price = 0
elif age < 18:
    price = 25
elif age < 65:
    price = 40
else:
    price = 20
print(f"Your admission cost is ${price}.")

# 多个独立 if：每个都判断（与 elif 只走一个分支不同）
for topping in requested_toppings:
    if topping == "mushrooms":
        print("Adding mushrooms.")
    if topping == "onions":
        print("Adding onions.")
    if topping == "pineapple":
        print("Adding pineapple.")

# ---- 在列表里用 if：判空、特殊处理、缺货检查 ----
requested = []
if requested:                        # 非空列表为真，空列表为假
    print("Making your pizza.")
else:
    print("Are you sure you want a plain pizza?")

available = ["mushrooms", "olives", "green peppers", "pepperoni", "pineapple"]
for topping in ["mushrooms", "french fries", "extra cheese"]:
    if topping in available:
        print(f"Adding {topping}.")
    else:
        print(f"Sorry, we don't have {topping}.")

# 真值表：False、None、0、""、[]、{} 为假
for value in [False, None, 0, "", [], {}, "text", [1]]:
    print(repr(value), bool(value))

# 三元表达式
score = 85
print("及格" if score >= 60 else "不及格")

# ---- 比较链：区间判断一行写完 ----
age = 20
assert (0 < age < 120) is True
assert (18 <= age < 65) is True
assert (60 <= 85 < 90) is True
print(0 < age < 120, 18 <= age < 65)

# ---- elif 顺序：从严到宽；宽条件在前会截走严分支 ----
def grade_of(score):
    if score >= 90:
        return "优秀"
    elif score >= 60:
        return "及格"
    else:
        return "不及格"

assert grade_of(95) == "优秀" and grade_of(85) == "及格" and grade_of(30) == "不及格"
print([grade_of(s) for s in (95, 85, 30)])

# ---- 空列表判断：if lst 通用；区分 None 与空 ----
tools = []
assert (not tools) is True
tools = [0]                                    # 非空即真，哪怕元素是 0
assert bool(tools) is True
maybe_tools = None
assert (maybe_tools is None) is True           # 「没传」与「传了空」分开判
assert bool("") is False and bool("False") is True
print("空列表判断 ok")

# ---- 短路防报错 ----
empty = []
assert (empty and empty[0]) == []              # 左边为假，不算右边，不越界
assert ([9] and [9][0]) == 9
print(empty and empty[0])

print("03 跑完")
