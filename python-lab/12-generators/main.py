# 运行：python python-lab/12-generators/main.py
# 阶段0 Python 学习 · 12：生成器与迭代器（清单 0.7）
# 内容：迭代协议 / 生成器表达式 vs 推导式 / yield from / itertools / send 预览
import itertools
import sys


# ---- 迭代协议：可迭代对象 vs 迭代器 ----
nums = [10, 20, 30]
it = iter(nums)
assert next(it) == 10
assert iter(it) is it  # 迭代器的 __iter__ 返回自己
assert list(nums) == [10, 20, 30]  # 列表可反复遍历
assert list(it) == [20, 30]  # 迭代器只有一份进度
assert next(it, "耗尽了") == "耗尽了"  # next 带默认值不抛异常


# 手写迭代器类（理解协议用）
class Countdown:
    def __init__(self, n):
        self.n = n

    def __iter__(self):
        return self

    def __next__(self):
        if self.n <= 0:
            raise StopIteration
        self.n -= 1
        return self.n + 1


assert list(Countdown(3)) == [3, 2, 1]


# ---- 生成器函数：调用不执行，yield 暂停 ----
def countdown(n):
    print("  countdown 函数体开始跑（第一次 next 才出现）")
    while n > 0:
        yield n
        n -= 1


gen = countdown(3)
print("已造好生成器，函数体还没跑")
assert next(gen) == 3
assert list(gen) == [2, 1]  # 取完剩余
assert list(gen) == []  # 已耗尽


# ---- 生成器表达式 vs 列表推导式 ----
squares_list = [x * x for x in range(1000)]
squares_gen = (x * x for x in range(1000))
print("列表大小:", sys.getsizeof(squares_list), "生成器大小:", sys.getsizeof(squares_gen))
assert sys.getsizeof(squares_gen) < sys.getsizeof(squares_list)
assert sum(x * x for x in range(5)) == 30  # 惰性求和，括号可省一层


# ---- yield from：转交 + 拿子生成器 return 值 ----
def chain(*iterables):
    for it_ in iterables:
        yield from it_


assert list(chain([1, 2], "ab")) == [1, 2, "a", "b"]


def sub():
    yield 1
    yield 2
    return "子生成器结果"


def main_gen():
    result = yield from sub()
    yield result


assert list(main_gen()) == [1, 2, "子生成器结果"]


# ---- 流水线：生成 -> 过滤 -> 变换，内存恒定 ----
pipeline = (x * x for x in range(1, 21) if x % 2 == 0)
assert sum(pipeline) == sum(x * x for x in range(2, 21, 2))


# ---- itertools 预览 ----
assert list(itertools.chain([1, 2], [3])) == [1, 2, 3]
# count 无限计数 + islice 取有限段
assert list(itertools.islice(itertools.count(10, 5), 4)) == [10, 15, 20, 25]
# groupby 只合并相邻同组，先排序
data = sorted([("b", 2), ("a", 1), ("b", 3)])
groups = {k: [v for _, v in g] for k, g in itertools.groupby(data, key=lambda p: p[0])}
assert groups == {"a": [1], "b": [2, 3]}
print("itertools: chain / islice+count / groupby", groups)


# ---- send 预览：把值送进 yield 表达式 ----
def echo():
    received = yield "准备好了"
    yield f"收到: {received}"


e = echo()
assert next(e) == "准备好了"  # 先跑到第一个 yield
assert e.send("你好") == "收到: 你好"
print("send 双向通信演示完成")

print("12 跑完")
