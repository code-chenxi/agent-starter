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

print("03 跑完")
