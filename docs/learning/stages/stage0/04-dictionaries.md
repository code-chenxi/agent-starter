# 阶段0 Python 学习 · 04：字典（清单 0.1）

参考：《Python编程：从入门到实践》第 6 章（字典）的公开脉络。配套代码：`python-lab/04-dictionaries/main.py`。本文为原创表述，例子自写，不照抄原书原文与练习。

## 本节目标

- 能创建字典、按 key 读写删键值对，并说清 key 的不可变要求；
- 能根据数据来源选 `[]` 或 `get` 取值，处理缺字段不崩；
- 能用 items / keys / values 三种方式遍历，含排序遍历与去重；
- 能用 setdefault 做「没有就建」的分组与计数；
- 能读懂并构造嵌套结构：字典列表、字典里装列表、字典里装字典。

## 字典是什么

字典用键值对存数据，靠键查找，不靠下标：

```python
user = {"name": "ada", "age": 28, "city": "london"}
print(user["name"])    # ada
user["age"] = 29       # 改值
user["email"] = "a@b.c"  # 加新键
del user["city"]       # 删键
```

键必须是不可变类型（字符串、数字、元组），值可以是任何类型。字典保持插入顺序（Python 3.7+），遍历时按写入先后。

## 取值：[] 与 get

```python
user["phone"]              # KeyError，键不存在直接报错
user.get("phone")          # None，不报错
user.get("phone", "未填")   # 带默认值
```

**处理外部数据（模型输出、请求体）优先用 get**：外部数据缺字段是常态，不该让程序崩。自己构造、确定存在的键用 []，报错反而能暴露 bug。

## 遍历

```python
for key, value in user.items():   # 键值一起
    print(key, value)
for key in user:                  # 只遍历键，等价 user.keys()
    print(key)
for value in user.values():       # 只遍历值
    print(value)
```

遍历时增删键会报错，先收集要删的键再删，或遍历 `list(user.items())`。

三种遍历的取舍再说细一点：

```python
for key in user:                 # 等价 user.keys()，只用键时写这个
    print(key)
for key in sorted(user):         # 按键排序遍历，输出顺序稳定
    print(key, user[key])
for value in set(user.values()): # 值去重，set 自动去掉重复
    print(value)
if "name" in user.keys():        # 多余：in 直接查字典就是查键
    pass
```

`items()` / `keys()` / `values()` 返回的是**视图**，不是列表：字典改了视图跟着变，但不能按下标取。要下标或要边遍历边改，先 `list(...)` 转成列表。只用键时写 `for key in user:` 最简洁；键值都要用 `items()`，别在循环里反复 `user[key]` 回查。

## 判断与合并

```python
"name" in user          # 查键是否存在
len(user)               # 键值对个数
user.update({"age": 30, "job": "dev"})   # 批量更新/新增
merged = {**user, "age": 31}             # 合并出新字典，后者覆盖前者
```

## setdefault：没有就建，有就用现成的

分组、计数时反复出现的模式是「键不存在先建空容器，再往里加」。`setdefault` 一行搞定：

```python
# 啰嗦写法
groups = {}
for name, lang in [("ada", "python"), ("bob", "c"), ("cy", "python")]:
    if lang not in groups:
        groups[lang] = []
    groups[lang].append(name)
# groups == {'python': ['ada', 'cy'], 'c': ['bob']}

# setdefault 写法：键不存在时存入默认值并返回它，存在则返回现有值
groups = {}
for name, lang in [("ada", "python"), ("bob", "c"), ("cy", "python")]:
    groups.setdefault(lang, []).append(name)

counts = {}
for word in ["a", "b", "a"]:
    counts[word] = counts.get(word, 0) + 1   # 计数用 get 带默认值更顺
```

区别：`get(key, default)` 只读不写，键不存在也不往字典里加；`setdefault(key, default)` 会把默认值**存进去**。要后续继续往容器里加东西用 setdefault，只是读一个兜底值用 get。注意 setdefault 的默认值每次调用都会先构造（比如 `[]`），只是不用时丢弃，开销小可忽略。

## 嵌套

字典里装列表、列表里装字典，是真实数据的基本形态：

```python
users = [
    {"name": "ada", "tools": ["calc", "search"]},
    {"name": "bob", "tools": ["weather"]},
]
print(users[0]["tools"][1])    # search

config = {"model": {"name": "deepseek", "temperature": 0.7}}
print(config["model"]["name"])
```

读嵌套数据一层层拆：先看最外层是什么类型，再往里。模型返回的 JSON 解析后就是这种嵌套字典列表。

三种嵌套形态对照着记：

```python
# 形态一：列表里装字典——一组同类记录（用户列表、工具调用列表）
users = [{"name": "ada", "age": 28}, {"name": "bob", "age": 31}]
for u in users:
    print(u["name"])

# 形态二：字典里装列表——一个对象的多值字段
pizza = {"crust": "thick", "toppings": ["mushrooms", "extra cheese"]}
for t in pizza["toppings"]:
    print(t)

# 形态三：字典里装字典——按 id 索引的记录集
users_by_id = {"u1": {"name": "ada"}, "u2": {"name": "bob"}}
print(users_by_id["u1"]["name"])
```

读的时候卡住，就把中间结果赋给变量单独打印：`tools = users[0]["tools"]` 再看 `tools[1]`，比盯着一长串下标猜强。改嵌套里层的值不用整层重写：`users[0]["age"] = 29` 直接生效，因为取到的是同一份字典。外部数据层级深时，每层都可能缺失，用 `get` 逐层兜底：`call.get("args", {}).get("expr")`，中间缺了也不崩。

## 字典推导式

```python
squares = {x: x ** 2 for x in range(5)}        # {0: 0, 1: 1, 4: 16...}
filtered = {k: v for k, v in user.items() if v}  # 过滤空值
```

## 动手练习

配套代码：`python-lab/04-dictionaries/main.py`，先原样跑一遍，再按下面改。答案折叠在题后。

1. **预测题**：示例里 `alien.get("speed")` 和 `alien.get("speed", "No speed value assigned.")` 分别打印什么？如果改成 `alien["speed"]` 会怎样？
2. **改法题**：示例的 `favorite_languages` 分别用 keys / values / items 遍历一遍，再用 `sorted` 按键排序输出；把 values 去重后排序输出。
3. **改法题**：用 setdefault 把 `[("ada", "python"), ("bob", "c"), ("cy", "python")]` 按语言分组；再用 get 计数版统计每个语言出现次数。
4. **预测题**：`call = {"tool": "calculator", "args": {"expr": "1+1"}}`，`call.get("args", {}).get("expr")` 和 `call.get("missing", {}).get("expr")` 分别是什么？

<details><summary>参考答案（先做再看）</summary>

1. `None` 和带默认值的提示语；`[]` 取不存在的键抛 KeyError。
2. keys 得人名、values 得语言（有重复）、items 得键值对；`sorted(set(...))` 得去重排序后的语言。
3. 分组得 `{'python': ['ada', 'cy'], 'c': ['bob']}`；计数得 `{'python': 2, 'c': 1}`。
4. `'1+1'` 和 `None`，逐层 get 兜底，中间缺失也不崩。

</details>

## 常见坑

- 键不存在用 [] 抛 KeyError，外部数据用 get；
- 键重复时后写覆盖先写，不报错；
- 用列表当键报错（不可变要求），元组可以；
- 复制字典同样是别名坑，真复制用 `dict(d)` 或 `d.copy()`（浅复制）；
- 遍历时增删键抛 RuntimeError，先 `list(d.items())` 或收集后统一处理；
- 把 `get` 和 `setdefault` 混用：get 不写入，setdefault 会把默认值存进字典；
- 嵌套取值一长串下标硬写，中间缺一层就 KeyError，外部数据逐层 get 兜底；
- 以为字典无序：3.7+ 保持插入顺序，但别依赖顺序做业务逻辑，需要稳定输出就 sorted。

## 项目对照

工具参数 `args` 是字典，模型输出解析后是字典，配置是字典。取参数用 `args.get("expr")` 并校验类型，就是第 1 周三层校验的一层。

## 小结

字典靠键存取，键须不可变、值任意，保持插入顺序。外部数据用 get 兜底、自有数据用 [] 暴露 bug。遍历三件套 items / keys / values 是视图，排序遍历用 sorted、值去重用 set。分组用 setdefault「没有就建」，计数用 get 带默认值。嵌套数据一层层拆，中间结果单独打印最可靠。

## 本章自检

1. `d["x"]` 和 `d.get("x")` 键不存在时分别发生什么？什么时候用哪个？
2. 遍历字典的三种写法分别拿到什么？
3. `users[0]["tools"][1]` 怎么一层层读？
4. 字典复制为什么不能直接 `b = a`？
5. `get` 和 `setdefault` 的区别是什么？分组、计数分别适合哪个？
6. `items()` 返回的是列表吗？遍历时改字典为什么报错，怎么绕？
7. 嵌套的三种形态分别是什么？`call.get("args", {}).get("expr")` 为什么比 `call["args"]["expr"]` 更抗缺字段？

<details><summary>答案</summary>

1. 前者抛 KeyError，后者返回 None 或默认值。外部数据用 get，自有数据用 []。
2. items 键值对、keys 键、values 值。
3. users 是列表取第 0 个字典，再取 tools 列表，再取下标 1。
4. 别名共享同一字典，改 b 影响 a。用 dict()/copy()。
5. get 只读不写，setdefault 把默认值存进去。分组要继续往容器加用 setdefault，计数用 get。
6. 不是，是视图。遍历中改大小会破坏迭代，先 list() 转副本或收集后统一改。
7. 列表装字典、字典装列表、字典装字典。逐层 get 带默认值，任一层缺失都返回兜底不崩。

</details>
