# 阶段 0-08 01-学习版：类与对象、继承（清单 0.3）

参考结构：《Python 编程：从入门到实践（第三版）》第 9 章。02-复习版见 `../提炼版/08-classes.md`。配套代码：`examples/stage0/08_classes.py`。讲解与例子均为自写。

## 为什么需要类

字典能存数据，但数据和操作数据的函数是散的。类把**数据（属性）和行为（方法）打包**成一个整体，造出的每个对象自带一份数据。Java 里你熟悉的 class 概念一样，只是 Python 写法更轻：没有访问修饰符、没有类型声明、构造方法叫 `__init__`。

## 定义与实例化

```python
class Dog:
    def __init__(self, name, age):
        self.name = name
        self.age = age

    def sit(self):
        print(f"{self.name} 坐下了")

dog = Dog("旺财", 3)
print(dog.name)   # 旺财
dog.sit()         # 旺财 坐下了
```

**类是模板，对象是实例**。`__init__` 造对象时自动调用，负责初始化属性。**`self` 是对象自己**，方法定义时写在第一个参数，调用时 Python 自动传入，不用手传。`self.name = name` 是把参数存到对象身上，之后所有方法都能用 `self.name` 拿到。

## 类属性与实例属性

```python
class Dog:
    species = "犬"          # 类属性，全实例共享
    def __init__(self, name):
        self.name = name    # 实例属性，各一份
```

改类属性 `Dog.species = "狗"` 所有实例都变；给某实例 `dog.species = "猫"` 只遮住它自己的那份，不影响类和其他实例。计数器、共享配置适合类属性，个体数据用实例属性。

## 继承与重写

```python
class Puppy(Dog):
    def __init__(self, name, age, toy):
        super().__init__(name, age)   # 先让父类初始化
        self.toy = toy
    def sit(self):                    # 重写，覆盖父类版本
        print(f"{self.name} 抱着{self.toy}坐下了")
```

**继承让子类自动拥有父类的属性和方法**，只写差异部分。重写同名方法覆盖父类；想用父类版本用 `super().方法()`。判断关系：`isinstance(puppy, Dog)` 为 True。继承层级别太深，超过两三层考虑组合（对象里装另一个对象）代替继承。

## 特殊方法

双下划线包住的方法由 Python 自动调用：`__init__` 构造、`__str__` 决定 print 显示、`__repr__` 调试显示、`__len__` 让 len() 能用、`__eq__` 决定 == 比较。定义 `__str__` 后打印对象不再是难懂的内存地址。

## 私有约定与 property

单下划线 `_cache` 表示内部使用、外部别碰；双下划线 `__secret` 触发名字改写，外部访问不到原名。**Python 没有真私有，靠约定**，和 Java 的 private 不同，别指望它拦人。

`@property` 把方法伪装成属性：

```python
class Circle:
    def __init__(self, r): self.r = r
    @property
    def area(self): return 3.14 * self.r ** 2
print(Circle(2).area)   # 不用加括号
```

读取时自动计算，也可以在 setter 里做校验。

## 项目对照

Pydantic BaseModel、FastAPI 请求模型都是类，你写的 `class AgentRequest(BaseModel)` 就是继承。工具状态、会话历史以后封装成类，属性存状态、方法做操作。

## 本章自检

1. self 是什么？为什么方法定义要写、调用不用传？
2. 子类构造为什么先调 super().__init__？
3. 类属性被某实例赋值后，其他实例受影响吗？
4. Python 的私有和 Java 有什么不同？

<details><summary>答案</summary>

1. 对象自己，Python 调用时自动传入。
2. 让父类先初始化它负责的属性，子类再加自己的。
3. 不影响，只是该实例遮住了类属性。
4. Python 靠下划线约定，没有强制访问控制。

</details>
