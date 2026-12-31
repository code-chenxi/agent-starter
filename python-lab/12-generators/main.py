# 运行：python python-lab/12-generators/main.py
# 阶段0 Python 学习 · 12：生成器与迭代器（清单 0.7）
def countdown(n):
    while n > 0:
        yield n
        n -= 1


gen = countdown(3)
print(next(gen))       # 3
print(list(gen))       # [2, 1] 取完剩余
print(list(gen))       # [] 已耗尽

squares = (x * x for x in range(5))
print(sum(squares))    # 30，惰性求和


def chain(*iterables):
    for it in iterables:
        yield from it


print(list(chain([1, 2], "ab")))
print("12 跑完")
