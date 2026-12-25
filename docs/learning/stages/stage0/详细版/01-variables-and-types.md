# 阶段 0-01 01-学习版：变量和简单的数据类型（清单 0.1）

参考结构：《Python 编程：从入门到实践（第三版）》第 2 章。本文件是01-学习版，逐节展开讲解；02-复习版见 `../提炼版/01-variables-and-types.md`。配套代码：`examples/stage0/01_variables_and_types.py`。讲解与例子均为自写，不照搬原书文字与练习。

## 2.1 变量

### 第一个变量

```python
message = "Hello Python world!"
print(message)
```

运行结果是 `Hello Python world!`。这一行做了两件事：把字符串 `"Hello Python world!"` 存进变量 `message`，再把变量的值打印出来。变量的价值在于**给值起名字**：之后想用这段文字，写 `message` 就行，不用重打一遍；想改内容，改赋值处一处即可。

### 重新赋值

```python
message = "Hello Python world!"
print(message)
message = "Hello Python Crash Course world!"
print(message)
```

输出两行不同的文字。**重新赋值旧值就被替换**，变量永远只保存最新一次赋的值。理解模型：变量是贴在值上的标签，重新赋值是把标签撕下来贴到新值上，所以变量换类型也合法：

```python
x = 3
x = "hello"   # 合法，标签换到字符串上
```

### 命名规则与习惯

硬规则（违反直接报错）：

- 只能含字母、数字、下划线；
- **不能以数字开头**：`name1` 合法，`1name` 语法错误；
- 不能用关键字：`class`、`for`、`if`、`return`、`True`、`None` 等是语言保留词。

软习惯（不报错，但影响可读性）：

- **蛇形命名法**：小写单词加下划线，如 `user_name`、`max_retry_count`；
- 名字要有含义：`user_name` 一看就懂，`x1`、`data2` 过两天自己都认不出；
- 简写适度：`msg` 表示 message 可以接受，拼音不要用（容易歧义）；
- 中文变量名语法合法但不要用，切换输入法麻烦；
- **全大写视为常量**：`MAX_RETRIES = 3`，只是约定，Python 不强制。

### 赋值写法大全

```python
x = 3                  # 基本赋值
x = y = z = 0          # 链式赋值：三个变量同一个值
a, b = 1, 2            # 解包赋值：一一对应，个数必须一致
a, b = b, a            # 交换，不用临时变量
count = 0
count += 1             # 复合赋值 = count = count + 1；-=、*=、/= 同理
count: int = 0         # 带类型注解（07 篇展开）
```

解包在函数返回多个值时最常用：`name, age = get_user()`。个数对不上抛 `ValueError`。

### 变量与值的关系

- 不可变类型（int、str、tuple）：`b = a` 后改 b 不影响 a；
- 可变类型（list、dict）：`b = a` 是两个标签贴同一份数据，`b.append(1)` 后 a 也变，真复制用 `a[:]`（02 篇展开）；
- `type(x)` 看类型，`isinstance(x, int)` 判断类型。注意 **bool 是 int 子类**，`isinstance(True, int)` 为 True，项目计算器为此单独拒绝 bool；
- `del x` 删除变量，之后再用抛 `NameError`；
- 函数内定义的变量外面看不到（06 篇展开）。

### 报错怎么看：traceback

```python
message = "Hello Python world!"
print(mesage)   # 拼写错误
```

报错最后一行是 `NameError: name 'mesage' is not defined`。这份报告叫 traceback（回溯）。读法：**从最后一行看起**，它写明错误类型和原因；往上看能找到出错文件和行号。报错不是失败，是解释器在告诉你哪里对不上，先读它再改代码。

## 2.2 字符串

字符串就是一串字符，用引号包起来。单引号、双引号都可以，关键是内部含引号时换另一种：

```python
"It's a string."        # 内部有撇号，外层用双引号
'He said "hello".'     # 内部有双引号，外层用单引号
```

用单引号包 `'It's'` 会被误认为字符串在撇号处结束，抛 `SyntaxError`，这是新手最常见的语法错误。三引号 `"""..."""` 写多行字符串，换行原样保留，常用于长文本和文档字符串。

### 方法：改变大小写

```python
name = "ada lovelace"
print(name.title())   # Ada Lovelace，每词首字母大写
print(name.upper())   # ADA LOVELACE
print(name.lower())   # ada lovelace
print(name)           # ada lovelace，原样
```

**方法是特殊的函数**，用点号调用在值上。关键点：**方法不改变原字符串**，它返回一个新字符串。想保存结果必须重新赋值：`name = name.title()`。忘记赋值、直接调用方法然后打印原变量，是最常见的「怎么没生效」。

### f-string：拼接字符串

```python
first_name = "ada"
last_name = "lovelace"
full_name = f"{first_name} {last_name}"
print(f"Hello, {full_name.title()}!")
```

字符串前加 `f`，`{}` 里放变量或表达式，运行时求值填进去。数字自动转文字，不用手动 `str()`。`{}` 里冒号后是格式说明：`.2f` 两位小数、`%` 百分比、`05d` 补零、对齐等，全表见02-复习版。没有 `f` 前缀时 `{}` 只是普通字符。项目里 `f"工具执行失败: {e}"` 就是这个用法。

### 空白：制表符、换行与删除

```python
print("Languages:\n\tPython\n\tC\n\tJavaScript")
```

`\t` 是制表符（缩进一格），`\n` 是换行符。它们属于转义字符家族。

删除空白的方法：`strip()` 两头都删，`lstrip()` 删左边，`rstrip()` 删右边。同样**不改原串**，要保存就重新赋值。实际用途：用户输入、文件读入的内容常带多余空白，比较前先 strip，项目里请求校验就是 `strip()` 后判空拦纯空白。

### 删除前后缀

```python
url = "https://example.com"
print(url.removeprefix("https://"))   # example.com
print(url.removesuffix(".com"))       # https://example
```

`removeprefix()` / `removesuffix()` 只删匹配到的那一段，不匹配就原样返回，同样不改原串。

### 切片（超出原书，项目要用）

```python
text = "calc 12*8+5"
text[:4]    # "calc"
text[5:]    # "12*8+5"
text[5:9]   # "12*8"，含头不含尾
```

下标从 0 开始，`-1` 是最后一个，区间**含头不含尾**。项目里 `user_text[5:].strip()` 就是切掉 `calc ` 前缀取表达式。

## 2.3 数

### 整数与浮点数

```python
2 + 3      # 5
3 - 2      # 1
2 * 3      # 6
3 / 2      # 1.5，除法永远得到 float
3 ** 2     # 9，乘方
10 // 3    # 3，整除
10 % 3     # 1，取余
```

**运算顺序**和数学一致：括号最优先，其次乘方、乘除、加减。`(2 + 3) * 4` 是 20，`2 + 3 * 4` 是 14。不确定就加括号，明确胜于隐晦。

只要运算中有 float，结果就是 float：`4 / 2` 是 `2.0` 不是 `2`。int 任意精度，多大都不会溢出。

### 浮点误差

```python
0.1 + 0.2            # 0.30000000000000004
0.1 + 0.2 == 0.3     # False
```

这是二进制浮点表示小数的正常现象，所有语言都这样。比较浮点数不要用 `==` 硬比，用容差：`abs(a - b) < 1e-9`。

### 数字写法

- 大数字下划线分隔：`1_000_000`，读数方便，值不变；
- 多重赋值：`x, y, z = 0, 0, 0`；
- 常量全大写：`MAX_CONNECTIONS = 5000`；
- bool 只有 `True` / `False`，且是 int 子类，`True + 1 == 2`；
- `None` 表示没有值。

项目对照：计算器单独拒绝 bool（不拦就会把 True 当 1），拒绝非有限值（`1e999` 会变成 inf）。

### 类型转换

```python
int("42")      # 42
float("3.5")   # 3.5
str(42)        # "42"
int("abc")     # ValueError
```

字符串和数字不能直接 `+`，要么先 `str()` 转换，要么用 f-string。`input()` 拿到的永远是字符串，算数前必须转换（05 篇）。

## 2.4 注释

```python
# 这是注释，解释器会跳过
print("hello")   # 行尾注释也可以
```

注释写**为什么**，不复述代码在做什么：`# 拒绝 bool，因为它会被当成 1` 有价值，`# 把 x 加一` 没价值。编辑器选中多行按 Ctrl+/ 批量注释。

## 2.5 Python 之禅

终端运行 `import this` 打印 Python 之禅（The Zen of Python），是语言的设计哲学。先记三条：**优美胜于丑陋、明确胜于隐晦、简单胜于复杂**。写代码拿不准时，用这三条判断哪种写法更好。

## 本章自检

1. `name = "ada"` 后执行 `name.upper()` 再 `print(name)`，输出什么？为什么？
2. `x = y = 0` 和 `x, y = 0, 0` 有什么区别？对列表用链式赋值有什么坑？
3. `'It's'` 为什么报错？怎么改？
4. `3 / 2`、`3 // 2`、`3 % 2` 分别是什么？
5. 为什么 `0.1 + 0.2 == 0.3` 是 False？实际代码里怎么比较浮点数？
6. `text = "calc 1+1"`，`text[5:]` 是什么？切片为什么含头不含尾？

<details><summary>答案</summary>

1. `ada`。方法不改原串，没重新赋值结果就丢了。
2. 前者两个变量指向同一个值，后者各赋一个。对列表链式赋值会让两个变量共享同一列表，改一个影响另一个。
3. 单引号被误认为字符串结束。改双引号包：`"It's"`。
4. `1.5`、`1`、`1`。
5. 二进制浮点表示误差。用容差 `abs(a - b) < 1e-9`。
6. `"1+1"`。长度好算（终点减起点），相邻切片拼接不重不漏。

</details>
