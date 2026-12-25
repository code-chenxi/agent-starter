# 阶段 0-12 01-学习版：生成器与迭代器（清单 0.7）

02-复习版见 `../提炼版/12-generators.md`。配套代码：`examples/stage0/12_generators.py`。讲解与例子均为自写。

## 迭代器与 for 的底层

能被 for 遍历的对象叫可迭代对象，`iter()` 把它变成迭代器，`next()` 逐个取值，取完抛 StopIteration，for 捕获它结束循环：

```python
it = iter([10, 20, 30])
print(next(it))   # 10
print(next(it))   # 20
```

列表、字符串、字典、文件都是可迭代的。理解这层，生成器就顺了。

## 生成器：带 yield 的函数

```python
def countdown(n):
    while n > 0:
        yield n
        n -= 1

gen = countdown(3)     # 调用不执行函数体
print(next(gen))       # 3，跑到 yield 暂停
print(next(gen))       # 2，从暂停处继续
print(list(gen))       # [1]，取完剩余
```

**yield 是暂停并吐值**，局部变量状态保留，下次 next 从暂停处继续。函数里只要有 yield，它就是生成器函数，调用只返回生成器对象。return 在生成器里表示结束（值挂在 StopIteration 上，一般不用）。

## 为什么用生成器：惰性

列表推导式立刻把所有值算出来占内存；生成器用到才算一个。处理大文件逐行读、无限序列、流水线加工都靠它：

```python
squares = (x * x for x in range(10**9))   # 不占内存
print(next(squares))
```

生成器表达式就是圆括号版推导式。代价：**只能遍历一次**，耗尽就空；没有下标、没有 len，要反复用先转 list。

## yield from 与流水线

```python
def chain(*iterables):
    for it in iterables:
        yield from it
```

`yield from` 把子迭代器的值逐个转交。生成器可以串联：一个生成、一个过滤、一个变换，数据流过管道，每步只处理一个值，内存恒定。

## 项目对照

模型流式输出逐 token 返回，本质是生成器；FastAPI 的 StreamingResponse 接收生成器逐块发送。读大日志、批量处理消息也用生成器避免一次全载入。

## 本章自检

1. 生成器函数调用时执行吗？next 时从哪继续？
2. 生成器为什么省内存？代价是什么？
3. for 循环底层用了哪两个操作？

<details><summary>答案</summary>

1. 不执行；从上次 yield 暂停处继续。
2. 惰性逐个产出不全存；只能遍历一次、无下标。
3. iter() 拿迭代器，next() 逐个取，StopIteration 结束。

</details>
