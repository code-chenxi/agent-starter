# 阶段 0-05：用户输入和 while 循环（清单 0.1）

参考结构：《从入门到实践》第 7 章。配套代码：`examples/stage0/05_input_and_while.py`（用预设列表模拟输入，可直接运行；真实 `input()` 写法在代码注释里）。

## input()

`name = input("Please enter your name: ")`，括号里是提示语。**返回值永远是字符串**，要数值必须 `int()`/`float()` 转换；转换失败抛 `ValueError`。`%` 取余可判奇偶：`n % 2 == 0`。

## while 循环

for 遍历已知序列，while 在条件为真时一直跑，适合「不知道要跑几次」的场景：等用户输入 quit、列表处理完为止。

退出方式三种：

- 条件本身变假：`while current < 5:`
- `break` 立即结束整个循环
- 标志变量：`active = True`，多处可置 False，适合多个退出条件

`continue` 跳过本轮、继续下一轮。**while 最容易写成死循环**：循环体里必须有让条件最终变假的语句。

## while 处理列表与字典

- 移动元素：`while unconfirmed: user = unconfirmed.pop()`，逐个移入已确认列表——for 遍历时改列表会出问题，while + pop 是标准做法。
- 删除所有指定值：`while "cat" in pets: pets.remove("cat")`，因为 remove 只删一个。
- 收集输入存字典：循环里逐个问、逐个存。

项目对照：`agent_tools.py` 末尾交互模式就是 `while True` + `input("> ")` + 输入 quit 时 break；FastAPI 接口则把 input 换成了 HTTP 请求体，本质都是外部输入、都要校验。

## 自测题

1. `age = input("How old? ")` 后 `age + 1` 为什么报错？怎么改？
2. break 和 continue 区别？
3. 为什么移动列表元素用 while + pop 而不是 for？
4. `while "cat" in pets: pets.remove("cat")` 为什么不用 for + remove？

<details><summary>答案</summary>

1. input 返回字符串，字符串加整数报错。改 `age = int(input(...))`。
2. break 结束整个循环；continue 只跳过本轮。
3. for 遍历中修改列表会漏元素/错位；while + pop 每次取走一个，直到取空。
4. for 遍历中删除同样会漏删；while 判断还存在就继续删，直到删完。

</details>
