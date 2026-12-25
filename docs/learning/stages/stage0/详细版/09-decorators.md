# 阶段 0-09 01-学习版：装饰器原理（清单 0.4）

02-复习版见 `../提炼版/09-decorators.md`。配套代码：`examples/stage0/09_decorators.py`。讲解与例子均为自写。

## 前提：函数是一等公民

```python
def greet(): print("hi")
f = greet        # 函数能赋值
f()              # hi

def outer():
    def inner(): print("inner")
    return inner # 函数能在函数里定义并返回
outer()()
```

装饰器就建立在这两条上：把函数当普通值传来传去。

## 装饰器是什么

**装饰器是接收函数、返回新函数的函数**，在不改原函数代码的前提下给它加行为：

```python
import time, functools

def timer(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        print(f"{func.__name__} 耗时 {time.time()-start:.3f}s")
        return result
    return wrapper

@timer
def slow():
    time.sleep(0.1)
    return "done"

print(slow())
```

`@timer` 是语法糖，等价于 `slow = timer(slow)`，**定义时就执行包装**，之后每次调用 slow 实际跑的是 wrapper。wrapper 用 `*args, **kwargs` 适配任意参数，调原函数、处理、**return 结果**——忘了 return 调用处拿到 None。

## wraps 为什么必须加

不加 `@functools.wraps(func)`，包装后函数的 `__name__` 是 wrapper、文档丢失。框架靠函数名和签名识别路由与参数，丢了会出怪问题。写装饰器默认带 wraps。

## 带参数的装饰器

```python
def repeat(n):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            result = None
            for _ in range(n):
                result = func(*args, **kwargs)
            return result
        return wrapper
    return decorator

@repeat(3)
def ping(): print("ping")
```

多一层的原因：`@repeat(3)` 先执行 repeat(3) 得到真正的装饰器 decorator，再用它包装 ping。数括号层数就能分辨。

## 多个装饰器

```python
@a
@b
def f(): ...
```

等价 `f = a(b(f))`，**离函数最近的 b 先包**，调用时 a 的 wrapper 先进、b 的后进，返回时反过来。顺序影响行为，比如先鉴权还是先记日志。

## 项目对照

FastAPI 的 `@app.post("/chat")` 是带参数装饰器：把函数登记进路由表并返回原函数（或包装）。`@property`、`@staticmethod`、`@classmethod` 都是内置装饰器。以后给工具调用加重试、计时、日志，装饰器是最干净的写法。

## 本章自检

1. `@timer` 在什么时候执行包装？调用时跑的是谁？
2. wrapper 忘了 return 会怎样？
3. `@repeat(3)` 为什么比 `@timer` 多一层函数？
4. 两个装饰器叠放，应用顺序和调用顺序分别是什么？

<details><summary>答案</summary>

1. 定义时包装，调用时跑 wrapper。
2. 调用处拿到 None。
3. repeat(3) 先造出装饰器，再包装函数。
4. 应用从下往上，调用从外往里（上层先）。

</details>
