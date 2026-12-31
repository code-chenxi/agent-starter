# 阶段0 Python 学习 · 12：生成器与迭代器（清单 0.7）

参考：《流畅的 Python》迭代器、生成器与生成器表达式对应主题的脉络。配套代码：`python-lab/12-generators/main.py`。讲解与例子均为原创表述，不照抄原书。

## 本节目标

- 说清迭代协议：可迭代对象、迭代器、`__iter__` / `__next__` 各管什么。
- 理解 yield 是暂停并吐值，生成器函数调用时不执行。
- 分清生成器表达式与列表推导式的取舍。
- 会用 `yield from` 委托子生成器，并拿到它的返回值。
- 认识 `itertools` 常用工具，知道 `send` 是什么（一句话预览）。

## 迭代协议：for 的底层

先分清两个概念：

- **可迭代对象**（iterable）：能被 for 遍历，实现了 `__iter__`，调用它返回一个迭代器。列表、字符串、字典、文件都是。
- **迭代器**（iterator）：真正逐个产出值的对象，实现了 `__next__`（取下一个，取完抛 `StopIteration`）和 `__iter__`（返回自己）。

for 循环就是：`iter()` 拿迭代器，反复 `next()` 取值，捕获 `StopIteration` 结束。

```python
it = iter([10, 20, 30])
print(next(it))   # 10
print(next(it))   # 20
print(iter(it) is it)   # True：迭代器的 __iter__ 返回自己
```

关键区别：列表每次 `iter()` 都造一个新迭代器，可以反复遍历；迭代器本身只有一份进度，**遍历一次就耗尽**。判断一个东西能不能反复用，就看它是可迭代对象还是迭代器。

自己写迭代器类（理解协议用，日常多用生成器代替）：

```python
class Countdown:
    def __init__(self, n):
        self.n = n
    def __iter__(self):
        return self              # 自己就是迭代器
    def __next__(self):
        if self.n <= 0:
            raise StopIteration  # 约定的结束信号
        self.n -= 1
        return self.n + 1

print(list(Countdown(3)))        # [3, 2, 1]
```

`next(it, 默认值)` 可以给耗尽时一个兜底值，不抛异常，取单个元素时很方便。

## 生成器：带 yield 的函数

```python
def countdown(n):
    while n > 0:
        yield n
        n -= 1

gen = countdown(3)     # 调用不执行函数体，只返回生成器对象
print(next(gen))       # 3，跑到 yield 暂停
print(next(gen))       # 2，从暂停处继续
print(list(gen))       # [1]，取完剩余
```

**yield 是暂停并吐值**，局部变量状态保留，下次 next 从暂停处继续。函数里只要有 yield，它就是生成器函数，调用只返回生成器对象。return 在生成器里表示结束（返回值挂在 StopIteration 上，一般不用，`yield from` 场景下能拿到，见下）。

生成器对象同时是迭代器：有 `__next__`，`__iter__` 返回自己。所以它也只能遍历一次。上面 Countdown 类用生成器三行就写完了——这就是生成器的价值：**状态机逻辑用普通顺序代码写，暂停/恢复交给解释器**。

## 生成器表达式 vs 列表推导式

```python
squares_list = [x * x for x in range(10**6)]   # 立刻全算出来，占内存
squares_gen  = (x * x for x in range(10**6))   # 圆括号：用到才算一个
print(next(squares_gen))                        # 0
```

两者语法只差括号，行为差很多：

| | 列表推导式 | 生成器表达式 |
|---|---|---|
| 求值 | 立即全部算完 | 惰性，逐个产出 |
| 内存 | 与数据量成正比 | 恒定 |
| 下标/len | 有 | 没有 |
| 复用 | 可反复遍历 | 只能遍历一次 |

选择原则：结果要反复用、要下标、数据量小，用列表；只需遍历一次（求和、写文件、逐个处理）、数据量大甚至无限，用生成器。`sum(x*x for x in range(n))` 这种把生成器表达式直接当函数唯一参数时，圆括号可以省一层。处理大文件逐行读、无限序列、流水线加工都靠惰性。

## yield from：委托子生成器

```python
def chain(*iterables):
    for it in iterables:
        yield from it
```

`yield from` 把子迭代器的值逐个转交，省掉手写内层 for 循环。它还做两件手写循环做不到的事：把 `send`/`throw` 等信号透传给子生成器（见下预览），以及**接收子生成器的 return 值**：

```python
def sub():
    yield 1
    yield 2
    return "子生成器结果"

def main_gen():
    result = yield from sub()    # result == "子生成器结果"
    yield result

print(list(main_gen()))          # [1, 2, "子生成器结果"]
```

生成器可以串联成流水线：一个生成、一个过滤、一个变换，数据流过管道，每步只处理一个值，内存恒定。

## itertools 预览

标准库 `itertools` 是一箱现成的惰性迭代工具，常用的先认识这几个：

- `itertools.chain(a, b)`：把多个可迭代对象串成一个流（上面手写的 chain 就是它）。
- `itertools.islice(it, n)`：从迭代器取前 n 个，相当于切片但不耗尽无限流。配 `itertools.count()`（无限计数 0,1,2,...）就能安全取有限段。
- `itertools.groupby(data, key)`：按 key 把**相邻**同组元素分组——注意只合并相邻的，用之前通常先按 key 排序。
- `itertools.product` / `combinations`：笛卡尔积、组合，枚举场景用。

原则：需要惰性迭代组合时先翻 itertools，别自己造轮子。

## send 预览

生成器不只能吐值，`gen.send(值)` 还能把值送进 yield 表达式（`x = yield ...`），让生成器变成双向的协程式状态机——现阶段知道有这回事即可，异步那章的底层思想与此相通。

## 动手练习

打开 `python-lab/12-generators/main.py`，先跑一遍，再改：

1. 把 `Countdown` 类版和生成器版各遍历两次，观察第二次结果，解释为什么。
2. 用生成器表达式求 1 到 100 万的平方和，再换列表推导式，对比内存感受（可用 `sys.getsizeof` 打印大小）。
3. 用 `itertools.islice(itertools.count(10, 5), 4)` 取一段等差数列，预测输出再验证。
4. 写一个流水线：生成 1..20 → 过滤偶数 → 平方 → 求和，全程用生成器串联，不建中间列表。

## 常见坑

- **生成器只能遍历一次**：第二次 list() 得到空列表，还以为数据丢了。要复用先转 list，或重新调用生成器函数造新的。
- **误以为调用生成器函数就执行**：函数体一行都不跑，里面的 print、报错都要等第一次 next 才出现，排查时容易误判。
- **在生成器里抛 StopIteration**：Python 3.7+ 会把它转成 RuntimeError；结束生成器用 return，不要手动 raise StopIteration。
- **groupby 没排序**：相同 key 不相邻就分成多组，结果看起来「少了」。
- **对生成器用 len/下标**：直接 TypeError；需要这些就先 list()，但注意无限生成器 list() 永不结束。
- **推导式里变量泄漏的误会**：推导式/生成器表达式有自己的作用域，里面的循环变量不会污染外层（和 for 循环不同）。

## 项目对照

模型流式输出逐 token 返回，本质是生成器；FastAPI 的 StreamingResponse 接收生成器逐块发送。读大日志、批量处理消息也用生成器避免一次全载入。下一章 async 生成器就是把 yield 换成「异步地逐个产出」。

## 小结

迭代协议是 `__iter__` 给迭代器、`__next__` 逐个取值、StopIteration 结束；可迭代对象可反复遍历，迭代器只能一次。生成器用 yield 暂停/恢复，把状态机写成顺序代码；生成器表达式惰性省内存但一次性。`yield from` 委托子生成器并能拿其返回值；组合迭代先想 itertools。

## 本章自检

1. 生成器函数调用时执行吗？next 时从哪继续？
2. 生成器为什么省内存？代价是什么？
3. for 循环底层用了哪两个操作？结束信号是什么？
4. 可迭代对象和迭代器有什么区别？怎么判断一个对象是迭代器？
5. `yield from` 比手写内层 for 多了什么能力？

<details><summary>答案</summary>

1. 不执行；从上次 yield 暂停处继续。
2. 惰性逐个产出不全存；只能遍历一次、无下标和 len。
3. `iter()` 拿迭代器，`next()` 逐个取，`StopIteration` 结束。
4. 可迭代对象每次 iter() 给新迭代器可反复遍历；迭代器只有一份进度。`iter(x) is x` 为真即迭代器。
5. 透传 send/throw 信号，并能接收子生成器的 return 值。

</details>
