# 阶段 0-09：装饰器原理（清单 0.4）

02-复习版。01-学习版见 `../详细版/09-decorators.md`。配套代码：`examples/stage0/09_decorators.py`。

- **函数是一等公民**：能赋值给变量、能当参数传、能在函数里定义并返回。
- **装饰器是接收函数、返回新函数的函数**，在不改原函数代码的前提下加行为（计时、日志、重试、权限）。
- `@decorator` 语法糖等价于 `f = decorator(f)`，定义时就执行包装。
- 包装函数用 `*args, **kwargs` 收任意参数，调原函数后返回其结果，别忘了 return。
- `@functools.wraps(func)` 保留原函数名和文档，不加的话 `__name__` 变成 wrapper。
- 带参数的装饰器多一层：`@repeat(3)` 先调用 repeat(3) 得到装饰器，再包装。
- 多个装饰器从下往上应用：离函数最近的先包。
- 项目对照：FastAPI 的 `@app.post("/chat")` 就是装饰器，把函数登记成路由；`@property`、`@staticmethod` 也是。

## 自测题

1. `@deco` 等价于什么？
2. 包装函数为什么要 *args, **kwargs 并 return？
3. wraps 不加有什么问题？

<details><summary>答案</summary>

1. `f = deco(f)`。
2. 适配任意签名并把原函数结果交回去。
3. 函数名和文档变成 wrapper，调试和框架识别出问题。

</details>
