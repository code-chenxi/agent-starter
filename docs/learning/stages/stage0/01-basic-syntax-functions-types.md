# 阶段 0 第 1 次：基础语法、函数与类型注解（0.1、0.2）

配套代码：`examples/stage0/01_basic_syntax_functions_types.py`。先读本文，再运行代码对照输出；代码里标「先预测」的地方先猜再看。

## 1. 变量与基本类型

变量不用声明类型，赋值即创建，类型跟着值走。一行一句，不用分号，注释以 `#` 开头。

| 类型 | 写法 | 说明 |
|---|---|---|
| `str` | `"小明"` | 字符串，单双引号都行 |
| `int` | `28` | 整数，任意精度，不溢出 |
| `float` | `1.75` | 浮点数 |
| `bool` | `True` / `False` | 首字母大写；注意 bool 是 int 的子类，`True + 1 == 2` |
| `None` | `None` | 「没有值」，相当于其他语言的 null |

同一变量可以中途换类型，Python 不拦。这既灵活又容易埋坑——类型注解（第 8 节）就是给编辑器和框架看的约束说明。

## 2. 运算符

- 算术：`+ - * /`，其中 `/` 永远得到 float；`//` 整除、`%` 取余、`**` 乘方。
- 比较：`== != < <= > >=`，结果是 bool；可以连写 `1 < 2 < 3`。
- 逻辑：`and` / `or` / `not`（不是 `&&` / `||` / `!`）。
- 复合赋值：`count += 1` 等价于 `count = count + 1`，`-=`、`*=` 同理。

项目对照：计算器拒绝 `calc True+1`，正因为 bool 是 int 子类，不单独拦就会把 `True` 当 1 算出 2。

## 3. 字符串

- 下标从 0 开始，`-1` 是最后一个；切片 `text[5:]` 取从下标 5 到末尾，`text[:4]` 取前 4 个，区间不含终点。
- 常用方法：`strip()` 去两端空白、`startswith()` 判断前缀、`split()` 切成列表、`",".join(列表)` 拼回字符串、`len()` 长度。
- f-string：`f"{name} 今年 {age} 岁"`，花括号里放变量或表达式，拼字符串首选它，不要用 `+` 硬拼。

项目对照：`mock_llm` 用 `user_text.startswith("calc ")` 判断工具、用 `user_text[5:].strip()` 取表达式；请求校验用 `value.strip()` 后判空拦纯空白输入。

## 4. 容器：list、tuple、dict、set

| 容器 | 写法 | 特点 |
|---|---|---|
| list 列表 | `["calculator", "make_todo"]` | 有序可变，`append()` 追加，可切片 |
| tuple 元组 | `(3, 4)` | 有序不可变，表示固定一组值 |
| dict 字典 | `{"tool": "calculator", "args": {...}}` | 键→值；`d["tool"]` 取值，键不存在会报错；`d.get("x")` 取不到返回 None，更安全 |
| set 集合 | `{"python", "fastapi"}` | 自动去重，`in` 判断包含 |

项目对照：模型输出 `{"tool": ..., "args": {...}}` 就是嵌套字典；`TOOLS` 是「工具名→函数」的字典；`call.get("reply", "")` 用的就是 get 的默认值。

## 5. 条件判断

```python
if score >= 90:
    level = "优秀"
elif score >= 60:
    level = "及格"
else:
    level = "不及格"
```

- 靠缩进（4 个空格）分块，没有大括号；`if` / `elif` / `else` 行尾加冒号。
- 假值：`False`、`None`、`0`、`""`、`[]`、`{}` 都算假，其余算真。所以 `if not user_text:` 就能判空字符串。
- 一行版：`status = "及格" if score >= 60 else "不及格"`。

## 6. 循环

- `for tool in tools:` 直接遍历元素，不用下标。
- `range(3)` 产生 0、1、2；`enumerate(tools)` 同时给下标和元素；`call.items()` 遍历字典键值对。
- 列表推导式：`[n * n for n in range(5)]` 一行生成新列表，可带条件 `[n for n in range(10) if n % 2 == 0]`。
- `while` 条件为真一直跑，注意别写成死循环；`break` 结束整个循环，`continue` 跳过本轮。

项目对照：`agent_tools.py` 末尾的交互循环就是 `while True` + `break` 退出。

## 7. 函数

```python
def add(a, b):
    return a + b

x = add(2, 3)      # 5
```

- `def` 只是登记做法，**定义时不执行**函数体；调用时才跑，实参绑到形参上。
- `return` 把值交回调用者，能存变量、继续运算；`print` 只是显示到屏幕，程序拿不到那个值。**没写 return 的函数返回 None**——这是最常见的坑。
- 参数可以带默认值：`def make_todo(text, status="pending")`，不传就用默认值；调用时可按名字传：`make_todo("开会", status="done")`。
- `*numbers` 把任意多个位置参数收成元组，`**kwargs` 把任意多个关键字参数收成字典。项目里 `fn(**call["args"])` 就是把字典展开成关键字参数调用工具。
- 函数本身也是值，可以存进字典：`TOOLS = {"calculator": calculator}`，取出 `fn = TOOLS["calculator"]` 再 `fn(...)` 调用。Agent 的工具分发就是这个机制。
- 作用域：函数内定义的变量（含参数）外面看不到，出了函数就没了。

FastAPI 的每个接口本质都是一个函数，`return` 的字典被框架转成 JSON 返回——所以 return 和 print 的区别是地基。

## 8. 类型注解

```python
def calculator(expr: str) -> str:
    ...

def find_tool(name: str) -> str | None:   # 字符串或 None
    ...

def list_tools() -> list[str]:
    ...

def tool_args() -> dict[str, str]:
    ...
```

- 格式：`参数名: 类型`，`-> 返回类型`；`str | None` 表示二选一；`list[str]`、`dict[str, str]` 表示容器里装什么。
- 注解写给人、编辑器、FastAPI/Pydantic 看，**Python 运行时默认不强制**：给 `calculator(expr: str)` 传整数 123 照样运行，编辑器会标黄提醒。
- FastAPI/Pydantic 会按注解真正校验：请求字段类型不对、缺字段，直接返回 422。项目 `ToolCall.tool: str | None`、`AgentRequest.text: str` 就是这么工作的。

## 自测题

先自己答，再展开看答案。不懂的题号发给我，我展开讲。

1. `print(True + 1)` 输出什么？为什么项目计算器要单独拒绝 bool？
2. `text = "calc 12*8+5"`，`text[5:]` 和 `text[:4]` 分别是什么？
3. `call = {"tool": "calculator"}`，`call["args"]` 和 `call.get("args")` 有什么区别？
4. 函数只 `print` 不 `return`，调用者拿到什么？
5. `def f(x: int) -> int: return x`，调用 `f("abc")` 会报错吗？为什么在 FastAPI 接口里同样的写法却能拦住错误类型？

<details>
<summary>答案</summary>

1. 输出 `2`。bool 是 int 的子类，`True` 当 1 参与运算；不单独拒绝，`calc True+1` 就会算出 2 而不是报错。
2. `text[5:]` 是 `"12*8+5"`，`text[:4]` 是 `"calc"`。
3. `call["args"]` 键不存在直接抛 `KeyError`；`call.get("args")` 返回 `None`，还可以给默认值 `call.get("args", {})`。
4. `None`。print 只是显示，值没有交回调用者。
5. 不报错，注解运行时不强制，`"abc"` 原样返回。FastAPI/Pydantic 会读取注解并做校验，不合格返回 422——校验是框架做的，不是 Python 语言本身。

</details>

## 验收标准

- 能口头解释：定义≠调用、return≠print、没 return 返回 None。
- 能读懂项目里所有函数签名（含 `str | None`、`dict` 等注解）。
- 自测题 5 道能答对 4 道以上。

达到后告诉我，我在总清单勾掉 0.1、0.2，再推第 2 次（类与装饰器）的材料。
