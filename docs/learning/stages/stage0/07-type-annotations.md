# 阶段0 Python 学习 · 07：类型注解（清单 0.2）

参考：本篇在《Python编程：从入门到实践》中无对应章，是为项目（FastAPI / Pydantic）需要补充的内容，参考 Python 官方 typing 文档的公开脉络。配套代码：`python-lab/07-type-annotations/main.py`。本文为原创表述，例子自写。

## 本节目标

- 能给变量、参数、返回值写注解，读懂带注解的函数签名；
- 能写容器泛型 `list[str]`、`dict[str, int]`、`tuple[...]`、`set[str]`；
- 能用 `X | None`（Optional）表达可空，并正确判 None；
- 能用 Callable 注解「传进来的函数」参数；
- 能说清注解不强制的含义，以及框架为什么能靠注解做校验。

## 注解长什么样

```python
def calculator(expr: str) -> float:
    ...

name: str = "ada"
count: int = 0
tools: list[str] = ["calc", "search"]
args: dict[str, object] = {}
maybe: str | None = None
```

参数后冒号加类型，`->` 后是返回值类型，变量赋值前也能注解。`list[str]` 是泛型写法：列表里装字符串。`str | None` 表示字符串或 None（Python 3.10+ 写法）。

## 注解给谁看

**Python 运行时默认不强制注解**：`calculator(123)` 传整数照常运行，不报错。注解的读者有三个：

1. **人**：看签名就知道传什么、返回什么，不用读实现；
2. **编辑器/类型检查器**：传错类型标黄提醒，自动补全更准；
3. **框架**：FastAPI/Pydantic 读注解做校验，类型不对、缺字段返回 422。

第三点是重点：普通 Python 函数注解只是注释，FastAPI 里注解是**可执行规格**。`text: str` 写下去，框架就按它拦请求。

### 注解不强制：运行时到底发生了什么

```python
def add(a: int, b: int) -> int:
    return a + b

add(2, 3)        # 5
add("a", "b")    # 'ab'，注解写 int，传 str 照常跑，不报错
add(2, "b")      # TypeError，但这是 int+str 本身不合法，和注解无关
```

注解在运行时只是被存进函数的 `__annotations__` 字典里备查，解释器不拿它拦参数。所以「注解写错了程序照样跑」是正常现象，注解的价值在编辑器标黄、检查器报警、框架读取——不在运行时拦截。真要运行时校验，自己写 isinstance 判断，或交给 Pydantic 这类读注解的框架。

## 常用类型速查

| 注解 | 含义 |
|---|---|
| `str` / `int` / `float` / `bool` | 基本类型 |
| `list[str]` | 字符串列表 |
| `dict[str, int]` | 键字符串、值整数的字典 |
| `tuple[int, str]` | 固定位置的元组 |
| `set[str]` | 字符串集合 |
| `str \| None` | 字符串或 None |
| `object` | 任意类型（比 Any 更严格） |
| `Any` | 任意类型，不检查（少用） |

## 容器泛型：把元素类型也写清

```python
names: list[str] = ["ada", "bob"]              # 字符串列表
scores: dict[str, int] = {"ada": 90}           # 键字符串、值整数
point: tuple[int, int] = (200, 50)             # 固定两个位置，各是 int
tags: set[str] = {"python", "agent"}           # 字符串集合
history: list[dict[str, str]] = [              # 嵌套：字典列表
    {"role": "user", "content": "你好"},
]
pair: tuple[str, ...] = ("a", "b", "c")        # 任意多个字符串的元组
```

只写 `list` 不写元素类型，检查器就不知道里面装什么，`names[0].upper()` 这类补全和检查都帮不上。嵌套泛型从外往里读：`list[dict[str, str]]` 就是「列表，元素是键值都是字符串的字典」，正是对话历史的数据形态。`tuple[int, str]` 是定长定型，`tuple[str, ...]` 是不定长同型，两者别混。

## Callable 与 Optional：函数参数与可空

```python
from collections.abc import Callable

def apply_twice(fn: Callable[[int], int], value: int) -> int:
    return fn(fn(value))          # fn 是传进来的函数，注解写清它的签名

apply_twice(lambda x: x + 1, 10)  # 12

def find_tool(name: str) -> str | None:   # Optional：找到返回名字，找不到 None
    ...

from typing import Optional
def find_tool2(name: str) -> Optional[str]:  # 老写法，等价 str | None
    ...
```

`Callable[[参数类型...], 返回类型]` 注解函数参数，工具注册表、回调、排序 key 都是这种形态；不关心签名时可写 `Callable[..., int]`。`Optional[X]` 是 `X | None` 的老写法（typing 模块），新代码用 `|` 写法，读老代码认识即可。返回 Optional 的函数，调用处必须先判 None 再用，否则检查器标黄、运行时也可能 AttributeError。

## 可选与默认值

```python
def greet(name: str, title: str | None = None) -> str:
    if title is None:
        return f"你好，{name}"
    return f"你好，{title} {name}"
```

有默认值的参数注解要包含 None 的可能，否则检查器会报。判断 None 用 `is None`，不用 `== None`。

## 动手练习

配套代码：`python-lab/07-type-annotations/main.py`，先原样跑一遍，再按下面改。答案折叠在题后。

1. **预测题**：示例 `calculator(123)` 和 `add("a", "b")` 分别输出什么？为什么不报错？
2. **改法题**：给示例的 `list_tools`、`tool_args` 换成嵌套泛型：写一个返回 `list[dict[str, str]]` 的 `history()`，元素是 role/content 字典，并打印。
3. **改法题**：写 `def apply(fn: Callable[[str], str], text: str) -> str`，分别传 `str.upper` 和一个 lambda 调用，观察注解与实际传参的关系。
4. **预测题**：`find_tool("unknown")` 返回什么？如果直接对返回值调 `.upper()` 会怎样？怎么改才安全？

<details><summary>参考答案（先做再看）</summary>

1. `计算: 123` 和 `ab`。注解不强制，运行时不拦类型。
2. 返回 `[{"role": "user", "content": "你好"}]` 一类结构，注解从外往里读。
3. `str.upper` 传函数本身（不带括号）；lambda 同理。注解只是声明签名，运行时不核对。
4. 返回 None，`.upper()` 抛 AttributeError。先 `if result is not None:` 再用。

</details>

## 常见坑

- 以为注解会拦运行时错误：普通函数不会，框架里才会；
- 返回 `X | None` 却不判 None 直接用，运行时 AttributeError；
- `tuple[int, str]`（定长）与 `tuple[str, ...]`（不定长）混写；
- `list` 不写元素类型：能跑，但检查器帮不上忙，写 `list[str]`；
- 返回值注解写了却某条路径忘 return：实际返回 None，和注解不符；
- 用 `Any` 逃避一切：等于没注解，只在真不确定时用。

## 项目对照

`AgentRequest.text: str`、`ToolCall.tool: str | None`、`args: dict`——请求与模型输出校验全靠注解驱动。第 1 周修的未知工具、缺字段返回 422，就是注解校验在工作。读项目代码先读签名，注解就是接口合同。

## 小结

注解写在参数、变量、返回值上，运行时不强制，只是存档备查。它的读者是人、编辑器/检查器、框架三方，FastAPI/Pydantic 读注解做校验是重点。容器泛型把元素类型写清，嵌套从外往里读；`X | None`（Optional）表达可空、调用处先判 None；Callable 注解函数参数。读项目代码先读签名，注解就是接口合同。

## 本章自检

1. 普通函数传错类型会报错吗？FastAPI 里呢？
2. `list[str]`、`dict[str, int]`、`str | None` 分别什么意思？
3. 注解的三个读者是谁？
4. 判断 None 为什么用 is 不用 ==？
5. `list[dict[str, str]]` 怎么读？`tuple[int, str]` 和 `tuple[str, ...]` 有什么区别？
6. `Callable[[int], int]` 是什么意思？Optional 和 `X | None` 是什么关系？
7. 注解运行时存在哪里？为什么传错类型不报错、框架里却能拦？

<details><summary>答案</summary>

1. 普通函数不报，注解不强制；FastAPI/Pydantic 按注解校验，错了 422。
2. 字符串列表；键字符串值整数的字典；字符串或 None。
3. 人、编辑器/检查器、框架。
4. is 比身份，None 全局只有一个；== 可能被对象重载误导。
5. 列表，元素是键值皆字符串的字典。前者定长定型两个位置，后者不定长同型。
6. 接收一个 int、返回 int 的函数。Optional[X] 是 X | None 的老写法，等价。
7. 存在 `__annotations__` 里备查，解释器不拦截；框架主动读取注解并按它校验。

</details>
