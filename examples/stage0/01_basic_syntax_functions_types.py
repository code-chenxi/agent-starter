"""阶段 0 第 1 次：Python 基础语法、函数与类型注解（清单 0.1、0.2）。

配套文档：docs/learning/stages/stage0/01-basic-syntax-functions-types.md
运行方式：在 IDE 里点绿色三角。只用标准库，改坏不影响项目。
看法：每节先看注释再看输出；标「先预测」的地方先猜再对照。
"""

# ============================================================
# 1. 变量与基本类型
# ============================================================
# 变量不用声明类型，赋值即创建；类型跟着值走，可以中途换。
# 一行一句，不用分号；注释以 # 开头。

name = "小明"          # str 字符串
age = 28               # int 整数（任意精度，不溢出）
height = 1.75          # float 浮点数
is_student = False     # bool 布尔，只有 True / False（首字母大写）
nothing = None         # None 表示「没有值」，相当于其他语言的 null

print("== 1. 变量与基本类型 ==")
print(name, age, height, is_student, nothing)
print(type(age), type(height), type(name))   # type() 看类型

age = "二十八"          # 同一变量可以换类型（但别乱换，注解就是防这个的）
print("age 换类型后:", age, type(age))

# ============================================================
# 2. 运算符
# ============================================================

print("\n== 2. 运算符 ==")
print(7 + 3, 7 - 3, 7 * 3, 7 / 3)    # / 永远得到 float
print(7 // 3, 7 % 3, 2 ** 10)        # // 整除，% 取余，** 乘方
print(7 == 3, 7 != 3, 7 > 3, 7 >= 7)  # 比较得到 bool
print(True and False, True or False, not True)  # 逻辑：and / or / not
print(1 < 2 < 3)                     # 可以连写比较

# 先预测：下面两行输出什么？（提示：bool 是 int 的子类，True == 1）
print(True + 1)
print(isinstance(True, int))

# ============================================================
# 3. 字符串
# ============================================================

print("\n== 3. 字符串 ==")
text = "calc 12*8+5"
print(text[0], text[-1])        # 下标从 0 开始，-1 是最后一个
print(text[5:])                 # 切片 [起点:终点)，不含终点；省略终点到末尾
print(text[:4], text[5:9])
print(len(text))                # 长度
print(text.startswith("calc "))  # 项目 mock_llm 就是这么判断工具的
print("  hello  ".strip())      # 去掉两端空白；项目校验纯空白就靠它
print("a,b,c".split(","))       # 按分隔符切成列表
print(",".join(["a", "b", "c"]))  # 列表拼回字符串
print(f"{name} 今年 {age} 岁")   # f-string：花括号里放变量/表达式，最常用
print("ha" * 3)                 # 字符串乘整数 = 重复

# ============================================================
# 4. 列表 list、元组 tuple、字典 dict、集合 set
# ============================================================

print("\n== 4. 容器 ==")
tools = ["calculator", "make_todo"]
tools.append("search")          # 列表可变，append 追加
print(tools, tools[0], len(tools))
print(tools[1:])                # 列表也能切片

point = (3, 4)                  # 元组不可变，常用来表示固定一组值
print(point, point[0])

# 字典：键 -> 值。项目里模型输出 {"tool": ..., "args": {...}} 就是字典。
call = {"tool": "calculator", "args": {"expr": "12*8+5"}}
print(call["tool"], call["args"]["expr"])
print(call.get("missing"))      # get 取不到返回 None，不报错
print(call.get("missing", "默认值"))
call["status"] = "pending"      # 新增/修改键
print(call)

tags = {"python", "fastapi", "python"}  # 集合自动去重
print(sorted(tags), "python" in tags)   # in 判断是否包含

# ============================================================
# 5. 条件判断 if / elif / else
# ============================================================
# 靠缩进分块，没有大括号；条件后面加冒号。
# 假值：False、None、0、""、[]、{} 都算假，其余算真。

print("\n== 5. 条件 ==")
score = 85
if score >= 90:
    level = "优秀"
elif score >= 60:
    level = "及格"
else:
    level = "不及格"
print(level)

user_text = ""
if not user_text:               # 空字符串是假值
    print("输入为空")

# 三元表达式：一行版 if/else
status = "及格" if score >= 60 else "不及格"
print(status)

# ============================================================
# 6. 循环 for / while
# ============================================================

print("\n== 6. 循环 ==")
for tool in tools:              # 直接遍历元素，不用下标
    print("工具:", tool)

for i in range(3):              # range(3) 产生 0,1,2
    print("range:", i)

for i, tool in enumerate(tools):  # enumerate 同时给下标和元素
    print(i, tool)

for key, value in call.items():  # 遍历字典的键值对
    print(key, "=", value)

# 列表推导式：一行生成新列表，[表达式 for 变量 in 序列 if 条件]
squares = [n * n for n in range(5)]
evens = [n for n in range(10) if n % 2 == 0]
print(squares, evens)

count = 0
while count < 3:                # while 条件为真就一直跑，小心死循环
    print("while:", count)
    count += 1                  # 等价于 count = count + 1

for n in range(10):
    if n == 3:
        continue                # 跳过本轮
    if n == 5:
        break                   # 结束整个循环
    print("break/continue:", n)

# ============================================================
# 7. 函数 def、参数、return
# ============================================================
# def 只是登记做法，不执行函数体；调用时才跑。
# return 把值交回调用者；print 只是显示，程序拿不到。
# 没写 return 的函数，返回 None。


def add(a, b):
    return a + b


def greet(name):
    print("hi", name)           # 只 print，不 return


print("\n== 7. 函数 ==")
x = add(2, 3)
print(x)                        # 5
print(add(2, 3) + 10)           # return 的值能继续参与运算
y = greet("小明")               # 先预测：y 是什么？
print(y)                        # None


def make_todo(text, status="pending"):
    """带默认值的参数：不传就用默认值。"""
    return {"task": text, "status": status}


print(make_todo("开会"))
print(make_todo("开会", status="done"))   # 关键字参数：按名字传


def total(*numbers):
    """*numbers 把任意多个位置参数收成元组。"""
    return sum(numbers)


print(total(1, 2, 3, 4))


def show(**kwargs):
    """**kwargs 把任意多个关键字参数收成字典。"""
    return kwargs


print(show(tool="calculator", expr="1+1"))

# 函数本身也是值，可以存进字典、传来传去——项目的 TOOLS 就是这么做的：
TOOLS = {"add": add}
fn = TOOLS["add"]
print(fn(10, 20))

# 作用域：函数内定义的变量外面看不到；参数是函数内的局部变量。
# 下面这行取消注释会报错 NameError，可以试：
# print(a)

# ============================================================
# 8. 类型注解（0.2）
# ============================================================
# 注解写给人、编辑器、FastAPI/Pydantic 看，Python 运行时默认不强制。
# 格式：参数名: 类型，-> 返回类型。


def calculator(expr: str) -> str:
    return f"计算: {expr}"


def find_tool(name: str) -> str | None:
    """str | None 表示「字符串或 None」，项目 ToolCall.tool 就是这么写的。"""
    return name if name in TOOLS else None


def list_tools() -> list[str]:
    return sorted(TOOLS)


def tool_args() -> dict[str, str]:
    return {"expr": "12*8+5"}


print("\n== 8. 类型注解 ==")
print(calculator("12*8+5"))
print(find_tool("add"), find_tool("unknown"))
print(list_tools(), tool_args())

# 注解不强制：传错类型运行时不报错（编辑器会标黄提醒）。
# FastAPI/Pydantic 则会按注解真正校验，不合格返回 422——这正是它们好用的原因。
print(calculator(123))          # 先预测：报错还是照常输出？

print("\n全部跑完。回到配套文档做自测题。")
