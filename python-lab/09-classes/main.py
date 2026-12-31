# 运行：python python-lab/09-classes/main.py
"""阶段 0 · 09 类：官方教程第 9 章示例（作用域、类/实例变量、继承、私有变量、迭代器、生成器）。"""

from dataclasses import dataclass


def scope_test():
    """9.2.1 作用域和命名空间示例，返回各阶段 spam 的值。"""
    results = []

    def do_local():
        spam = "local spam"

    def do_nonlocal():
        nonlocal spam
        spam = "nonlocal spam"

    def do_global():
        global spam
        spam = "global spam"

    spam = "test spam"
    do_local()
    results.append(spam)
    do_nonlocal()
    results.append(spam)
    do_global()
    results.append(spam)
    return results


class MyClass:
    """一个简单的示例类"""

    i = 12345

    def f(self):
        return "hello world"


class Complex:
    """9.3.2 带参数的 __init__ 示例。"""

    def __init__(self, realpart, imagpart):
        self.r = realpart
        self.i = imagpart


class Dog:
    """9.3.5 类变量共享、实例变量独有；tricks 用实例变量避免共享列表。"""

    kind = "canine"  # 类变量被所有实例所共享

    def __init__(self, name):
        self.name = name  # 实例变量为每个实例所独有
        self.tricks = []  # 为每个 Dog 实例新建一个空列表

    def add_trick(self, trick):
        self.tricks.append(trick)


class Warehouse:
    """9.4 实例属性优先于同名类属性。"""

    purpose = "storage"
    region = "west"


class Bag:
    """9.4 方法通过 self 调用其他方法。"""

    def __init__(self):
        self.data = []

    def add(self, x):
        self.data.append(x)

    def addtwice(self, x):
        self.add(x)
        self.add(x)


class Mapping:
    """9.6 名称改写：__update 是原始 update() 方法的私有副本。"""

    def __init__(self, iterable):
        self.items_list = []
        self.__update(iterable)

    def update(self, iterable):
        for item in iterable:
            self.items_list.append(item)

    __update = update


class MappingSubclass(Mapping):
    """重写 update() 新签名，但不会破坏 __init__()。"""

    def update(self, keys, values):
        for item in zip(keys, values):
            self.items_list.append(item)


@dataclass
class Employee:
    """9.7 用 dataclasses 捆绑带名称的数据项。"""

    name: str
    dept: str
    salary: int


class Reverse:
    """对一个序列执行反向循环的迭代器。"""

    def __init__(self, data):
        self.data = data
        self.index = len(data)

    def __iter__(self):
        return self

    def __next__(self):
        if self.index == 0:
            raise StopIteration
        self.index = self.index - 1
        return self.data[self.index]


def reverse(data):
    """9.9 生成器版反向循环。"""
    for index in range(len(data) - 1, -1, -1):
        yield data[index]


def main():
    """逐项验证官方示例并打印结果。"""
    # 9.2.1 作用域
    assert scope_test() == ["test spam", "nonlocal spam", "nonlocal spam"]
    assert spam == "global spam"  # do_global 写入模块层级绑定
    print("scope_test:", scope_test(), "| global spam =", spam)

    # 9.3.2 / 9.3.3 / 9.3.4 类对象、实例对象、方法对象
    x = MyClass()
    assert MyClass.i == 12345 and x.f() == "hello world"
    xf = x.f  # 方法对象可存储起来以后再调用
    assert xf() == "hello world" and xf.__self__ is x
    x.counter = 1
    while x.counter < 10:
        x.counter = x.counter * 2
    assert x.counter == 16
    del x.counter
    c = Complex(3.0, -4.5)
    assert (c.r, c.i) == (3.0, -4.5)
    print("MyClass/Complex:", x.f(), (c.r, c.i))

    # 9.3.5 类和实例变量
    d, e = Dog("Fido"), Dog("Buddy")
    assert d.kind == e.kind == "canine"
    d.add_trick("roll over")
    e.add_trick("play dead")
    assert d.tricks == ["roll over"] and e.tricks == ["play dead"]
    print("Dog:", d.name, d.tricks, "|", e.name, e.tricks)

    # 9.4 补充说明 / 9.5 继承检查
    w1, w2 = Warehouse(), Warehouse()
    w2.region = "east"
    assert (w1.purpose, w1.region) == ("storage", "west")
    assert (w2.purpose, w2.region) == ("storage", "east")
    bag = Bag()
    bag.addtwice("x")
    assert bag.data == ["x", "x"]
    assert isinstance(True, int) and issubclass(bool, int)
    assert not issubclass(float, int)
    assert issubclass(MappingSubclass, Mapping)
    print("Warehouse/Bag:", w1.region, w2.region, bag.data)

    # 9.6 私有变量名称改写
    m = MappingSubclass([1, 2])
    m.update(["a"], [3])
    assert m.items_list == [1, 2, ("a", 3)]
    print("MappingSubclass:", m.items_list)

    # 9.7 dataclasses
    john = Employee("john", "computer lab", 1000)
    assert john.dept == "computer lab" and john.salary == 1000
    print("Employee:", john)

    # 9.8 迭代器 / 9.9 生成器 / 9.10 生成器表达式
    assert list(Reverse("spam")) == ["m", "a", "p", "s"]
    assert list(reverse("golf")) == ["f", "l", "o", "g"]
    assert sum(i * i for i in range(10)) == 285
    xvec, yvec = [10, 20, 30], [7, 5, 3]
    assert sum(x * y for x, y in zip(xvec, yvec)) == 260
    data = "golf"
    assert list(data[i] for i in range(len(data) - 1, -1, -1)) == ["f", "l", "o", "g"]
    # 官方 3.15 示例 g = (*i for i in x) 为新语法，旧版用等价的嵌套生成器表达式
    assert list(j for i in [[1, 2, 3], [], [4, 5]] for j in i) == [1, 2, 3, 4, 5]
    print("Reverse/reverse:", list(Reverse("spam")), list(reverse("golf")))
    print("全部断言通过")


if __name__ == "__main__":
    main()
