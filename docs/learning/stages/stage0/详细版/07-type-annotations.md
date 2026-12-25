# 阶段 0-07 01-学习版：类型注解（清单 0.2）

02-复习版见 `../提炼版/07-type-annotations.md`。配套代码：`examples/stage0/07_type_annotations.py`。讲解与例子均为自写。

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

## 可选与默认值

```python
def greet(name: str, title: str | None = None) -> str:
    if title is None:
        return f"你好，{name}"
    return f"你好，{title} {name}"
```

有默认值的参数注解要包含 None 的可能，否则检查器会报。判断 None 用 `is None`，不用 `== None`。

## 项目对照

`AgentRequest.text: str`、`ToolCall.tool: str | None`、`args: dict`——请求与模型输出校验全靠注解驱动。第 1 周修的未知工具、缺字段返回 422，就是注解校验在工作。读项目代码先读签名，注解就是接口合同。

## 常见坑

- 以为注解会拦运行时错误：普通函数不会，框架里才会；
- `list` 不写元素类型：能跑，但检查器帮不上忙，写 `list[str]`；
- 返回值注解写了却某条路径忘 return：实际返回 None，和注解不符；
- 用 `Any` 逃避一切：等于没注解，只在真不确定时用。

## 本章自检

1. 普通函数传错类型会报错吗？FastAPI 里呢？
2. `list[str]`、`dict[str, int]`、`str | None` 分别什么意思？
3. 注解的三个读者是谁？
4. 判断 None 为什么用 is 不用 ==？

<details><summary>答案</summary>

1. 普通函数不报，注解不强制；FastAPI/Pydantic 按注解校验，错了 422。
2. 字符串列表；键字符串值整数的字典；字符串或 None。
3. 人、编辑器/检查器、框架。
4. is 比身份，None 全局只有一个；== 可能被对象重载误导。

</details>
