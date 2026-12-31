# 阶段0 Python 学习 · 09：装饰器原理（清单 0.4）

参考：《流畅的 Python》装饰器与闭包对应主题的脉络。配套代码：`python-lab/09-decorators/main.py`。讲解与例子均为原创表述，不照抄原书。

## 本节目标

- 说清闭包与自由变量，能用 `nonlocal` 写一个带状态的计数器。
- 理解装饰器是「接收函数、返回新函数」的函数，`@` 只是语法糖。
- 写装饰器默认带 `functools.wraps`，知道不带会丢什么。
- 分辨无参装饰器与带参装饰器的层数，能读懂三层结构。
- 认识类实现的装饰器，以及 `functools.lru_cache` 这种现成装饰器。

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

## 闭包与自由变量

内层函数引用了外层函数的变量，即使外层函数已经返回，那个变量也不会消失，而是被「装进」内层函数随身携带，这就是**闭包**。被引用的外层变量叫**自由变量**（free variable）：它不是内层函数的参数，也不是内层函数里定义的局部变量。

```python
def make_counter():
    count = 0
    def counter():
        nonlocal count      # 声明：我要改的是外层那个 count
        count += 1
        return count
    return counter

c = make_counter()
print(c(), c(), c())       # 1 2 3
```

几个要点：

- 只**读**自由变量不需要任何声明，直接用即可。
- 要**改**自由变量必须写 `nonlocal`。不写的话 `count += 1` 会被当成定义新的局部变量，又因为先读后写而抛 `UnboundLocalError`。
- `nonlocal` 找的是最近一层外层作用域里的同名变量；`global` 找的是模块级变量，两者别混。
- 每次调用 `make_counter()` 都造出一份独立的 `count`，互不干扰——闭包是「函数 + 它捕获的那份环境」。
- 想验证：`c.__closure__` 里存着捕获的单元格，`c.__code__.co_freevars` 是自由变量名。可以打印看看，不必背。

装饰器正是闭包的典型应用：wrapper 捕获了原函数 `func`（自由变量），外层装饰器返回后 wrapper 还能调到它。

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

不加 `@functools.wraps(func)`，包装后函数的 `__name__` 是 wrapper、文档 `__doc__` 丢失、签名也变成 `(*args, **kwargs)`。框架靠函数名和签名识别路由与参数，丢了会出怪问题；调试时 traceback 里全是 wrapper 也很难看。`wraps` 把 `__name__`、`__doc__`、`__module__` 等元数据复制到 wrapper 上，并设置 `__wrapped__` 指向原函数（`inspect.signature` 也能顺着它还原真实签名）。写装饰器默认带 wraps，没有例外理由。

## 带参数的装饰器：三层结构

```python
def repeat(n):                    # 第 1 层：收装饰器自己的参数
    def decorator(func):          # 第 2 层：真正的装饰器，收函数
        @functools.wraps(func)
        def wrapper(*args, **kwargs):   # 第 3 层：调用时跑的包装
            result = None
            for _ in range(n):
                result = func(*args, **kwargs)
            return result
        return wrapper
    return decorator

@repeat(3)
def ping(): print("ping")
```

多一层的原因：`@repeat(3)` 先执行 `repeat(3)` 得到真正的装饰器 decorator，再用它包装 ping，即 `ping = repeat(3)(ping)`。三层各管一件事：最外层收配置（如重试次数、路由路径），中间层收被装饰的函数，最内层是每次调用实际执行的逻辑，配置和原函数都被闭包捕获。数括号层数就能分辨：`@timer` 无括号是直接传函数，`@repeat(3)` 有括号是先调用造装饰器。写反了（给无参装饰器加括号、或带参的不加）是最常见的报错来源，错误信息往往莫名其妙，先数层数。

## 多个装饰器

```python
@a
@b
def f(): ...
```

等价 `f = a(b(f))`，**离函数最近的 b 先包**（应用顺序从下往上），调用时 a 的 wrapper 先进、b 的后进，返回时反过来。顺序影响行为，比如先鉴权还是先记日志、先缓存还是先计时，结果可能完全不同。

## 类装饰器预览

装饰器不一定是函数，**任何可调用对象**都行，包括实现了 `__call__` 的类的实例。类实现的好处是状态存在实例属性里，比闭包 + nonlocal 更直白：

```python
class CountCalls:
    def __init__(self, func):
        functools.update_wrapper(self, func)   # 类版 wraps
        self.func = func
        self.calls = 0
    def __call__(self, *args, **kwargs):
        self.calls += 1
        return self.func(*args, **kwargs)

@CountCalls
def hello(name):
    return f"你好，{name}"

hello("小明"); hello("小红")
print(hello.calls)   # 2，状态挂在实例上，随时可查
```

注意此时 `hello` 已经不是函数，而是 `CountCalls` 实例——能调用、能查 `.calls`，但 `isinstance(hello, types.FunctionType)` 为 False。反过来，装饰器也能装饰**类本身**（接收类、返回类或改过的类），如标准库的 `@dataclass` 就是给类自动生成 `__init__` 等方法。两种「类装饰器」别混：一个是「用类实现装饰器」，一个是「装饰器作用于类」。

## 现成装饰器：functools.lru_cache

`functools.lru_cache` 给函数加结果缓存：相同参数第二次调用直接返回上次结果，不重算。`lru` 是 Least Recently Used，缓存满了淘汰最久没用的。

```python
@functools.lru_cache(maxsize=None)   # 或 Python 3.9+ 的 @functools.cache
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)

print(fib(50))            # 没缓存要算到天荒地老，有缓存瞬间出
print(fib.cache_info())   # hits / misses / currsize
```

前提：参数必须可哈希（数字、字符串、元组可以，列表不行），且函数应是纯函数——同样的输入永远同样的输出，否则缓存会返回过期结果。调模型、查数据库这类「贵且结果稳定」的调用很适合，但要注意缓存占内存、且进程重启就没了。

## 动手练习

打开 `python-lab/09-decorators/main.py`，先跑一遍看输出，再逐个改：

1. 闭包计数器：把 `make_counter` 改成每次加指定步长（`make_counter(step)`），验证两个计数器互不影响。
2. 给 `timer` 去掉 `@functools.wraps`，打印 `slow.__name__` 和 `slow.__doc__`，对比加与不加的差别。
3. 把 `@repeat(3)` 改成 `@repeat`（不加括号）跑一次，看报错长什么样，理解三层结构错位时的症状。
4. 给 `fib` 去掉 `lru_cache` 并把参数改小（如 fib(25)），用计时对比有无缓存的差距；再打印 `cache_info()` 看 hits 数。

## 常见坑

- **wrapper 忘了 return**：调用处拿到 None，还以为原函数没返回值。
- **改自由变量忘写 nonlocal**：`UnboundLocalError`，或悄悄新建了局部变量。
- **闭包捕获的是变量不是值**：循环里批量造函数 `funcs = [lambda: i for i in range(3)]`，三个函数调用全返回 2，因为它们共享同一个 `i`。解法：默认参数绑值 `lambda i=i: i`。
- **装饰在定义时执行**：装饰器里写了重活或副作用，import 模块时就会跑，别在装饰时做网络请求之类的事。
- **lru_cache 缓存了不该缓存的**：参数不可哈希直接报错；结果会变（如查实时价格）则返回旧值；缓存无限增长吃内存，必要时设 `maxsize`。
- **类装饰器后名字不再是函数**：依赖函数特性的框架可能不认，优先用函数实现，需要状态时先想闭包。

## 项目对照

FastAPI 的 `@app.post("/chat")` 是带参数装饰器：把函数登记进路由表并返回原函数（或包装）。`@property`、`@staticmethod`、`@classmethod` 都是内置装饰器。以后给工具调用加重试、计时、日志，装饰器是最干净的写法；给重复的模型调用加缓存，`lru_cache` 是现成选项。

## 小结

闭包让内层函数携带外层变量，`nonlocal` 负责改它；装饰器就是利用闭包「接收函数、返回包装函数」，定义时包装、调用时跑 wrapper。无参两层、带参三层，数括号分辨。写装饰器带 `wraps` 保元数据；需要状态可用类实现；贵而稳定的纯函数用 `lru_cache`。

## 本章自检

1. `@timer` 在什么时候执行包装？调用时跑的是谁？
2. wrapper 忘了 return 会怎样？
3. `@repeat(3)` 为什么比 `@timer` 多一层函数？三层各收什么？
4. 两个装饰器叠放，应用顺序和调用顺序分别是什么？
5. 闭包里改外层变量为什么要写 `nonlocal`？不写会怎样？
6. `lru_cache` 适合什么样的函数？参数有什么要求？

<details><summary>答案</summary>

1. 定义时包装，调用时跑 wrapper。
2. 调用处拿到 None。
3. `repeat(3)` 先造出装饰器，再包装函数；三层依次收配置参数、被装饰函数、调用参数。
4. 应用从下往上，调用从外往里（上层先）。
5. 不写会被当成新建局部变量，先读后写抛 `UnboundLocalError`；`nonlocal` 声明改的是外层那个。
6. 纯函数（同输入同输出）且计算贵；参数必须可哈希。

</details>
