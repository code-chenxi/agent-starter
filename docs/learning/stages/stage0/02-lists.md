# 阶段0 Python 学习 · 02：列表（清单 0.1）

参考：《Python编程：从入门到实践》第 3、4 章（列表简介、操作列表）的公开脉络。配套代码：`python-lab/02-lists/main.py`。本文为原创表述，例子自写，不照抄原书原文与练习。

## 本节目标

- 能创建列表、按下标（含负下标）读写元素，知道越界会抛 IndexError；
- 能用 append / insert / pop / remove / del 增删元素，并选对方法；
- 能用 sort / sorted（含 key 参数）排序、reverse 反转，并分清原地与返回新列表；
- 能用 for、enumerate、zip 遍历，用推导式（含条件）生成新列表；
- 能用切片取子列表、复制列表，并说清 `b = a` 为什么不是复制；
- 能用元组存不可变数据，并做展开赋值。

## 列表是什么

列表用方括号装一组有序元素，元素可以是任何类型，也可以混装：

```python
tools = ["calculator", "search", "weather"]
mixed = [1, "two", 3.0, True, None]
empty = []
```

**下标从 0 开始**：`tools[0]` 是第一个，`tools[-1]` 是最后一个，`tools[-2]` 是倒数第二个。越界访问抛 `IndexError`。`len(tools)` 是元素个数。`tools[0] = "calc"` 直接改某个位置。

## 增删元素

```python
tools.append("translate")     # 末尾加一个
tools.insert(0, "first")      # 指定位置插入，后面整体后移
tools.extend(["a", "b"])      # 末尾加多个
last = tools.pop()            # 弹出最后一个并返回它
first = tools.pop(0)          # 弹出指定位置
tools.remove("search")        # 按值删第一个匹配的，没有抛 ValueError
del tools[1]                  # 按下标删，不返回
tools.clear()                 # 清空
```

选择原则：知道下标用 `pop`/`del`，只知道值用 `remove`，只要末尾加用 `append`（最快）。`insert(0, ...)` 每次都要移动全部元素，大列表慎用。

## 排序与反转

```python
nums = [3, 1, 2]
nums.sort()            # 原地升序，nums 变成 [1, 2, 3]，返回 None
nums.sort(reverse=True)  # 降序
sorted(nums)           # 返回新列表，原列表不动
nums.reverse()         # 原地反转顺序
```

**`sort()` 改原列表且返回 None**，写 `nums = nums.sort()` 会把 nums 变成 None，新手经典坑。想保留原顺序用 `sorted()`。字符串排序按字母序，大小写敏感（大写字母排在小写前）。

### sort 的 key：按什么排

默认按元素本身大小排。想按别的标准排，给 `key` 传一个函数，排序时先把每个元素过一遍这个函数，再按结果比：

```python
words = ["banana", "fig", "apple"]
words.sort(key=len)                 # 按长度：['fig', 'apple', 'banana']
names = ["Ada", "bob", "Carol"]
sorted(names, key=str.lower)        # 忽略大小写排：['Ada', 'bob', 'Carol']
tools = [("calc", 3), ("search", 1), ("weather", 2)]
sorted(tools, key=lambda t: t[1])   # 按元组第二个元素（调用次数）排
sorted(tools, key=lambda t: -t[1])  # 负号实现降序，或 reverse=True
```

`key=len` 传的是函数本身（不带括号），不是调用结果。`lambda t: t[1]` 是匿名小函数，临时用一次时写它。`sorted()` 同样支持 `key` 和 `reverse`。项目里按时间、按分数给结果排序，靠的就是 key。

## 遍历：for 循环

```python
for tool in tools:
    print(tool)
```

for 把列表元素逐个取出来赋给变量，缩进块每轮执行一次。遍历时不要增删正在遍历的列表，会跳元素或死循环；要删就遍历副本 `for x in lst[:]`。

配套工具：

```python
for i, tool in enumerate(tools):       # 同时拿下标和值
    print(i, tool)
for a, b in zip([1, 2], ["x", "y"]):   # 并行遍历两个列表
    print(a, b)
```

## 数值列表与 range

```python
list(range(1, 5))        # [1, 2, 3, 4]，含头不含尾
list(range(0, 10, 2))    # [0, 2, 4, 6, 8]，第三个参数是步长
min(nums), max(nums), sum(nums)
```

`range` 本身不生成列表，是惰性序列，for 里直接用；要列表就 `list()` 包一层。

## 列表推导式

```python
squares = [x ** 2 for x in range(1, 6)]          # [1, 4, 9, 16, 25]
evens = [x for x in range(10) if x % 2 == 0]     # 带条件过滤
names = [t.upper() for t in tools]               # 变换每个元素
```

一行顶四行 for+append。规则：表达式在前，for 在后，if 过滤在最后。太复杂（嵌套两层以上）就写回普通 for，可读性优先。

### 推导式的条件：过滤与二选一

推导式里 `if` 有两种位置，含义完全不同，别混：

```python
# 位置一：for 后面的 if 是过滤，不满足的元素直接不要
evens = [x for x in range(10) if x % 2 == 0]        # [0, 2, 4, 6, 8]

# 位置二：表达式里的三元是二选一，每个元素都保留，只是取值不同
labels = ["偶" if x % 2 == 0 else "奇" for x in range(4)]  # ['偶', '奇', '偶', '奇']

# 两者可叠加：先过滤，再变换
big_squares = [x ** 2 for x in range(10) if x > 5]  # [36, 49, 64, 81]
```

判断标准：想让结果列表**变短**用 for 后的 `if`；想让每个元素**换个值**用三元。写反了要么长度不对，要么语法报错（for 后 `if` 不能带 `else`）。

## 切片

```python
tools[1:3]     # 下标 1、2，含头不含尾
tools[:2]      # 前两个
tools[2:]      # 从下标 2 到末尾
tools[-2:]     # 最后两个
tools[::-1]    # 反转副本
```

切片越界不报错，自动截断，这点和下标访问不同。

### 切片赋值：整段替换、插入、删除

切片不只能读，还能整体赋值，一次替换一段：

```python
nums = [1, 2, 3, 4, 5]
nums[1:3] = [20, 30, 40]   # [1, 20, 30, 40, 4, 5]，长度可以变
nums[2:2] = [99]           # 在下标 2 处插入，不删任何元素
nums[1:3] = []             # 删掉下标 1、2 两个元素
nums[:] = [7, 8]           # 整体替换内容，但还是同一个列表对象
```

最后一行值得注意：`nums[:] = ...` 改的是原列表本身，别名（`b = nums`）能看到新内容；而 `nums = [7, 8]` 是让标签换到新列表，别名还指着旧的。函数里想清空调用方的列表时，这个区别就派上用场。右侧必须是可迭代对象，赋单个数字会报错。

## 复制列表（重点坑）

```python
a = [1, 2, 3]
b = a          # 不是复制，是两个标签贴同一列表
b.append(4)
print(a)       # [1, 2, 3, 4]，a 也变了

c = a[:]       # 切片复制，真复制
d = list(a)    # 也可以
e = a.copy()   # 也可以
```

**复制列表必须用切片 `lst[:]`**（或 list()/copy()）。注意这是浅复制：列表里嵌套的列表仍是共享的，深复制要用 `copy.deepcopy`，现阶段知道有这回事即可。

## 元组

```python
point = (200, 50)
point[0]       # 200
point[0] = 100 # TypeError，元组不可变
```

**元组是不可变的列表**。用在不该被改的数据上：坐标、配置、函数返回多值。只有一个元素的元组要加逗号 `(1,)`，不加就是普通括号。

### 元组展开：解包与星号收集

```python
point = (200, 50)
x, y = point            # 展开赋值，个数必须对上
a, b = b, a             # 交换变量，本质是先打包成元组再展开

first, *rest = [1, 2, 3, 4]     # first=1，rest=[2, 3, 4]，星号收集剩余成列表
head, *mid, tail = [1, 2, 3, 4] # head=1，mid=[2, 3]，tail=4
*init, last = [1, 2, 3]         # init=[1, 2]，last=3

for name, score in [("ada", 90), ("bob", 85)]:  # 遍历时直接展开每一项
    print(name, score)
```

星号展开在「只要头尾、中间打包」时很好用，比如拆命令行参数。注意 `*rest` 收到的永远是**列表**，哪怕右边是元组。展开个数对不上（又没星号兜底）抛 `ValueError`。

## 判断与查找

```python
"search" in tools        # True/False
"search" not in tools
tools.index("search")    # 返回下标，没有抛 ValueError
tools.count("search")    # 出现次数
```

## 动手练习

配套代码：`python-lab/02-lists/main.py`，先原样跑一遍，再按下面改。答案折叠在题后。

1. **预测题**：示例里 `friend_foods = my_foods[:]` 后给 `my_foods` 追加元素，再 `alias = my_foods` 后给 `alias` 追加。两次追加分别影响谁？先写预测再运行。
2. **改法题**：示例的 `cars` 排序改成按长度排：`sorted(cars, key=len)`，再试 `key=lambda s: s[-1]` 按最后一个字母排，观察结果。
3. **改法题**：用推导式从 `range(1, 21)` 生成「能被 3 整除的数的平方」列表；再改成三元版本：能被 3 整除的取平方、其余取原值。比较两个列表长度。
4. **预测题**：`nums = [1, 2, 3, 4]`，依次执行 `nums[1:3] = [9]`、`nums[1:1] = [8, 8]` 后 nums 是什么？`first, *rest = nums` 后 rest 是什么类型？

<details><summary>参考答案（先做再看）</summary>

1. 切片复制互不影响；别名共享同一列表，`my_foods` 也多了新元素。
2. 按长度：`['bmw', 'audi', 'subaru', 'toyota']`（等长保持原相对顺序）；按末字母结果自行验证。
3. 过滤版长度 6（3、6、9、12、15、18）；三元版长度 20，一个不少。
4. 先变 `[1, 9, 4]`，再变 `[1, 8, 8, 9, 4]`；rest 是列表 `[8, 8, 9, 4]`。

</details>

## 常见坑

- `b = a` 当复制用：别名共享同一列表，改 b 影响 a，真复制用 `a[:]`；
- `nums = nums.sort()` 把列表变成 None：sort 原地排序返回 None，想拿新列表用 `sorted()`；
- 遍历时增删正在遍历的列表：元素前移导致跳过，遍历副本 `for x in lst[:]` 或先收集再删；
- 下标越界抛 IndexError，但切片越界不报错，别把两者混为一谈；
- `remove` 只删第一个匹配且找不到抛 ValueError；删全部要循环（05 篇）；
- 单元素元组忘加逗号：`(3)` 是整数 3，`(3,)` 才是元组；
- 推导式 `if` 位置写反：过滤的 if 在 for 后且无 else，二选一用三元写在表达式里。

## 项目对照

项目里工具注册表、消息历史、测试用例列表都是列表；`sorted` 保证输出顺序稳定；复制消息列表时用切片避免改到原历史。

## 小结

列表是有序可变序列，下标从 0 起、负下标从尾数。增删选对方法：末尾用 append、知道下标用 pop/del、只知道值用 remove。排序分清原地 sort 与返回新列表的 sorted，`key` 决定按什么排。推导式一行生成新列表，for 后 if 是过滤、三元是换值。复制必须切片，元组不可变但可展开，星号能收集剩余元素。

## 本章自检

1. `b = a` 后 `b.append(1)`，a 变不变？怎么真复制？
2. `nums = nums.sort()` 之后 nums 是什么？
3. `list(range(2, 8, 2))` 是什么？
4. 遍历列表时删元素为什么危险？怎么办？
5. 元组和列表的区别是什么？什么时候用元组？
6. `words.sort(key=len)` 里为什么 `len` 不带括号？`key` 的作用是什么？
7. `[x for x in range(6) if x % 2 == 0]` 和 `["偶" if x % 2 == 0 else "奇" for x in range(6)]` 长度分别是多少？
8. `nums = [1, 2, 3]` 后 `nums[1:2] = [8, 9]`，nums 变成什么？`nums[:] = []` 和 `nums = []` 有什么区别？
9. `head, *tail = [1, 2, 3]` 后 tail 是什么、什么类型？

<details><summary>答案</summary>

1. 变，同一列表。用 `a[:]`/`list(a)`/`a.copy()`。
2. None，sort 原地排序返回 None。
3. `[2, 4, 6]`。
4. 删除后元素前移，for 的下标会跳过下一个。遍历副本或收集后统一删。
5. 元组不可变。数据不该被改、或作字典键时用元组。
6. key 传的是函数本身，排序时由 Python 逐个调用。key 决定按什么标准比大小。
7. 前者过滤，长度 3；后者二选一，长度 6。
8. `[1, 8, 9, 3]`。`nums[:] = []` 清空原列表（别名可见），`nums = []` 是标签换新列表。
9. `[2, 3]`，列表类型（星号收集永远得到列表）。

</details>
