# 阶段 0-10：异常处理（清单 0.5）

02-复习版。01-学习版见 `../详细版/10-exceptions.md`。配套代码：`examples/stage0/10_exceptions.py`。

- `try` 放可能出错的代码，`except` 接住指定异常，`else` 没出错时跑，`finally` 无论如何都跑（关文件、释放连接）。
- **只接你预料到的异常**，别裸 `except:` 吞掉一切，bug 会被藏起来。
- 常见异常：`ValueError` 值不对、`TypeError` 类型不对、`KeyError` 键不存在、`IndexError` 越界、`FileNotFoundError` 文件不存在、`ZeroDivisionError` 除零。
- `except ValueError as e:` 拿到异常对象，`str(e)` 是错误信息。
- `raise ValueError("说明")` 主动抛；自定义异常继承 Exception，如 `class ToolError(Exception)`。
- 异常会沿调用栈往上冒泡，直到被接住；没人接程序崩溃并打印 traceback。
- 项目对照：工具执行失败统一转 422+detail，靠的就是 except 接住再 raise HTTPException。

## 自测题

1. else 和 finally 区别？
2. 为什么不能裸 except？
3. 异常没人接会怎样？

<details><summary>答案</summary>

1. else 没出错才跑，finally 无论如何都跑。
2. 会吞掉编程错误，问题被藏起来难排查。
3. 沿调用栈冒泡到顶，程序崩溃打印 traceback。

</details>
