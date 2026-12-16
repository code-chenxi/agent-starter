# 阶段 0-06：函数（清单 0.1）

参考结构：《从入门到实践》第 8 章。配套代码：`examples/stage0/06_functions.py`。

## 定义与调用

```python
def greet_user(username):
    """显示简单的问候语。"""
    print(f"Hello, {username.title()}!")

greet_user("jesse")
```

**`def` 登记做法、定义时不执行**；调用才跑。`username` 是形参（定义里的占位），`"jesse"` 是实参（调用时传的值）。函数体第一行的三引号字符串是文档字符串，写清函数做什么。

为什么用函数：同一任务多处要用时只写一份，改一处全生效；程序拆成小函数后更好读、好测、好修。

## 参数传递

- 位置实参：按顺序对应，顺序错了结果就错（书中仓鼠例子）。
- 关键字实参：`describe_pet(pet_name="harry", animal_type="hamster")` 按名字对应，顺序无所谓，可读性更好。
- 默认值：`def describe_pet(pet_name, animal_type="dog")`，有默认值的参数必须放在必选参数后面；可选信息常用 `None` 或空字符串作默认，函数内判断是否提供。
- 实参个数不对会抛 TypeError，traceback 会指出缺哪个形参。

## 返回值

`return` 把值交回调用者，可存变量、继续运算；**只 `print` 不 return 的函数返回 `None`**。可以返回字典等复杂结构，可选字段先给 None、有值再加。FastAPI 接口函数 return 的字典会被框架转成 JSON——return 与 print 的区别是地基。

## 传递列表

**函数内对列表的修改会影响原列表**（传的是同一份数据）。不想动原列表就传副本 `print_models(designs[:], completed)`。除非有理由，默认传原列表省时间和内存，要保护原数据时才传副本。

## 任意数量实参

- `*toppings`：任意多个位置实参收成元组；通用名 `*args`。
- `**user_info`：任意多个关键字实参收成字典；通用名 `**kwargs`。
- 混合时顺序：必选参数在前，`*args` 收剩余位置实参。

项目对照：`fn(**call["args"])` 是把字典展开成关键字实参调用工具；`TOOLS = {"calculator": calculator}` 把函数存进字典按名字分发，函数本身也是值。

## 作用域与风格

**函数内变量（含参数）是局部的**，外面看不到。函数名用描述性蛇形命名；每个函数只做一件事（单一职责）；行长控制在合理范围。模块导入（把函数放独立文件再 import）在清单 0.9 展开。

## 自测题

1. 形参和实参区别？
2. 只 print 不 return 的函数，调用者拿到什么？
3. 有默认值的参数为什么必须放在后面？
4. `def f(*args, **kwargs)`，`f(1, 2, x=3)` 时 args、kwargs 分别是什么？
5. 函数内 `lst.append(1)`，外面的原列表变不变？怎么避免？

<details><summary>答案</summary>

1. 形参是定义里的占位名，实参是调用时传入的实际值。
2. None。
3. 位置实参按顺序对应，默认值参数在前会让调用者无法判断传的是哪个，Python 直接禁止。
4. args 是元组 `(1, 2)`，kwargs 是字典 `{"x": 3}`。
5. 变，传的是同一份数据。传副本 `f(lst[:])` 避免。

</details>
