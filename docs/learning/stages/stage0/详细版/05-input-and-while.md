# 阶段 0-05 01-学习版：用户输入和 while 循环（清单 0.1）

参考结构：《Python 编程：从入门到实践（第三版）》第 7 章。02-复习版见 `../提炼版/05-input-and-while.md`。配套代码：`examples/stage0/05_input_and_while.py`（用预置输入模拟，可直接运行）。讲解与例子均为自写。

## input() 拿用户输入

```python
name = input("你叫什么名字？")
print(f"你好，{name}")
age = int(input("你几岁？"))   # 要算数先转 int
```

**input() 返回值永远是字符串**，哪怕用户输入的是数字。不转就做算术会报错或得到字符串拼接。转换失败（用户输了字母）抛 ValueError，真实程序要捕获处理（阶段 0 后面异常处理）。

提示文字写清楚要什么格式；输入后常先 `strip()` 去空白再判断。

## while 循环

for 遍历已知集合，while 在条件为真时一直跑，适合次数不确定的场景：

```python
count = 0
while count < 5:
    print(count)
    count += 1
```

**while 最容易写成死循环**：忘记更新条件变量，条件永远为真。写 while 先想清楚三件事：初始值、继续条件、每轮怎么推进。终端里死循环按 Ctrl+C 强停。

## 退出方式：break 与 continue

```python
while True:
    text = input("输入 quit 退出：")
    if text == "quit":
        break          # 立刻跳出循环
    if not text.strip():
        continue       # 跳过本轮剩余部分，进入下一轮
    print(f"你输入了 {text}")
```

`while True` + break 是交互程序的经典结构：先跑起来，满足退出条件再 break。continue 用于跳过无效输入。标志变量是另一种写法：`active = True`，条件里判 active，内部改 False 退出，适合多个退出点。

## while 处理列表和字典

for 遍历时不能改列表，while 可以边取边删：

```python
queue = ["a", "b", "c"]
while queue:
    task = queue.pop(0)
    print(f"处理 {task}")
```

空列表为假，`while queue:` 取完自动停。收集用户输入填字典也是这个模式：循环问、存、问要不要继续。

## 常见坑

- input 不转换就当数字用；
- while 忘记推进变量变死循环；
- 退出条件写错大小写/空白，用户输入 `Quit ` 退不出去——比较前 `strip().lower()`；
- break 只跳出一层循环，嵌套时注意。

## 项目对照

Agent 的对话循环就是 while：读用户输入、调模型、执行工具、把结果喂回去，直到用户退出或模型给出最终答案。最大轮次限制就是防死循环的保险丝，后面周次会加。

## 本章自检

1. input() 返回什么类型？要做算术怎么办？
2. while 死循环最常见的原因是什么？怎么强停？
3. break 和 continue 的区别？
4. 为什么退出判断前要 strip().lower()？

<details><summary>答案</summary>

1. 永远字符串。int()/float() 转换。
2. 条件变量没更新。Ctrl+C。
3. break 跳出整个循环，continue 跳过本轮。
4. 防空格和大小写导致匹配不上。

</details>
