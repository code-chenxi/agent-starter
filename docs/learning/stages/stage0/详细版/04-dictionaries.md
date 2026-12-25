# 阶段 0-04 01-学习版：字典（清单 0.1）

参考结构：《Python 编程：从入门到实践（第三版）》第 6 章。02-复习版见 `../提炼版/04-dictionaries.md`。配套代码：`examples/stage0/04_dictionaries.py`。讲解与例子均为自写。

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

## 判断与合并

```python
"name" in user          # 查键是否存在
len(user)               # 键值对个数
user.update({"age": 30, "job": "dev"})   # 批量更新/新增
merged = {**user, "age": 31}             # 合并出新字典，后者覆盖前者
```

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

## 字典推导式

```python
squares = {x: x ** 2 for x in range(5)}        # {0: 0, 1: 1, 4: 16...}
filtered = {k: v for k, v in user.items() if v}  # 过滤空值
```

## 常见坑

- 键不存在用 [] 抛 KeyError，外部数据用 get；
- 键重复时后写覆盖先写，不报错；
- 用列表当键报错（不可变要求），元组可以；
- 复制字典同样是别名坑，真复制用 `dict(d)` 或 `d.copy()`（浅复制）。

## 项目对照

工具参数 `args` 是字典，模型输出解析后是字典，配置是字典。取参数用 `args.get("expr")` 并校验类型，就是第 1 周三层校验的一层。

## 本章自检

1. `d["x"]` 和 `d.get("x")` 键不存在时分别发生什么？什么时候用哪个？
2. 遍历字典的三种写法分别拿到什么？
3. `users[0]["tools"][1]` 怎么一层层读？
4. 字典复制为什么不能直接 `b = a`？

<details><summary>答案</summary>

1. 前者抛 KeyError，后者返回 None 或默认值。外部数据用 get，自有数据用 []。
2. items 键值对、keys 键、values 值。
3. users 是列表取第 0 个字典，再取 tools 列表，再取下标 1。
4. 别名共享同一字典，改 b 影响 a。用 dict()/copy()。

</details>
