# 运行：python python-lab/05-input-and-while/main.py
"""阶段0 Python 学习 · 05：用户输入和 while 循环（清单 0.1；参考《从入门到实践》第 7 章结构）。

配套文档：docs/learning/stages/stage0/05-input-and-while.md
注意：input() 需要交互输入，本文件用预设列表模拟输入，方便直接运行看结果；
真实写法在注释里，去掉模拟即可在控制台自己试。
"""

# ---- input()：返回值永远是字符串，数值要 int()/float() 转换 ----
# 真实写法：
#   name = input("Please enter your name: ")
#   age = int(input("How old are you? "))
# 模拟：把用户会输入的内容预先放进列表，逐个取出
fake_inputs = iter(["Eric", "21", "quit"])


def fake_input(prompt):
    value = next(fake_inputs)
    print(prompt + value)
    return value


name = fake_input("Please enter your name: ")
print(f"Hello, {name}!")
age = int(fake_input("How old are you? "))
print(age >= 18, age % 2 == 0)      # % 判断奇偶

# ---- while 循环与退出：break、标志、continue ----
current = 0
while current < 5:
    current += 1
    if current % 2 == 0:
        continue                    # 跳过偶数
    print(current)

# 标志控制循环（多个条件共同决定是否继续时好用）
prompt = "Tell me something, and I will repeat it back. Enter 'quit' to end: "
fake_inputs = iter(["hello", "python", "quit"])
active = True
while active:
    message = fake_input(prompt)
    if message == "quit":
        active = False
    else:
        print(message)

# ---- while 处理列表：移动元素、删除所有指定值 ----
unconfirmed = ["alice", "brian", "candace"]
confirmed = []
while unconfirmed:
    user = unconfirmed.pop()        # 从末尾取出并移走
    print(f"Verifying user: {user.title()}")
    confirmed.append(user)
print(confirmed)

pets = ["dog", "cat", "dog", "goldfish", "cat", "rabbit", "cat"]
while "cat" in pets:
    pets.remove("cat")              # remove 只删一个，循环删全部
print(pets)

# 用字典收集输入（模拟一次问卷）
responses = {}
fake_inputs = iter(["yes", "no"])
for person in ["alice", "bob"]:
    responses[person] = fake_input(f"{person}, would you like to climb a mountain? ")
print(responses)

# 项目对照：agent_tools.py 末尾就是 while True + input + break 退出
# ---- while True + break：与标志写法对照 ----
fake_inputs = iter(["hello", "python", "QUIT "])
seen = []
while True:
    message = fake_input(prompt)
    if message.strip().lower() == "quit":      # 归一化后再判退出
        break
    seen.append(message)
assert seen == ["hello", "python"]
print(seen)

# ---- input 校验循环：不合规重问，合格 break（预置输入模拟） ----
fake_inputs = iter(["abc", "", "150", "42"])
attempts = 0
while True:
    raw = fake_input("请输入 1-100 的整数：").strip()
    attempts += 1
    if not raw.isdigit():
        print("请输入数字")
        continue
    value = int(raw)
    if not 1 <= value <= 100:                  # 比较链判范围
        print("超出范围")
        continue
    break
assert value == 42 and attempts == 4
print(f"校验通过：{value}，共尝试 {attempts} 次")

# ---- 标志变量多退出点 ----
fake_inputs = iter(["run", "exit"])
active = True
steps = []
while active:
    cmd = fake_input("命令（exit/quit 退出）：").strip().lower()
    if cmd in ("quit", "exit"):
        active = False                         # 本轮剩余代码还会跑完
    else:
        steps.append(cmd)
assert steps == ["run"]
print(steps)

print("05 跑完")
