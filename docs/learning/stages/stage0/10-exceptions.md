# 阶段0 Python 学习 · 10：异常处理（清单 0.5）

参考：《流畅的 Python》对异常着墨较少，本篇以 Python 官方文档（教程的「错误和异常」与 `contextlib` 等章节）为主，脉络与之对应。配套代码：`python-lab/10-exceptions/main.py`。讲解与例子均为原创表述，不照抄原文。

## 本节目标

- 分清 try / except / else / finally 各自什么时候跑。
- 只接预料到的异常，知道裸 `except:` 为什么危险。
- 用 `raise ... from ...` 做异常链，知道何时用 `from None` 抑制上下文。
- 定义带层级的自定义异常，让调用方能精确接住。
- 理解异常冒泡，能在底层抛、上层统一处理。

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

## else 与 finally：时机要分清

四个子句的执行时机：

- `try`：放可能出错的代码，尽量只包那几行。
- `except`：try 里抛了匹配的异常才跑，按顺序逐个匹配，命中一个就不再看后面的。
- `else`：**try 没抛异常时**才跑。把「成功后才做的事」放 else，而不是 try 里，好处是 else 里的代码若出错，不会被自己的 except 误接——错误归属更清楚。
- `finally`：**无论如何都跑**——成功、抛异常、甚至 try 里 `return`/`break`/`continue`，finally 都先执行完才真正离开。适合关文件、释放连接、记日志（不过资源释放更推荐下一章的 `with`）。

两个细节：

- finally 里写 `return` 会**吞掉**正在传播的异常并覆盖 try 的返回值，极易埋雷，不要这么写。
- except 的匹配顺序：子类异常要写在父类前面。例如 `FileNotFoundError` 是 `OSError` 的子类，先写 `except OSError` 后面的 `except FileNotFoundError` 永远轮不到。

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

**只接预料到的异常**。裸 `except:` 会吞掉拼写错误、逻辑 bug，甚至 `KeyboardInterrupt`（Ctrl+C）和 `SystemExit`，程序表面没事、数据悄悄错，是最难查的一类问题。实在要兜底也写 `except Exception`——它不含键盘中断那类 `BaseException`。`as e` 拿到异常对象，`str(e)` 是信息，日志里带上它；注意 `e` 在 except 块结束后会被自动删除，别指望块外还能用。

常见异常速查：`ValueError` 值不对（int("abc")）、`TypeError` 类型不对（"a"+1）、`KeyError` 键不存在、`IndexError` 下标越界、`FileNotFoundError`、`ZeroDivisionError`、`AttributeError` 对象没这个属性。

心态上 Python 偏向「先做，出错再处理」（EAFP），而不是「每步先检查」（LBYL）：直接 `data["key"]` 接 KeyError，往往比先 `if "key" in data` 更简洁，也避免检查与使用之间状态变化的竞态。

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

再进一步可以做**异常层级**：定义一个基类，下面挂具体子类，调用方既能接大类统一处理，也能接小类分别处理。还可以给异常带结构化字段，而不只是消息字符串：

```python
class ToolError(Exception):
    """工具层错误基类。"""

class ToolInputError(ToolError):
    def __init__(self, field, message):
        super().__init__(f"{field}: {message}")
        self.field = field          # 调用方能拿到是哪个字段错了

class ToolTimeoutError(ToolError):
    pass

try:
    raise ToolInputError("expr", "不能为空")
except ToolError as e:              # 接基类，子类都进来
    print(e, getattr(e, "field", None))
```

## 异常链：raise from 与上下文抑制

在 except 里处理时抛出新异常，Python 会自动把原异常记为新异常的**上下文**（`__context__`），traceback 里显示「During handling of the above exception, another exception occurred」。这对排查有用，但有时你想明确表达「新异常是**由**原异常引起的」，或者反过来想把底层细节藏起来：

```python
def load_config(text):
    try:
        return int(text)
    except ValueError as e:
        raise ToolError("配置不是数字") from e     # 显式链：__cause__ = e
```

- `raise X from e`：显式因果链，traceback 显示「The above exception was the direct cause of...」，`__cause__` 指向原异常。底层异常翻译成业务异常时用它，既给上层干净的类型，又保留根因。
- `raise X from None`：**抑制上下文**，traceback 只显示新异常，不展示原异常。面向用户的报错不想暴露内部细节时用它（注意只是不显示，`__context__` 还在）。
- 在 except 里裸 `raise`（不带参数）：原样重抛当前异常，保留完整 traceback。记录日志后想继续往上抛就用它，别写 `raise e`，那会多绕一层、traceback 变样。

另一种「抑制」是明确表示某异常可以忽略：`contextlib.suppress(FileNotFoundError)` 包住代码块，抛了指定异常直接吞掉——语义比 try/except/pass 更清楚，下一章细讲。

## 冒泡

异常在当前函数没被接住，就沿调用栈往上冒泡到调用方，层层往上，直到被接住或到顶崩溃打印 traceback。所以可以在底层抛、在上层统一处理：项目里工具层抛 ToolError，接口层 except 后转成 HTTP 422+detail，就是这个结构。

读 traceback 的方法：**从最后一行看起**——异常类型和消息在最后，往上是调用链，最上面是入口。链式异常则先看最外层结论，再看根因。

## 习惯

- try 块尽量小，只包可能出错的那几行；
- except 里要么恢复、要么记录后重抛，不要 pass 假装没事；
- 错误信息写清什么错、哪个值，别只写「出错了」。

## 动手练习

打开 `python-lab/10-exceptions/main.py`，先跑一遍，再改：

1. 观察 else / finally 的打印顺序：分别喂正常、空表达式、除零三种输入，确认 else 只在成功时跑、finally 每次都跑。
2. 把 `raise ToolError(...) from e` 改成 `from None`，故意触发后看 traceback 显示有何不同（可临时去掉外层 except 让它崩出来）。
3. 新增一个 `ToolTimeoutError` 子类并在某条路径抛出，验证 `except ToolError` 能接住它、`except ToolInputError` 接不住。
4. 把某个 except 改成裸 `except:`，在 try 里故意写错变量名，体会 bug 被吞掉的感觉，然后改回去。

## 常见坑

- **裸 except / except Exception 后 pass**：bug 被藏起来，数据悄悄错。
- **except 顺序写反**：父类在前，子类分支永远走不到。
- **finally 里 return**：吞异常、覆盖返回值，排查时一头雾水。
- **用异常做正常流程控制**：比如靠抛异常跳出多层循环——偶尔可以，但别把「找不到」这种正常情况都做成异常，`dict.get` 能解决就别 try。
- **raise e 代替裸 raise**：traceback 多一层误导信息；重抛就用裸 `raise`。
- **错误信息没上下文**：只写「失败了」，日志里看不出哪个值、哪一步。把关键参数带进消息。

## 项目对照

第 1 周三层校验：参数校验抛错、工具执行 except 转 422、未知工具提前拦。后面调模型 API 时超时、限流、返回格式错都要靠异常分层处理：底层把 SDK 的异常用 `raise ... from e` 翻译成自己的 ToolError 子类，上层统一转 HTTP 状态码。

## 小结

try 包风险代码，except 接预料中的异常，else 放成功路径，finally 做必达清理（但别在里面 return）。自定义异常做层级、带字段；`raise from` 显式串因果，`from None` 藏细节，裸 `raise` 原样重抛。异常沿调用栈冒泡，支持底层抛、上层统一处理。

## 本章自检

1. else 和 finally 分别什么时候跑？try 里 return 时 finally 跑吗？
2. 裸 except 为什么危险？兜底应该写什么？
3. 底层抛异常、上层统一处理，靠的是什么机制？
4. 自定义异常为什么要继承 Exception 单独定义？做层级有什么好处？
5. `raise X from e`、`raise X from None`、裸 `raise` 各用在什么场景？

<details><summary>答案</summary>

1. else 没出错才跑，finally 无论如何都跑；return 前也会先跑 finally。
2. 吞掉编程错误乃至 Ctrl+C，bug 被藏起来；兜底写 `except Exception`。
3. 异常沿调用栈冒泡。
4. 调用方能精确接住这类错误，不误伤其他异常；层级让调用方可选接大类或小类。
5. `from e` 显式标注因果保留根因；`from None` 抑制上下文只显示新异常；裸 `raise` 记录后原样重抛。

</details>
