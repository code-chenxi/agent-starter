# 阶段 0-06 01-学习版：函数（清单 0.1）

参考结构：《Python 编程：从入门到实践（第三版）》第 8 章。02-复习版见 `../提炼版/06-functions.md`。配套代码：`examples/stage0/06_functions.py`。讲解与例子均为自写。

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

有默认值的参数必须排在没默认值的后面。默认值不要用可变对象（列表/字典），会在多次调用间共享，是经典坑，用 None 占位、函数内再建。

## 返回值

```python
def add(a, b):
    return a + b

result = add(2, 3)     # 5
```

**return 把值交回调用处**，函数到 return 立刻结束。只 print 不 return 的函数返回 None——print 是给人看的，return 是给程序用的，混淆这两者是新手第一大坑。返回多个值靠元组解包：`return name, age`，调用处 `n, a = f()`。提前 return 做守卫：参数不合法先 return 错误，主体逻辑不用层层嵌套。

## 任意数量参数

```python
def make_pizza(*toppings):        # *args：多余位置参数收成元组
    print(toppings)

def build_profile(**info):        # **kwargs：多余关键字参数收成字典
    print(info)

make_pizza("cheese", "ham")
build_profile(name="ada", age=28)
```

顺序固定：普通参数、*args、关键字参数、**kwargs。框架代码里 **kwargs 常见，表示「其他参数原样收下」。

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

## 函数设计习惯

- 一个函数只做一件事，名字能说清；
- 参数越少越好，超过 4 个考虑打包成字典或对象；
- 有返回值就别顺带 print，交给调用处决定怎么展示；
- 先写 docstring 再写实现，想不清用途说明拆得不对。

## 项目对照

项目每个工具就是一个函数，注册表把名字映射到函数；mock_llm、calculator 的签名就是函数设计：参数进、结果出、错误抛异常。

## 本章自检

1. print 和 return 的区别？只 print 的函数返回什么？
2. 默认参数为什么不能用空列表？
3. 函数内改列表为什么影响外面？怎么避免？
4. *args 和 **kwargs 分别收什么？

<details><summary>答案</summary>

1. print 给人看，return 给程序用。返回 None。
2. 默认列表在多次调用间共享，会累积。用 None 占位。
3. 传的是同一份可变对象。传副本 lst[:]。
4. *args 收位置参数成元组，**kwargs 收关键字参数成字典。

</details>
