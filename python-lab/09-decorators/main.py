# 运行：python python-lab/09-decorators/main.py
# 阶段0 Python 学习 · 09：装饰器原理（清单 0.4）
import functools
import time


def timer(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        print(f"{func.__name__} 耗时 {time.time() - start:.3f}s")
        return result
    return wrapper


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


@timer
def slow():
    time.sleep(0.05)
    return "done"


@repeat(3)
def ping():
    print("ping")


print(slow())
ping()
print(slow.__name__)  # wraps 保留了原名
print("09 跑完")
