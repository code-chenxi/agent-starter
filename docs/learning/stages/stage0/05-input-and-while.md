# 阶段0 Python 学习 · 05：用户输入和 while 循环（清单 0.1）

参考：《Python编程：从入门到实践》第 7 章（用户输入和 while 循环）的公开脉络。配套代码：`python-lab/05-input-and-while/main.py`（用预置输入模拟，可直接运行）。本文为原创表述，例子自写，不照抄原书原文与练习。

## 本节目标

- 能用 input() 读输入，并知道返回值永远是字符串、算数前要转换；
- 能写条件明确的 while 循环，并说清初始值、继续条件、推进方式三件事；
- 能用标志变量和 `while True` + break 两种方式控制退出，并选对场景；
- 能用 continue 跳过无效输入，用 input 校验循环拦住不合规输入；
- 能用 while 边取边处理列表、收集输入填字典。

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

`while True` + break 是交互程序的经典结构：先跑起来，满足退出条件再 break。continue 用于跳过无效输入。

### 标志变量：多个退出点时更清楚

```python
active = True
while active:
    text = input("输入 quit 或 exit 退出：")
    cmd = text.strip().lower()
    if cmd in ("quit", "exit"):
        active = False        # 不立刻跳出，本轮剩余代码还会跑完
    elif cmd:
        print(f"你输入了 {text}")
    # 循环条件在下一轮开头才重新判断
```

两种写法的取舍：

- `while True` + break：退出点少（通常一个）、想立刻停，用它，结构最直白；
- 标志变量：退出条件有好几个、或退出前还要做收尾（保存、打印汇总）、或循环条件本身是复合条件（`while active and retries < 3:`），用标志；
- 标志变量的坑：改了标志本轮不会立刻停，标志赋值后面若还有代码会继续执行，不想跑就用 `if/else` 包住或改用 break。

## input 校验循环：不合规就重问

真实输入经常不合规：空的、不是数字、超出范围。校验循环的模式是「问 → 校验 → 不合格提示并重问，合格才 break 出去」：

```python
while True:
    raw = input("请输入 1-100 的整数：").strip()
    if not raw.isdigit():          # 不是纯数字（含负号、小数点都不算）
        print("请输入数字")
        continue
    age = int(raw)
    if not 1 <= age <= 100:        # 范围校验，比较链（03 篇）
        print("超出范围")
        continue
    break                          # 全部通过，带着 age 离开循环
print(f"年龄 {age}")
```

要点：

- 校验顺序从便宜到贵：先判空/格式，再转换，再判范围；转换放校验之后就不会抛 ValueError；
- `str.isdigit()` 判断纯数字字符串，但负数、小数过不了，需要负数就改用 try/except 包 `int()`（异常处理在后续篇章展开）；
- 每条不合格路径都 `continue` 回到提问，合格路径 `break`，循环出口只有一个，读起来最清楚；
- 防无限重问：真实程序常加最大尝试次数，超了就放弃，Agent 的最大轮次限制是同一思路。

## while 处理列表和字典

for 遍历时不能改列表，while 可以边取边删：

```python
queue = ["a", "b", "c"]
while queue:
    task = queue.pop(0)
    print(f"处理 {task}")
```

空列表为假，`while queue:` 取完自动停。收集用户输入填字典也是这个模式：循环问、存、问要不要继续。

## 动手练习

配套代码：`python-lab/05-input-and-while/main.py`（预置输入模拟，不用真敲键盘），先原样跑一遍，再按下面改。答案折叠在题后。

1. **预测题**：示例标志循环里输入依次是 hello、python、quit，打印几行、各是什么？把标志写法改成 `while True` + break，输出应不变。
2. **改法题**：给示例的校验逻辑补一个输入校验循环：用预置列表 `["abc", "", "150", "42"]` 模拟输入，逐个校验 1–100 整数，最终拿到 42 并打印，中间每个不合格的都打印原因。
3. **预测题**：`pets` 里有三个 "cat"，示例用 `while "cat" in pets: pets.remove("cat")` 删光。为什么不能用 for 遍历加 remove？换成推导式 `[p for p in pets if p != "cat"]` 结果一样吗？
4. **改法题**：示例 `while unconfirmed:` 用 pop() 从末尾取，确认顺序是反的。改成 pop(0) 或先 reverse，让 confirmed 保持原顺序，观察差别。

<details><summary>参考答案（先做再看）</summary>

1. 打印 hello、python 两行，quit 只改标志不打印。break 版在 quit 处直接跳出，输出相同。
2. abc 非数字、空串非数字、150 超范围，三次 continue 后 42 通过 break。
3. for 遍历时删元素会跳过下一个（02 篇）；推导式生成新列表，结果一样且更简洁。
4. pop() 得逆序，pop(0) 得原顺序但每次移动剩余元素，大列表慢；先 reverse 再 pop() 兼得。

</details>

## 常见坑

- input 不转换就当数字用；
- while 忘记推进变量变死循环；
- 退出条件写错大小写/空白，用户输入 `Quit ` 退不出去——比较前 `strip().lower()`；
- break 只跳出一层循环，嵌套时注意；
- 标志变量改 False 后本轮代码还会跑完，以为立刻停——要立刻停用 break；
- input 不校验就 `int()`，用户输字母直接 ValueError 崩掉；
- 校验循环忘写合格出口的 break，变成无限重问；
- `while True` 没有任何 break 路径：写之前先想清从哪出去。

## 项目对照

Agent 的对话循环就是 while：读用户输入、调模型、执行工具、把结果喂回去，直到用户退出或模型给出最终答案。最大轮次限制就是防死循环的保险丝，后面周次会加。

## 小结

input() 永远返回字符串，转换前先校验。while 适合次数不确定的场景，写之前想清初始值、继续条件、推进方式，防死循环。退出有两种：`while True` + break 立刻停，标志变量适合多退出点与收尾。校验循环是「问—校验—不合格 continue、合格 break」的固定模式。while 还能边取边处理列表、收集输入填字典。

## 本章自检

1. input() 返回什么类型？要做算术怎么办？
2. while 死循环最常见的原因是什么？怎么强停？
3. break 和 continue 的区别？
4. 为什么退出判断前要 strip().lower()？
5. 标志变量和 `while True` + break 分别适合什么场景？标志改 False 后本轮还跑不跑？
6. input 校验循环的固定结构是什么？校验顺序为什么先格式后转换？
7. `while queue:` 为什么取完自动停？

<details><summary>答案</summary>

1. 永远字符串。int()/float() 转换。
2. 条件变量没更新。Ctrl+C。
3. break 跳出整个循环，continue 跳过本轮。
4. 防空格和大小写导致匹配不上。
5. break 适合单退出点、立刻停；标志适合多退出点、要收尾、复合条件。改 False 后本轮剩余代码还会跑完，下一轮开头才停。
6. 问→校验→不合格提示并 continue→合格 break。先判格式再转换，转换就不会抛 ValueError。
7. 空列表为假，条件不成立循环结束。

</details>
