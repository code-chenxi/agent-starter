# 阶段0 Python 学习 · 11：上下文管理器 with（清单 0.6）

参考：《流畅的 Python》上下文管理器与 else 块对应主题的脉络。配套代码：`python-lab/11-context-managers/main.py`。讲解与例子均为原创表述，不照抄原书。

## 本节目标

- 说清 `__enter__` / `__exit__` 的调用时机与返回值语义。
- 用类和 `@contextmanager` 两种方式自己写上下文管理器。
- 会用 `contextlib.suppress`、`ExitStack` 处理忽略异常与动态数量的资源。
- 一行 `with` 开多个资源，知道退出顺序。
- 分清 try / for / while 后面 else 的含义。

## 问题：资源要释放

文件打开要关、连接要还、锁要解。手动写容易忘，中途报错更忘：

```python
f = open("a.txt")
data = f.read()   # 这里报错，下一行关文件就执行不到
f.close()
```

`with` 解决它：

```python
with open("a.txt", encoding="utf-8") as f:
    data = f.read()
# 出了缩进块，文件自动关闭，报错也关
```

## 原理：`__enter__` 与 `__exit__` 的返回值语义

能进 with 的对象实现了两个特殊方法，合称上下文管理协议：

- `__enter__(self)`：进入块时调用，**返回值赋给 as 后的变量**。注意 as 拿到的不一定是对象本身——比如 `open` 的 `__enter__` 返回文件对象本身，而有些管理器的 `__enter__` 返回别的东西（如数据库连接返回游标）。没写 as 就丢弃返回值，只用进出副作用。
- `__exit__(self, exc_type, exc_value, traceback)`：退出块时调用，负责清理，**无论正常结束还是抛异常都会执行**。三个参数描述块里发生的异常：正常结束时全是 `None`，抛了异常时分别是异常类型、异常实例、traceback 对象，管理器可以据此决定怎么清理（如事务：没异常 commit，有异常 rollback）。
- `__exit__` 的**返回值决定异常去留**：返回真值（True）表示「异常我处理了，吞掉它」，程序继续往下跑；返回假值（False 或 None，默认）表示不处理，异常继续往上冒泡。一般返回 False，只有明确要抑制某类异常的管理器才返回 True。

自己写一个计时器：

```python
import time
class Timer:
    def __enter__(self):
        self.start = time.time()
        return self
    def __exit__(self, exc_type, exc_value, traceback):
        print(f"耗时 {time.time()-self.start:.3f}s")
        return False          # 不吞异常

with Timer():
    time.sleep(0.05)
```

## @contextmanager 简写

用生成器写更短，`contextlib.contextmanager` 把一个只 yield 一次的生成器函数变成上下文管理器工厂：

```python
from contextlib import contextmanager

@contextmanager
def timer():
    start = time.time()
    try:
        yield                 # yield 的值给 as 变量
    finally:
        print(f"耗时 {time.time()-start:.3f}s")
```

yield 是分界：之前是进入逻辑（相当于 `__enter__`），之后是退出清理（相当于 `__exit__`）；try/finally 保证报错也清理。这是生成器（清单 0.7）和装饰器（0.4）的合体。

细节：块里抛异常时，异常会在 yield 处被重新抛出（throw 进生成器），所以能在 except 里接住它——接住不重抛就等于吞掉异常（相当于 `__exit__` 返回 True），接不住或重抛则继续冒泡。只想清理不想管异常就用 try/finally。还有一条硬规矩：**只能 yield 一次**，yield 两次或一次都不 yield，退出时都会报错。

`@contextmanager` 装饰出的管理器还能当装饰器用（`@timer()` 包整个函数），因为它底层继承了 `ContextDecorator`；类版想兼用就继承 `contextlib.ContextDecorator`。

## suppress：明确忽略某类异常

```python
from contextlib import suppress
import os

with suppress(FileNotFoundError):
    os.remove("可能不存在.txt")    # 不存在就算了，不报错
```

`suppress` 就是把「try/except 某异常: pass」写成声明式：一眼看出忽略什么、忽略范围多大。只忽略预料中的具体异常，别 `suppress(Exception)` 一把梭，那和裸 except 一样藏 bug。上一章提到的上下文抑制（`raise ... from None`）管的是 traceback 显示，`suppress` 管的是异常本身，两者别混。

## ExitStack：资源数量运行时才知道

多个资源一行开：`with open(a) as fa, open(b) as fb:`，等价于嵌套 with，退出时**逆序关闭**（后开的先关，符合依赖关系）。

但资源个数要到运行时才定（比如打开用户传进来的一批文件），就用 `contextlib.ExitStack` 动态登记：

```python
from contextlib import ExitStack

with ExitStack() as stack:
    files = [stack.enter_context(open(p, encoding="utf-8")) for p in paths]
    # 用 files 做事；出块时 stack 逆序关闭全部，中途报错也全关
```

`enter_context` 进入一个管理器并登记它的退出动作；`stack.callback(func, *args)` 还能登记任意清理函数。ExitStack 本身也是上下文管理器，退出时把登记的动作逆序执行一遍。开到一半失败时，前面已登记的也会被清理，不会泄漏。

## 顺带：else 块的三种含义

else 不只跟 if 配对，Python 里还有三种「正常完成才跑」的 else，和上一章的 try/else 是同一思路：

- `try ... else`：没抛异常才跑（上一章讲过）。
- `for ... else`：循环**没有被 break 打断**、正常遍历完才跑。经典用途是搜索：找到就 break，没找到走 else 报告。
- `while ... else`：条件变假正常退出才跑，被 break 打断不跑。

```python
for name in names:
    if name == target:
        print("找到了")
        break
else:
    print("没找到")        # 遍历完没 break 才到这里
```

## 常见场景

文件、数据库连接与事务、线程锁、临时文件目录、HTTP 客户端会话、改工作目录（`contextlib.chdir`，3.11+）。判断标准：有「进入要准备、退出必清理」成对动作的，都适合做成上下文管理器，用 with 包住使用范围。

## 动手练习

打开 `python-lab/11-context-managers/main.py`，先跑一遍，再改：

1. 在 `with Timer():` 块里故意抛异常，确认耗时照样打印、异常照样冒泡（需要外层 try 接住看）。
2. 写一个返回 True 的管理器吞掉指定异常，再改成只吞 `ValueError`、其他异常放行，对比 `suppress` 的写法。
3. 用 ExitStack 同时打开三个临时文件写入再读回，确认出块后 `f.closed` 全为 True。
4. 把 `@contextmanager` 版 timer 的 try/finally 去掉只留 yield 前后代码，块里抛异常时看清理还跑不跑。

## 常见坑

- **`__exit__` 随手 return True**：异常被无声吞掉，bug 藏起来。默认返回 False/None。
- **as 变量当成管理器本身**：as 拿到的是 `__enter__` 的返回值，未必是管理器对象，看文档或打印确认。
- **@contextmanager 里 yield 两次或不 yield**：退出时抛 RuntimeError。保证恰好一次。
- **@contextmanager 忘 try/finally**：块里一抛异常，yield 之后清理代码被跳过——和手动 close 忘关是同一个坑。
- **with 块范围过大**：文件开着做一堆无关计算，资源占用时间拉长；用完即出块。
- **管理器对象复用**：有些管理器（如文件对象）用过一次就耗尽，不能进第二次 with；`@contextmanager` 每次调用造新的，没这问题。

## 项目对照

读 .env 配置、写日志文件、以后数据库会话和模型 HTTP 客户端都用 with。连接不释放会泄漏，量大了服务就挂，with 是默认习惯；批量打开文件或动态开连接时用 ExitStack 兜底清理。

## 小结

`with` 背后是 `__enter__`/`__exit__` 协议：enter 的返回值给 as，exit 必达且返回值决定吞不吞异常。简单管理器用 `@contextmanager` + try/finally 写；忽略指定异常用 `suppress`；动态数量资源用 `ExitStack`；多资源一行 with、逆序退出。for/while/try 的 else 都是「正常完成才跑」。

## 本章自检

1. with 块里抛异常，`__exit__` 还执行吗？异常会被吞吗？由什么决定？
2. as 后面的变量拿到的是什么？
3. @contextmanager 里为什么要 try/finally 包 yield？yield 几次？
4. 资源数量运行时才知道，用什么工具？退出顺序如何？
5. `for ... else` 的 else 什么时候跑？

<details><summary>答案</summary>

1. 执行；默认不吞，`__exit__` 返回真值才吞。
2. `__enter__` 的返回值（生成器版是 yield 的值），未必是管理器本身。
3. 保证块内报错时清理代码也执行；恰好 yield 一次。
4. `contextlib.ExitStack` 动态登记；逆序退出，后开先关。
5. 循环没被 break 打断、正常遍历完时跑。

</details>
