# 阶段 0-03 01-学习版：if 语句（清单 0.1）

参考结构：《Python 编程：从入门到实践（第三版）》第 5 章。02-复习版见 `../提炼版/03-if-statements.md`。配套代码：`examples/stage0/03_if_statements.py`。讲解与例子均为自写。

## 条件测试

if 的核心是条件表达式，结果只有 True 或 False：

```python
age = 20
age >= 18        # True
age == 20        # True，两个等号是比较，一个等号是赋值
age != 18        # True，不等于
name = "ada"
name == "Ada"    # False，字符串比较大小写敏感
name.lower() == "ada"   # True，先转小写再比
```

比较运算符：`==` 等于、`!=` 不等于、`<`、`<=`、`>`、`>=`。可以链式比较：`0 < age < 120`。

## and、or、not

```python
age >= 18 and age < 65     # 两边都真才真
age < 18 or age >= 65      # 任一边真就真
not age >= 18              # 取反
```

and/or 有**短路**特性：`False and ...` 不算右边，`True or ...` 不算右边。利用短路防报错：`lst and lst[0]`，列表为空时直接得空列表，不会越界。

## if / elif / else

```python
score = 85
if score >= 90:
    grade = "A"
elif score >= 80:
    grade = "B"
elif score >= 60:
    grade = "C"
else:
    grade = "D"
```

**elif 链只走第一个满足的分支**，后面的不再判断。所以条件顺序重要：从严到宽排，`score >= 60` 写在前面会把 85 分也截走。else 可省略，条件都不满足又没 else 就什么都不做。

独立 if 和 elif 链的区别：多个独立 if 每个都会判断，适合「多个条件可同时成立」；elif 链适合「互斥选一」。

## 真值与假值

Python 里不只有 True/False 能进 if：

- 假值：`False`、`None`、`0`、`0.0`、空字符串 `""`、空列表 `[]`、空字典 `{}`；
- 其余都是真值，包括 `"False"`（非空字符串）、`[0]`（非空列表）。

```python
tools = []
if tools:            # 空列表为假
    print("有工具")
else:
    print("没工具")
```

**空列表为假、非空为真**，判断容器有没有东西直接 `if lst:`，不要写 `if len(lst) > 0:`。但判断数字是不是 0 时写 `if x == 0:`，别用真值混淆「0」和「没值」；判断 None 用 `if x is None:`。

## in 判断成员

```python
banned = ["spam", "ads"]
if "spam" in banned:
    print("已屏蔽")
if "hello" not in banned:
    print("放行")
```

in 对列表、字符串、字典（查键）都适用。项目里判断工具名是否在注册表、用户输入是否含关键词都靠它。

## 三元表达式

```python
status = "成年" if age >= 18 else "未成年"
```

简单二选一时一行搞定。嵌套三元就别用了，写回 if/else。

## 常见坑

- `=` 和 `==` 混淆：if 里写 `=` 是语法错误（海象运算符 `:=` 是另一回事）；
- 缩进不一致：if 块靠缩进界定，混用空格和 Tab 会报错，统一 4 空格；
- elif 顺序写反导致分支永远走不到；
- 用 `== True`、`== False` 多此一举，直接 `if flag:` / `if not flag:`。

## 项目对照

项目里未知工具判断、空白输入拦截、mock 模式开关都是 if；工具名先 `strip().lower()` 再比较，避免大小写和空格导致误判。

## 本章自检

1. elif 链和多个独立 if 有什么区别？
2. `if []:`、`if [0]:`、`if "":`、`if "False":` 哪些走真分支？
3. `x = 0` 时 `if x:` 和 `if x is None:` 分别走哪边？
4. and/or 的短路是什么意思？举个防报错的例子。

<details><summary>答案</summary>

1. elif 只走第一个满足的，独立 if 每个都判断。
2. 只有 `[0]` 和 `"False"` 为真。
3. `if x:` 为假（0 是假值）；`x is None` 为假，x 是 0 不是 None。
4. 结果已定时不算右边。`lst and lst[0]` 空列表不越界。

</details>
