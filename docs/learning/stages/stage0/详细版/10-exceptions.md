# 阶段 0-10 01-学习版：异常处理（清单 0.5）

参考结构：《Python 编程：从入门到实践（第三版）》第 10 章。02-复习版见 `../提炼版/10-exceptions.md`。配套代码：`examples/stage0/10_exceptions.py`。讲解与例子均为自写。

## 为什么需要异常

外部输入、文件、网络都可能出问题：用户输字母当数字、文件不存在、模型返回格式不对。异常机制把「正常流程」和「出错处理」分开，不用每步都 if 检查返回值。

```python
try:
    age = int(input("年龄："))
except ValueError:
    print("请输入数字")
else:
    print(f"明年 {age + 1} 岁")
finally:
    print("处理结束")
```

`try` 放可能出错的代码；`except` 接住指定异常；`else` 没出错时跑；`finally` 无论如何都跑，适合关文件、释放连接、记日志。

## 接住对的异常

```python
try:
    result = data["key"] / count
except KeyError:
    print("缺字段")
except ZeroDivisionError:
    print("除数不能为零")
except (TypeError, ValueError) as e:
    print(f"数据不对：{e}")
```

**只接预料到的异常**。裸 `except:` 会吞掉拼写错误、逻辑 bug，程序表面没事、数据悄悄错，是最难查的一类问题。`as e` 拿到异常对象，`str(e)` 是信息，日志里带上它。

常见异常速查：`ValueError` 值不对（int("abc")）、`TypeError` 类型不对（"a"+1）、`KeyError` 键不存在、`IndexError` 下标越界、`FileNotFoundError`、`ZeroDivisionError`、`AttributeError` 对象没这个属性。

## 主动抛与自定义异常

```python
class ToolError(Exception):
    pass

def calculator(expr):
    if not expr.strip():
        raise ToolError("表达式不能为空")
    ...
```

参数不合法就 `raise`，让调用方决定怎么处理，比返回 None 或错误字符串更明确。自定义异常继承 Exception，名字说清是哪类错误，调用方可以精确接住它而不误伤其他异常。

## 冒泡

异常在当前函数没被接住，就沿调用栈往上冒泡到调用方，层层往上，直到被接住或到顶崩溃打印 traceback。所以可以在底层抛、在上层统一处理：项目里工具层抛 ToolError，接口层 except 后转成 HTTP 422+detail，就是这个结构。

## 习惯

- try 块尽量小，只包可能出错的那几行；
- except 里要么恢复、要么记录后重抛，不要 pass 假装没事；
- 错误信息写清什么错、哪个值，别只写「出错了」。

## 项目对照

第 1 周三层校验：参数校验抛错、工具执行 except 转 422、未知工具提前拦。后面调模型 API 时超时、限流、返回格式错都要靠异常分层处理。

## 本章自检

1. else 和 finally 分别什么时候跑？
2. 裸 except 为什么危险？
3. 底层抛异常、上层统一处理，靠的是什么机制？
4. 自定义异常为什么要继承 Exception 单独定义？

<details><summary>答案</summary>

1. else 没出错才跑，finally 无论如何都跑。
2. 吞掉编程错误，bug 被藏起来。
3. 异常沿调用栈冒泡。
4. 调用方能精确接住这类错误，不误伤其他异常。

</details>
