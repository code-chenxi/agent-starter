# 阶段0 Python 学习 · 08：类与对象、继承（清单 0.3）

参考：《Python编程：从入门到实践》第 9 章（类）的公开脉络。配套代码：`python-lab/08-classes/main.py`。本文为原创表述，例子自写，不照抄原书原文与练习。

## 本节目标

- 能定义类、用 `__init__` 初始化实例属性，并说清 self 的作用；
- 能区分实例属性与类属性，知道各自的共享范围；
- 能用继承复用父类、重写方法、用 `super()` 调用父类实现；
- 能判断什么时候用组合（对象里装对象）代替继承；
- 能用 `__repr__` / `__eq__` 定制对象的显示与相等比较。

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

```python
dog = Dog("旺财", 3)     # 等价于先造空对象，再 Dog.__init__(dog, "旺财", 3)
dog.sit()                # 等价于 Dog.sit(dog)，self 就是 dog
dog.age = 4              # 属性可直接改，也可临时加新属性 dog.color = "黄"
```

`__init__` 不是构造函数的全部：它负责**初始化**已造好的对象，返回值必须是 None，写 `return 某值` 会报错。参数校验、默认值也放这里：`def __init__(self, name, age=0)` 给 age 默认值，`if age < 0: raise ValueError` 拦非法值（异常后续篇章展开）。每个实例的属性互不干扰，改 dog.age 不影响别的 Dog。

## 类属性与实例属性

```python
class Dog:
    species = "犬"          # 类属性，全实例共享
    def __init__(self, name):
        self.name = name    # 实例属性，各一份
```

改类属性 `Dog.species = "狗"` 所有实例都变；给某实例 `dog.species = "猫"` 只遮住它自己的那份，不影响类和其他实例。计数器、共享配置适合类属性，个体数据用实例属性。

一个经典坑：类属性用可变对象（列表/字典）会被所有实例共享着改：

```python
class Dog:
    tricks = []          # 坑：所有 Dog 共用同一列表
    def __init__(self, name):
        self.name = name
        self.my_tricks = []   # 正确：实例属性，各一份

a, b = Dog("a"), Dog("b")
a.tricks.append("握手")
print(b.tricks)          # ['握手']，b 也被影响了
```

和 06 篇默认参数用 `[]` 是同一类问题：可变数据想各一份，就在 `__init__` 里建实例属性。

## 继承与重写

```python
class Puppy(Dog):
    def __init__(self, name, age, toy):
        super().__init__(name, age)   # 先让父类初始化
        self.toy = toy
    def sit(self):                    # 重写，覆盖父类版本
        print(f"{self.name} 抱着{self.toy}坐下了")
```

**继承让子类自动拥有父类的属性和方法**，只写差异部分。重写同名方法覆盖父类；想用父类版本用 `super().方法()`。判断关系：`isinstance(puppy, Dog)` 为 True。继承层级别太深，超过两三层考虑组合代替继承。

`super()` 的两种用法：

```python
class Puppy(Dog):
    def __init__(self, name, age, toy):
        super().__init__(name, age)   # 一：构造时先让父类初始化它的属性
        self.toy = toy
    def sit(self):
        super().sit()                  # 二：重写时先跑父类版本，再加自己的
        print(f"顺便抱着{self.toy}")
```

子类 `__init__` 忘了调 `super().__init__`，父类属性（如 name）就不存在，之后用 `self.name` 抛 AttributeError。判断该不该继承看「是不是」关系：Puppy 是 Dog，继承成立；只是「用到了」某功能，就用组合。

### 组合：对象里装对象

```python
class Engine:
    def start(self):
        print("引擎启动")

class Car:
    def __init__(self):
        self.engine = Engine()     # Car 有一个 Engine，不是 Engine
    def drive(self):
        self.engine.start()        # 委托给内部对象干活
        print("出发")
```

组合把职责拆到小类里再拼装，耦合比深继承低，换实现只换内部对象。项目里 Agent 持有工具注册表、会话历史，就是组合。经验法则：能用组合就不用继承，除非明确是「子类是父类的一种」且要复用父类大部分行为。

## 特殊方法

双下划线包住的方法由 Python 自动调用：`__init__` 构造、`__str__` 决定 print 显示、`__repr__` 调试显示、`__len__` 让 len() 能用、`__eq__` 决定 == 比较。定义 `__str__` 后打印对象不再是难懂的内存地址。

```python
class Dog:
    def __init__(self, name, age):
        self.name = name
        self.age = age
    def __repr__(self):
        return f"Dog(name={self.name!r}, age={self.age})"
    def __eq__(self, other):
        if not isinstance(other, Dog):
            return NotImplemented      # 不是 Dog，交给对方判断，最终为 False
        return self.name == other.name and self.age == other.age

print(Dog("旺财", 3))                  # Dog(name='旺财', age=3)
Dog("旺财", 3) == Dog("旺财", 3)       # True，按属性比
```

- `__repr__` 面向开发者，理想是「能照着重建对象」的写法，列表/字典里打印元素、调试时都用它；没定义 `__str__` 时 print 会退而用 `__repr__`，所以只写一个就写 `__repr__`；
- 没定义 `__eq__` 时 `==` 比的是身份（是不是同一对象），两个属性相同的对象也不相等；定义后按属性比，测试断言里特别有用；
- 定义了 `__eq__` 后对象默认不可哈希（不能当字典键/进集合），需要时再定义 `__hash__`，现阶段知道即可。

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

## 动手练习

配套代码：`python-lab/08-classes/main.py`，先原样跑一遍，再按下面改。答案折叠在题后。

1. **预测题**：示例里 `print(dog, dog.species)` 打印什么？`puppy.sit()` 和 `dog.sit()` 输出有什么不同，为什么？
2. **改法题**：给示例 Dog 加 `__repr__` 和 `__eq__`，验证 `Dog("旺财", 3) == Dog("旺财", 3)` 为 True，并把两个 Dog 放进列表打印看显示效果。
3. **改法题**：复现类属性坑：给 Dog 加类属性 `tricks = []`，两个实例各 append 一个技巧，观察共享；再改成 `__init__` 里的实例属性修复。
4. **预测题**：把 Puppy 的 `super().__init__(name, age)` 删掉再运行，哪里报错、报什么？想想为什么。

<details><summary>参考答案（先做再看）</summary>

1. `Dog(旺财, 3岁) 犬`；puppy 用重写的 sit，输出带玩具，dog 用父类版本。
2. 定义 __eq__ 后按属性相等；列表打印用 __repr__ 显示每个元素。
3. 类属性列表全实例共享，append 互相可见；改实例属性后各一份。
4. `puppy.sit()` 用 `self.name` 时 AttributeError，父类属性从未初始化。

</details>

## 常见坑

- 方法定义忘写 self，或调用时手传 self；
- 子类 `__init__` 忘调 `super().__init__`，父类属性不存在；
- 类属性用列表/字典，全实例共享着改，个体数据放实例属性；
- 以为定义 `__eq__` 前两个同属性对象就相等：默认比身份；
- 继承层级太深、关系牵强：只是「用到」就用组合；
- 指望单/双下划线真私有：只是约定，拦不住外部访问。

## 项目对照

Pydantic BaseModel、FastAPI 请求模型都是类，你写的 `class AgentRequest(BaseModel)` 就是继承。工具状态、会话历史以后封装成类，属性存状态、方法做操作。

## 小结

类把数据与行为打包，`__init__` 初始化实例属性，self 是对象自己、调用时自动传入。实例属性各一份，类属性全共享，可变类属性是坑。继承表达「是」关系，`super()` 调父类构造与方法，重写只写差异；只是「用到」就用组合。`__repr__` 管调试显示、`__eq__` 管相等比较，只写一个显示方法就写 `__repr__`。

## 本章自检

1. self 是什么？为什么方法定义要写、调用不用传？
2. 子类构造为什么先调 `super().__init__`？
3. 类属性被某实例赋值后，其他实例受影响吗？
4. Python 的私有和 Java 有什么不同？
5. 继承和组合怎么选？各举一个判断标准。
6. 没定义 `__eq__` 时，两个属性相同的对象 `==` 是什么结果？定义后呢？
7. 类属性用列表为什么危险？怎么改？

<details><summary>答案</summary>

1. 对象自己，Python 调用时自动传入。
2. 让父类先初始化它负责的属性，子类再加自己的。
3. 不影响，只是该实例遮住了类属性。
4. Python 靠下划线约定，没有强制访问控制。
5. 「是」关系且复用父类行为用继承；只是「用到」某功能用组合，耦合更低。
6. 默认比身份，不相等；定义 __eq__ 后按属性比，相同则相等。
7. 全实例共享同一列表，改一个影响全部。改到 __init__ 里做实例属性，各建一份。

</details>
