# 运行：python python-lab/05-datastructures/main.py
"""阶段 0 Python 学习 · 05：5. 数据结构（官方教程第 5 章配套代码）。

配套文档：docs/learning/stages/stage0/05-datastructures.md
覆盖：列表方法、堆栈/队列、列表推导式与解包、del、元组、集合、字典、
循环技巧、深入条件控制、序列比较。纯标准库，带断言自检。
"""

import math
from collections import deque

# ---- 5.1 列表详解：常用方法 ----
fruits = ["orange", "apple", "pear", "banana", "kiwi", "apple", "banana"]
assert fruits.count("apple") == 2
assert fruits.count("tangerine") == 0
assert fruits.index("banana") == 3
assert fruits.index("banana", 4) == 6  # 从 4 号位开始查找下一个 banana
fruits.reverse()
assert fruits == ["banana", "apple", "kiwi", "banana", "pear", "apple", "orange"]
fruits.append("grape")
fruits.sort()
assert fruits == ["apple", "apple", "banana", "banana", "grape", "kiwi", "orange", "pear"]
assert fruits.pop() == "pear"
print("列表方法：", fruits)

# extend / insert / remove / clear / copy；仅修改列表的方法返回 None
nums = [1, 2]
assert nums.extend([3, 4]) is None and nums == [1, 2, 3, 4]
nums.insert(0, 0)
nums.remove(0)
assert nums == [1, 2, 3, 4]
copied = nums.copy()
copied.clear()
assert copied == [] and nums == [1, 2, 3, 4]  # 浅拷贝互不影响（元素为不可变对象时）

# ---- 5.1.1 用列表实现堆栈（后进先出）----
stack = [3, 4, 5]
stack.append(6)
stack.append(7)
assert stack == [3, 4, 5, 6, 7]
assert stack.pop() == 7
assert stack.pop() == 6
assert stack.pop() == 5
assert stack == [3, 4]
print("堆栈：", stack)

# ---- 5.1.2 用 collections.deque 实现队列（先进先出）----
queue = deque(["Eric", "John", "Michael"])
queue.append("Terry")  # Terry 到了
queue.append("Graham")  # Graham 到了
assert queue.popleft() == "Eric"  # 第一个到的现在走了
assert queue.popleft() == "John"  # 第二个到的现在走了
assert list(queue) == ["Michael", "Terry", "Graham"]
print("队列：", queue)

# ---- 5.1.3 列表推导式 ----
squares = [x**2 for x in range(10)]
assert squares == [0, 1, 4, 9, 16, 25, 36, 49, 64, 81]
assert squares == list(map(lambda x: x**2, range(10)))
combs = [(x, y) for x in [1, 2, 3] for y in [3, 1, 4] if x != y]
assert combs == [(1, 3), (1, 4), (2, 3), (2, 1), (2, 4), (3, 1), (3, 4)]
vec = [-4, -2, 0, 2, 4]
assert [x * 2 for x in vec] == [-8, -4, 0, 4, 8]
assert [x for x in vec if x >= 0] == [0, 2, 4]
assert [abs(x) for x in vec] == [4, 2, 0, 2, 4]
freshfruit = ["  banana", "  loganberry ", "passion fruit  "]
assert [w.strip() for w in freshfruit] == ["banana", "loganberry", "passion fruit"]
assert [(x, x**2) for x in range(6)] == [(0, 0), (1, 1), (2, 4), (3, 9), (4, 16), (5, 25)]
nested = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
assert [num for elem in nested for num in elem] == [1, 2, 3, 4, 5, 6, 7, 8, 9]
assert [str(round(math.pi, i)) for i in range(1, 6)] == ["3.1", "3.14", "3.142", "3.1416", "3.14159"]
print("列表推导式：", squares)

# ---- 5.1.4 嵌套的列表推导式（矩阵转置）----
matrix = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]
transposed = [[row[i] for row in matrix] for i in range(4)]
assert transposed == [[1, 5, 9], [2, 6, 10], [3, 7, 11], [4, 8, 12]]
assert list(zip(*matrix)) == [(1, 5, 9), (2, 6, 10), (3, 7, 11), (4, 8, 12)]
print("矩阵转置：", transposed)

# ---- 5.1.5 列表和列表推导式中的解包 ----
x = [1, 2, 3]
assert [0, *x, 4, 5, 6] == [0, 1, 2, 3, 4, 5, 6]
groups = [[1, 2, 3], [4, 5, 6], [], [7], [8, 9]]
# 官方 3.15 写法 [*element for element in groups] 需新版本；等价展平写法：
assert [item for element in groups for item in element] == [1, 2, 3, 4, 5, 6, 7, 8, 9]
mixed = [[1, 2, 3], "cat", {"spam": "eggs"}]
assert [item for element in mixed for item in element] == [1, 2, 3, "c", "a", "t", "spam"]

# ---- 5.2 del 语句 ----
a = [-1, 1, 66.25, 333, 333, 1234.5]
del a[0]
assert a == [1, 66.25, 333, 333, 1234.5]
del a[2:4]
assert a == [1, 66.25, 1234.5]
del a[:]
assert a == []
del a  # 删除整个变量，此后引用 a 会报错

# ---- 5.3 元组和序列 ----
t = 12345, 54321, "hello!"  # 元组打包
assert t[0] == 12345 and t == (12345, 54321, "hello!")
u = t, (1, 2, 3, 4, 5)  # 元组可以嵌套
assert u == ((12345, 54321, "hello!"), (1, 2, 3, 4, 5))
v = ([1, 2, 3], [3, 2, 1])  # 元组不可变，但可以包含可变对象
v[0].append(4)
assert v == ([1, 2, 3, 4], [3, 2, 1])
assert (0, *x, 4) == (0, 1, 2, 3, 4)  # 元组也支持解包
empty = ()
singleton = "hello",  # <-- 注意末尾的逗号
assert len(empty) == 0 and len(singleton) == 1 and singleton == ("hello",)
px, py, pz = t  # 序列解包
assert (px, py, pz) == (12345, 54321, "hello!")
print("元组：", t, singleton)

# ---- 5.4 集合 ----
basket = {"apple", "orange", "apple", "pear", "orange", "banana"}
assert basket == {"orange", "banana", "pear", "apple"}  # 重复项已被移除
assert "orange" in basket and "crabgrass" not in basket
sa, sb = set("abracadabra"), set("alacazam")
assert sa == {"a", "r", "b", "c", "d"}
assert sa - sb == {"r", "d", "b"}  # 差集
assert sa | sb == {"a", "c", "r", "d", "b", "m", "z", "l"}  # 合集
assert sa & sb == {"a", "c"}  # 交集
assert sa ^ sb == {"r", "d", "b", "m", "z", "l"}  # 对称差集
assert {ch for ch in "abracadabra" if ch not in "abc"} == {"r", "d"}  # 集合推导式
fruit_sets = [{"apple", "avocado", "apricot"}, {"banana", "blueberry"}]
# 官方 3.15 写法 {*fruit for fruit in fruit_sets}；等价写法：
assert {item for fruit in fruit_sets for item in fruit} == {"blueberry", "banana", "avocado", "apple", "apricot"}
assert set() == set() and {} == {}  # 空集合只能用 set()，{} 是空字典
print("集合：", sorted(basket))

# ---- 5.5 字典 ----
tel = {"jack": 4098, "sape": 4139}
tel["guido"] = 4127
assert tel == {"jack": 4098, "sape": 4139, "guido": 4127}
assert tel["jack"] == 4098
assert tel.get("irv") is None  # get() 避免 KeyError
del tel["sape"]
tel["irv"] = 4127
assert list(tel) == ["jack", "guido", "irv"]  # 按插入次序
assert sorted(tel) == ["guido", "irv", "jack"]
assert "guido" in tel and "jack" in tel
assert dict([("sape", 4139), ("guido", 4127), ("jack", 4098)]) == {
    "sape": 4139, "guido": 4127, "jack": 4098,
}
assert {i: i**2 for i in (2, 4, 6)} == {2: 4, 4: 16, 6: 36}  # 字典推导式
odds = {i: i**2 for i in (1, 3, 5)}
evens = {i: i**2 for i in (2, 4, 6)}
assert {**odds, **evens} == {1: 1, 3: 9, 5: 25, 2: 4, 4: 16, 6: 36}  # 字典解包合并
# 官方 3.15 写法 {**i for i in [...]}；等价合并写法：
merged = {}
for part in [odds, evens, {0: 0}]:
    merged.update(part)
assert merged == {1: 1, 3: 9, 5: 25, 2: 4, 4: 16, 6: 36, 0: 0}
assert dict(sape=4139, guido=4127, jack=4098) == {"sape": 4139, "guido": 4127, "jack": 4098}
print("字典：", tel)

# ---- 5.6 循环的技巧 ----
knights = {"gallahad": "the pure", "robin": "the brave"}
assert [f"{k} {v}" for k, v in knights.items()] == ["gallahad the pure", "robin the brave"]
assert list(enumerate(["tic", "tac", "toe"])) == [(0, "tic"), (1, "tac"), (2, "toe")]
questions = ["name", "quest", "favorite color"]
answers = ["lancelot", "the holy grail", "blue"]
qa = [f"What is your {q}?  It is {a}." for q, a in zip(questions, answers)]
assert qa[0] == "What is your name?  It is lancelot." and len(qa) == 3
assert list(reversed(range(1, 10, 2))) == [9, 7, 5, 3, 1]
basket_list = ["apple", "orange", "apple", "pear", "orange", "banana"]
assert sorted(basket_list) == ["apple", "apple", "banana", "orange", "orange", "pear"]
assert sorted(set(basket_list)) == ["apple", "banana", "orange", "pear"]
raw_data = [56.2, float("NaN"), 51.7, 55.3, 52.5, float("NaN"), 47.8]
filtered_data = [value for value in raw_data if not math.isnan(value)]
assert filtered_data == [56.2, 51.7, 55.3, 52.5, 47.8]
for i, line in enumerate(qa):
    print(i, line)

# ---- 5.7 深入条件控制 ----
assert (1 < 2 == 2) is True  # 链式比较
assert (True and not False or False) == ((True and (not False)) or False)
string1, string2, string3 = "", "Trondheim", "Hammer Dance"
non_null = string1 or string2 or string3  # 短路运算返回最后一个求了值的参数
assert non_null == "Trondheim"
assert (0 or "fallback") == "fallback" and (1 and 2) == 2
data = [1, 2, 3]
assert (n := len(data)) == 3  # 海象运算符：在表达式内部显式赋值
print("深入条件控制：", non_null, n)

# ---- 5.8 序列和其他类型的比较（字典式顺序）----
assert (1, 2, 3) < (1, 2, 4)
assert [1, 2, 3] < [1, 2, 4]
assert "ABC" < "C" < "Pascal" < "Python"
assert (1, 2, 3, 4) < (1, 2, 4)
assert (1, 2) < (1, 2, -1)
assert (1, 2, 3) == (1.0, 2.0, 3.0)
assert (1, 2, ("aa", "ab")) < (1, 2, ("abc", "a"), 4)
assert 0 == 0.0  # 混合的数字类型通过数字值进行比较

print("全部断言通过：05-datastructures")
