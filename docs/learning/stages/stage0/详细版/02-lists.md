# 阶段 0-02 01-学习版：列表（清单 0.1）

参考结构：《Python 编程：从入门到实践（第三版）》第 3、4 章。02-复习版见 `../提炼版/02-lists.md`。配套代码：`examples/stage0/02_lists.py`。讲解与例子均为自写。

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

## 切片

```python
tools[1:3]     # 下标 1、2，含头不含尾
tools[:2]      # 前两个
tools[2:]      # 从下标 2 到末尾
tools[-2:]     # 最后两个
tools[::-1]    # 反转副本
```

切片越界不报错，自动截断，这点和下标访问不同。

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

**元组是不可变的列表**。用在不该被改的数据上：坐标、配置、函数返回多值。只有一个元素的元组要加逗号 `(1,)`，不加就是普通括号。元组可以解包：`x, y = point`。

## 判断与查找

```python
"search" in tools        # True/False
"search" not in tools
tools.index("search")    # 返回下标，没有抛 ValueError
tools.count("search")    # 出现次数
```

## 项目对照

项目里工具注册表、消息历史、测试用例列表都是列表；`sorted` 保证输出顺序稳定；复制消息列表时用切片避免改到原历史。

## 本章自检

1. `b = a` 后 `b.append(1)`，a 变不变？怎么真复制？
2. `nums = nums.sort()` 之后 nums 是什么？
3. `list(range(2, 8, 2))` 是什么？
4. 遍历列表时删元素为什么危险？怎么办？
5. 元组和列表的区别是什么？什么时候用元组？

<details><summary>答案</summary>

1. 变，同一列表。用 `a[:]`/`list(a)`/`a.copy()`。
2. None，sort 原地排序返回 None。
3. `[2, 4, 6]`。
4. 删除后元素前移，for 的下标会跳过下一个。遍历副本或收集后统一删。
5. 元组不可变。数据不该被改、或作字典键时用元组。

</details>
