# 阶段 0-11 01-学习版：上下文管理器 with（清单 0.6）

02-复习版见 `../提炼版/11-context-managers.md`。配套代码：`examples/stage0/11_context_managers.py`。讲解与例子均为自写。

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

## 原理：__enter__ 与 __exit__

能进 with 的对象实现了两个特殊方法：`__enter__` 进入时调用，返回值赋给 as 后的变量；`__exit__` 退出时调用，负责清理，**无论正常结束还是抛异常都会执行**。`__exit__` 返回 True 表示吞掉异常，一般不这么干。

自己写一个计时器：

```python
import time
class Timer:
    def __enter__(self):
        self.start = time.time()
        return self
    def __exit__(self, *exc):
        print(f"耗时 {time.time()-self.start:.3f}s")
        return False

with Timer():
    time.sleep(0.05)
```

## @contextmanager 简写

用生成器写更短：

```python
from contextlib import contextmanager

@contextmanager
def timer():
    start = time.time()
    try:
        yield
    finally:
        print(f"耗时 {time.time()-start:.3f}s")
```

yield 是分界：之前是进入逻辑，yield 的值给 as 变量，之后是退出清理；try/finally 保证报错也清理。这是生成器（清单 0.7）和装饰器（0.4）的合体。

## 常见场景

文件、数据库连接与事务、线程锁、临时文件目录、HTTP 客户端会话、改工作目录。多个资源一行开：`with open(a) as fa, open(b) as fb:`，退出时逆序关闭。

## 项目对照

读 .env 配置、写日志文件、以后数据库会话和模型 HTTP 客户端都用 with。连接不释放会泄漏，量大了服务就挂，with 是默认习惯。

## 本章自检

1. with 块里抛异常，__exit__ 还执行吗？异常会被吞吗？
2. as 后面的变量拿到的是什么？
3. @contextmanager 里为什么要 try/finally 包 yield？

<details><summary>答案</summary>

1. 执行；默认不吞，__exit__ 返回 True 才吞。
2. __enter__ 的返回值（生成器版是 yield 的值）。
3. 保证块内报错时清理代码也执行。

</details>
