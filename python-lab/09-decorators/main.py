# 运行：python python-lab/09-decorators/main.py
# 阶段0 Python 学习 · 09：装饰器原理（清单 0.4）
# 内容：闭包与 nonlocal / wraps / 带参装饰器三层 / 类装饰器 / lru_cache
import functools
import time


# ---- 闭包：自由变量 + nonlocal ----
def make_counter():
    count = 0

    def counter():
        nonlocal count  # 改外层变量必须声明
        count += 1
        return count

    return counter


c1 = make_counter()
c2 = make_counter()
assert [c1(), c1(), c1()] == [1, 2, 3]
assert c2() == 1  # 每个计数器捕获独立的一份 count
print("闭包计数器:", c1(), "自由变量:", c1.__code__.co_freevars)

# 闭包捕获的是变量不是值：循环造函数全共享同一个 i
funcs = [lambda: i for i in range(3)]
assert [f() for f in funcs] == [2, 2, 2]
funcs_fixed = [lambda i=i: i for i in range(3)]  # 默认参数绑值
assert [f() for f in funcs_fixed] == [0, 1, 2]


# ---- 无参装饰器 + wraps ----
def timer(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        print(f"{func.__name__} 耗时 {time.time() - start:.3f}s")
        return result

    return wrapper


@timer
def slow():
    """睡一会儿。"""
    time.sleep(0.05)
    return "done"


assert slow() == "done"
assert slow.__name__ == "slow"  # wraps 保留了原名
assert slow.__doc__ == "睡一会儿。"  # 和文档
print(slow.__name__, slow.__doc__)


# ---- 带参装饰器：三层结构 ----
def repeat(n):  # 第 1 层：收配置
    def decorator(func):  # 第 2 层：收函数
        @functools.wraps(func)
        def wrapper(*args, **kwargs):  # 第 3 层：调用时跑
            result = None
            for _ in range(n):
                result = func(*args, **kwargs)
            return result

        return wrapper

    return decorator


ping_count = 0


@repeat(3)
def ping():
    global ping_count
    ping_count += 1
    print("ping")


ping()
assert ping_count == 3
assert ping.__name__ == "ping"


# ---- 多个装饰器：应用从下往上，调用从外往里 ----
order = []


def tag(name):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            order.append(f"进{name}")
            result = func(*args, **kwargs)
            order.append(f"出{name}")
            return result

        return wrapper

    return decorator


@tag("a")
@tag("b")
def work():
    order.append("work")


work()
assert order == ["进a", "进b", "work", "出b", "出a"], order
print("叠放顺序:", order)


# ---- 类装饰器：状态挂在实例上 ----
class CountCalls:
    def __init__(self, func):
        functools.update_wrapper(self, func)  # 类版 wraps
        self.func = func
        self.calls = 0

    def __call__(self, *args, **kwargs):
        self.calls += 1
        return self.func(*args, **kwargs)


@CountCalls
def hello(name):
    """打招呼。"""
    return f"你好，{name}"


assert hello("小明") == "你好，小明"
hello("小红")
assert hello.calls == 2
assert hello.__name__ == "hello"
print("hello 调用次数:", hello.calls)


# ---- functools.lru_cache ----
@functools.lru_cache(maxsize=None)
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


assert fib(50) == 12586269025
info = fib.cache_info()
print("fib(50) =", fib(50), info)
assert info.hits > 0 and info.misses == 51

print("09 跑完")
