# 阶段0 Python 学习 · 06：函数（清单 0.1）

参考：《Python编程：从入门到实践》第 8 章（函数）的公开脉络。配套代码：`python-lab/06-functions/main.py`。本文为原创表述，例子自写，不照抄原书原文与练习。

## 本节目标

- 能定义带 docstring 的函数，分清形参、实参、定义与调用；
- 能混用位置实参与关键字实参，并给参数设合理默认值；
- 能用 return 返回单值与多值，分清 print 与 return；
- 能用 `*args` / `**kwargs` 接收任意数量参数，并知道它们的顺序规则；
- 能说清作用域，以及传列表时为什么要传副本 `lst[:]` 保护原数据。

## 定义与调用

```python
def greet(name):
    """向用户打招呼。"""
    print(f"你好，{name}")

greet("ada")
```

**`def` 登记做法、定义时不执行**，调用时才跑函数体。函数名蛇形命名，动词开头。紧跟 def 的三引号字符串是文档字符串（docstring），说明函数干什么，编辑器悬停会显示。参数是函数接收数据的入口，调用时传的值叫实参。

## 参数的几种传法

```python
def describe_tool(name, version="1.0", author="unknown"):
    print(name, version, author)

describe_tool("calc")                          # 默认值生效
describe_tool("calc", "2.0")                   # 位置参数，按顺序
describe_tool("calc", author="ada")            # 关键字参数，按名字
describe_tool(name="calc", version="3.0")      # 全关键字
```

有默认值的参数必须排在没默认值的后面。默认值不要用可变对象（列表/字典），会在多次调用间共享，是经典坑，用 None 占位、函数内再建：

```python
def add_item(item, box=None):       # 正确：None 占位
    if box is None:
        box = []                    # 每次调用新建
    box.append(item)
    return box

add_item("a")   # ['a']
add_item("b")   # ['b']，互不干扰
# 若写 box=[]，两次调用共享同一列表，第二次会得到 ['a', 'b']
```

位置实参按顺序对位，顺序错了不报错但结果错位；关键字实参按名字对位，顺序随意、意图清楚。参数多或布尔参数（`describe_tool("calc", verbose=True)`）时优先关键字，读代码的人不用猜每个位置是什么。两者混用时位置在前、关键字在后，同一个参数不能传两次。

## 返回值

```python
def add(a, b):
    return a + b

result = add(2, 3)     # 5
```

**return 把值交回调用处**，函数到 return 立刻结束。只 print 不 return 的函数返回 None——print 是给人看的，return 是给程序用的，混淆这两者是新手第一大坑。提前 return 做守卫：参数不合法先 return 错误，主体逻辑不用层层嵌套。

### 返回多值：本质是返回元组

```python
def min_max(nums):
    return min(nums), max(nums)     # 返回一个元组 (最小, 最大)

lo, hi = min_max([3, 1, 4])         # 展开赋值（02 篇），lo=1，hi=4
result = min_max([3, 1, 4])         # 也可以整体接住，result 是元组
first, *_ = min_max([3, 1, 4])      # 只要第一个，星号收集其余
```

`return a, b` 不是返回两个东西，而是返回一个元组，调用处展开。返回超过三个值就该考虑字典或对象（08 篇），否则调用处记不住顺序。函数每条路径都要有 return：某条分支漏写，那条路径返回 None，调用处拿到 None 再运算就报错——这是「偶尔报错」的常见来源。

## 任意数量参数

```python
def make_pizza(*toppings):        # *args：多余位置参数收成元组
    print(toppings)

def build_profile(**info):        # **kwargs：多余关键字参数收成字典
    print(info)

make_pizza("cheese", "ham")
build_profile(name="ada", age=28)
```

顺序固定：普通参数、`*args`、关键字参数、`**kwargs`。框架代码里 `**kwargs` 常见，表示「其他参数原样收下」。

调用时反过来也能展开：

```python
def add3(a, b, c):
    return a + b + c

nums = [1, 2, 3]
add3(*nums)                 # 列表展开成三个位置实参
opts = {"a": 1, "b": 2, "c": 3}
add3(**opts)                # 字典展开成关键字实参，键须和形参名一致
```

定义时 `*args` 是「收」，调用时 `*nums` 是「散」，同一个符号两个方向。把参数原样转发给另一个函数时常用：`def wrapper(*args, **kwargs): return target(*args, **kwargs)`，装饰器（09 篇）就是这个套路。

## 作用域

```python
x = 10
def f():
    x = 5        # 函数内局部变量，和外面的 x 无关
    print(x)
f()              # 5
print(x)         # 10
```

**函数内变量（含参数）是局部的**，外面看不到；函数能读外面的变量，但赋值默认是新建局部变量。想改全局变量要声明 global，但好代码基本不用 global，靠参数进、返回值出。

## 传列表：修改会传出去

```python
def add_tool(tools, name):
    tools.append(name)     # 改的是原列表

my_tools = ["calc"]
add_tool(my_tools, "search")
print(my_tools)            # ['calc', 'search']
```

**函数内对列表的修改会影响原列表**（可变对象传的是同一份）。不想被改就传副本 `add_tool(my_tools[:], "search")`。数字、字符串不可变，函数内重新赋值不影响外面。

```python
def drain(queue):
    while queue:
        print(queue.pop(0))     # 边取边删，原列表被掏空

tasks = ["a", "b"]
drain(tasks[:])     # 传副本，tasks 仍是 ['a', 'b']
drain(tasks)        # 传原列表，跑完 tasks 变 []
```

判断原则：函数职责就是修改这份数据（如往注册表加工具），传原列表并在 docstring 写明；函数只是读取/加工，不该有副作用，就传副本或在函数内先复制。字典同理，传副本用 `dict(d)`。

## 函数设计习惯

- 一个函数只做一件事，名字能说清；
- 参数越少越好，超过 4 个考虑打包成字典或对象；
- 有返回值就别顺带 print，交给调用处决定怎么展示；
- 先写 docstring 再写实现，想不清用途说明拆得不对。

## 动手练习

配套代码：`python-lab/06-functions/main.py`，先原样跑一遍，再按下面改。答案折叠在题后。

1. **预测题**：示例 `print(only_print())` 打印几行、各是什么？为什么？
2. **改法题**：示例 `describe_pet` 用位置、关键字两种方式各调用一次，再故意把位置顺序写反，观察输出错位但不报错。
3. **改法题**：写 `def stats(nums): return min(nums), max(nums), sum(nums) / len(nums)`，用展开赋值接住三个返回值并打印；再把默认参数坑复现一遍：`def add_item(item, box=[])` 连调两次看结果，再改成 None 占位版。
4. **预测题**：示例 `print_models(designs[:], completed)` 后 designs 还在吗？把 `[:]` 去掉再跑，designs 变成什么？

<details><summary>参考答案（先做再看）</summary>

1. 两行：先函数内的「只显示，不返回」，再外层 print 的 None。
2. 顺序写反得到名字和动物类型互换的句子，不报错——位置实参错位是静默错误。
3. 展开得最小、最大、平均；`box=[]` 版第二次调用会带上第一次的元素，None 版互不干扰。
4. 传副本 designs 保留；去掉 `[:]` 后 designs 被 pop 掏空，变 `[]`。

</details>

## 常见坑

- 只 print 不 return，调用处拿到 None 再运算报错；
- 默认参数用 `[]` / `{}`，多次调用共享累积，用 None 占位；
- 位置实参顺序写反，静默错位不报错，参数多时用关键字实参；
- 函数内改列表/字典影响调用方，不想被改传副本 `lst[:]`；
- 某条分支漏写 return，偶尔返回 None；
- 以为函数内赋值能改外面的变量：那是新建局部变量，要靠返回值带出。

## 项目对照

项目每个工具就是一个函数，注册表把名字映射到函数；mock_llm、calculator 的签名就是函数设计：参数进、结果出、错误抛异常。

## 小结

def 登记做法、调用才执行，docstring 写清用途。位置实参按顺序、关键字实参按名字，默认值排后面且不用可变对象。return 把值交回调用处，返回多值本质是元组展开，每条路径都要有 return。`*args` 收位置参数成元组、`**kwargs` 收关键字成字典，调用时同符号反向展开。函数内变量局部，可变对象传同一份，保护原数据传副本。

## 本章自检

1. print 和 return 的区别？只 print 的函数返回什么？
2. 默认参数为什么不能用空列表？
3. 函数内改列表为什么影响外面？怎么避免？
4. `*args` 和 `**kwargs` 分别收什么？
5. `return a, b` 返回的到底是什么？调用处怎么接？
6. 定义时 `*args` 和调用时 `f(*nums)` 分别是收还是散？
7. 位置实参和关键字实参各适合什么情况？混用时顺序有什么要求？

<details><summary>答案</summary>

1. print 给人看，return 给程序用。返回 None。
2. 默认列表在多次调用间共享，会累积。用 None 占位。
3. 传的是同一份可变对象。传副本 lst[:]。
4. `*args` 收位置参数成元组，`**kwargs` 收关键字参数成字典。
5. 返回一个元组。调用处展开赋值 `x, y = f()`，或整体接住。
6. 定义时是收（多余实参打包），调用时是散（列表展开成实参）。
7. 参数少且顺序一目了然时用位置；参数多、布尔参数、想表意时用关键字。混用位置在前、关键字在后。

</details>
