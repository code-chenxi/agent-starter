# 运行：python python-lab/02-lists/main.py
"""阶段0 Python 学习 · 02：列表（清单 0.1；参考《从入门到实践》第 3、4 章结构）。

配套文档：docs/learning/stages/stage0/02-lists.md
"""

# ---- 创建与访问：下标从 0 开始，-1 是最后一个 ----
bicycles = ["trek", "cannondale", "redline", "specialized"]
print(bicycles, bicycles[0], bicycles[-1])
print(f"My first bicycle was a {bicycles[0].title()}.")

# ---- 修改、添加、删除 ----
motorcycles = ["honda", "yamaha", "suzuki"]
motorcycles[0] = "ducati"            # 按下标改
motorcycles.append("honda")          # 末尾追加
motorcycles.insert(0, "bmw")         # 指定位置插入
print(motorcycles)
popped = motorcycles.pop()           # pop 弹出末尾并返回它
print(popped, motorcycles)
first = motorcycles.pop(0)           # 弹出指定位置
print(first, motorcycles)
del motorcycles[0]                   # del 直接删，不返回值
motorcycles.remove("yamaha")         # 按值删（只删第一个）
print(motorcycles)

# ---- 排序：sort 改原列表，sorted 返回新列表 ----
cars = ["bmw", "audi", "toyota", "subaru"]
print(sorted(cars), cars)            # sorted 不改原列表
cars.sort()
print(cars)
cars.sort(reverse=True)
print(cars)
cars.reverse()                       # 反转顺序（不是排序）
print(cars, len(cars))

# ---- 遍历：for 直接拿元素 ----
magicians = ["alice", "david", "carolina"]
for magician in magicians:
    print(f"{magician.title()}, that was a great trick!")
print("Thank you, everyone!")        # 缩进外：循环结束后执行一次

# range 与数字列表
for value in range(1, 5):            # 1,2,3,4，不含 5
    print(value)
numbers = list(range(2, 11, 2))      # 步长 2
print(numbers, min(numbers), max(numbers), sum(numbers))

# 列表推导式：一行生成列表
squares = [value ** 2 for value in range(1, 11)]
print(squares)

# ---- 切片与复制：复制必须用 [:]，直接赋值只是别名 ----
players = ["charles", "martina", "michael", "florence", "eli"]
print(players[0:3], players[:4], players[2:], players[-3:])
my_foods = ["pizza", "falafel", "carrot cake"]
friend_foods = my_foods[:]           # 真复制
my_foods.append("cannoli")
print(my_foods, friend_foods)        # 两份互不影响
alias = my_foods                     # 别名：同一份数据
alias.append("ice cream")
print(my_foods)                      # 原列表也变了——常见坑

# ---- 元组：不可变的列表 ----
dimensions = (200, 50)
print(dimensions[0], dimensions[1])
for dimension in dimensions:
    print(dimension)
dimensions = (400, 100)              # 元组不能改元素，但变量可重新赋值
print(dimensions)
single = (3,)                        # 单元素元组要加逗号

# ---- sort 的 key：按什么排 ----
words = ["banana", "fig", "apple"]
words.sort(key=len)                            # 传函数本身，不带括号
assert words == ["fig", "apple", "banana"]
assert sorted(["Ada", "bob", "Carol"], key=str.lower) == ["Ada", "bob", "Carol"]
tool_calls = [("calc", 3), ("search", 1), ("weather", 2)]
assert [t[0] for t in sorted(tool_calls, key=lambda t: t[1])] == ["search", "weather", "calc"]
assert [t[0] for t in sorted(tool_calls, key=lambda t: -t[1])] == ["calc", "weather", "search"]
print(words, sorted(tool_calls, key=lambda t: t[1]))

# ---- 推导式条件：for 后 if 是过滤，三元是二选一 ----
evens = [x for x in range(10) if x % 2 == 0]
labels = ["偶" if x % 2 == 0 else "奇" for x in range(4)]
assert evens == [0, 2, 4, 6, 8] and labels == ["偶", "奇", "偶", "奇"]
assert [x ** 2 for x in range(10) if x > 5] == [36, 49, 64, 81]
print(evens, labels)

# ---- 切片赋值：整段替换、插入、删除 ----
nums = [1, 2, 3, 4, 5]
nums[1:3] = [20, 30, 40]
assert nums == [1, 20, 30, 40, 4, 5]
nums[2:2] = [99]                               # 插入，不删元素
assert nums == [1, 20, 99, 30, 40, 4, 5]
nums[1:3] = []                                 # 删除一段
assert nums == [1, 30, 40, 4, 5]
alias_nums = nums
nums[:] = [7, 8]                               # 改原列表，别名可见
assert alias_nums == [7, 8]
print(nums)

# ---- 元组展开：解包与星号收集 ----
px, py = (200, 50)
assert (px, py) == (200, 50)
first, *rest = [1, 2, 3, 4]
head, *mid, tail = [1, 2, 3, 4]
*init, last_item = [1, 2, 3]
assert first == 1 and rest == [2, 3, 4] and isinstance(rest, list)
assert (head, mid, tail) == (1, [2, 3], 4)
assert init == [1, 2] and last_item == 3
for tool_name, score in [("ada", 90), ("bob", 85)]:
    print(tool_name, score)

print("02 跑完")
