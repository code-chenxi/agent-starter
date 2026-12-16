# 阶段 0-07：类型注解（清单 0.2）

书中未覆盖，为 FastAPI/Pydantic 打底。配套代码：`examples/stage0/07_type_annotations.py`。

## 写法

```python
def calculator(expr: str) -> str: ...
def find_tool(name: str) -> str | None: ...   # 字符串或 None
def list_tools() -> list[str]: ...
def tool_args() -> dict[str, str]: ...
def greet(name: str) -> None: ...            # 无返回值
count: int = 0                               # 变量也能注解
```

格式：`参数名: 类型`，`-> 返回类型`；`X | None` 表示二选一；`list[str]`、`dict[str, str]` 表示容器元素类型。

## 注解给谁看

**Python 运行时默认不强制注解**：`calculator(expr: str)` 传整数照常运行。注解的读者是人（看签名就懂）、编辑器（标黄提醒传错类型）、框架（FastAPI/Pydantic 读注解做校验，类型不对、缺字段返回 422）。

项目对照：`AgentRequest.text: str`、`ToolCall.tool: str | None`、`args: dict`，请求与模型输出校验全靠这些注解驱动；第 1 周修的未知工具、缺字段问题就是注解校验在工作。

## 自测题

1. `def f(x: int) -> int: return x`，`f("abc")` 报错吗？
2. `str | None` 是什么意思？项目里哪用到了？
3. 注解既然不强制，为什么还要写？

<details><summary>答案</summary>

1. 不报错，原样返回 "abc"，编辑器会提醒。
2. 字符串或 None。`ToolCall.tool`：模型可能不调工具，此时 tool 为 None。
3. 给人看懂签名、给编辑器检查、给 FastAPI/Pydantic 做真正的运行时校验。

</details>

## 第 1 次验收（01–07 合并）

- 能口头解释：变量与类型、列表复制坑、elif 与独立 if、dict get、while 退出方式、return≠print、注解不强制但框架强制。
- 能读懂项目里所有函数签名。
- 各篇自测题合计答对八成以上。

达到后告诉我，我在总清单勾掉 0.1、0.2，再推第 2 次（类与装饰器）。
