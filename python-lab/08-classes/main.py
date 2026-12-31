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
print("08 跑完")
