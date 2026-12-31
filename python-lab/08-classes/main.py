# 运行：python python-lab/08-classes/main.py
# 阶段0 Python 学习 · 08：类与对象、继承（清单 0.3）
class Dog:
    species = "犬"  # 类属性，全实例共享

    def __init__(self, name, age):
        self.name = name
        self.age = age

    def sit(self):
        print(f"{self.name} 坐下了")

    def __str__(self):
        return f"Dog({self.name}, {self.age}岁)"


class Puppy(Dog):
    def __init__(self, name, age, toy):
        super().__init__(name, age)
        self.toy = toy

    def sit(self):  # 重写父类方法
        print(f"{self.name} 抱着{self.toy}坐下了")


dog = Dog("旺财", 3)
puppy = Puppy("小黑", 1, "球")
print(dog, dog.species)
dog.sit()
puppy.sit()
print(isinstance(puppy, Dog))
# ---- __repr__ / __eq__：显示与相等 ----
class Tool:
    """带 __repr__ 与 __eq__ 的小类。"""

    def __init__(self, name, version=1):
        self.name = name
        self.version = version

    def __repr__(self):
        return f"Tool(name={self.name!r}, version={self.version})"

    def __eq__(self, other):
        if not isinstance(other, Tool):
            return NotImplemented
        return self.name == other.name and self.version == other.version


assert Tool("calc", 2) == Tool("calc", 2)      # 按属性相等
assert Tool("calc", 2) != Tool("calc", 3)
assert (Tool("calc") == "calc") is False       # 不同类型不相等
print(Tool("calc", 2), [Tool("calc"), Tool("search")])

# ---- 类属性可变坑与修复：个体数据放实例属性 ----
class Pet:
    tricks = []                                # 坑：全实例共享

    def __init__(self, name):
        self.name = name
        self.my_tricks = []                    # 正确：各一份


pet_a, pet_b = Pet("a"), Pet("b")
pet_a.tricks.append("握手")
assert pet_b.tricks == ["握手"]                # 共享，b 也被影响
pet_a.my_tricks.append("打滚")
assert pet_b.my_tricks == []                   # 实例属性互不干扰
print(pet_a.tricks, pet_a.my_tricks, pet_b.my_tricks)

# ---- 组合：对象里装对象，委托干活 ----
class Engine:
    def start(self):
        return "引擎启动"


class Car:
    def __init__(self):
        self.engine = Engine()                 # Car 有一个 Engine

    def drive(self):
        return f"{self.engine.start()}，出发"


assert Car().drive() == "引擎启动，出发"
print(Car().drive())

# ---- super() 二用法：重写时先跑父类版本 ----
class GuidePuppy(Puppy):
    def sit(self):
        super().sit()                          # 先父类版本，再加自己的
        print(f"{self.name} 还在等指令")


guide = GuidePuppy("导盲", 1, "牵引绳")
guide.sit()
assert isinstance(guide, Dog)                  # 继承链上都是 Dog

print("08 跑完")
