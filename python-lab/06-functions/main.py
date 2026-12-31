# 运行：python python-lab/06-functions/main.py
"""阶段0 Python 学习 · 06：函数（清单 0.1；参考《从入门到实践》第 8 章结构）。

配套文档：docs/learning/stages/stage0/06-functions.md
"""

# ---- 定义与调用：def 登记做法，调用才执行；文档字符串说明用途 ----


def greet_user():
    """显示简单的问候语。"""
    print("Hello!")


greet_user()


def greet_user_by_name(username):
    """username 是形参；调用时传入的 'jesse' 是实参。"""
    print(f"Hello, {username.title()}!")


greet_user_by_name("jesse")

# ---- 位置实参 vs 关键字实参；默认值必须放在必选参数后面 ----


def describe_pet(animal_type, pet_name):
    print(f"I have a {animal_type}. My {animal_type}'s name is {pet_name.title()}.")


describe_pet("hamster", "harry")                    # 位置：顺序决定对应关系
describe_pet(pet_name="harry", animal_type="hamster")  # 关键字：顺序无所谓


def describe_pet_default(pet_name, animal_type="dog"):
    print(f"I have a {animal_type}. My {animal_type}'s name is {pet_name.title()}.")


describe_pet_default("willie")
describe_pet_default("harry", "hamster")

# ---- 返回值：return 交回调用者；没写 return 返回 None ----


def get_formatted_name(first_name, last_name, middle_name=""):
    """可选中间名：默认空字符串，传了才拼进去。"""
    if middle_name:
        full_name = f"{first_name} {middle_name} {last_name}"
    else:
        full_name = f"{first_name} {last_name}"
    return full_name.title()


print(get_formatted_name("jimi", "hendrix"))
print(get_formatted_name("john", "hooker", "lee"))


def build_person(first_name, last_name, age=None):
    """返回字典；可选信息先给 None，有值再加。"""
    person = {"first": first_name, "last": last_name}
    if age:
        person["age"] = age
    return person


print(build_person("jimi", "hendrix", age=27))


def only_print():
    print("只显示，不返回")


print(only_print())   # 先预测：打印什么？（None）

# ---- 传递列表：函数内修改会影响原列表；传副本 [:] 可保护原列表 ----


def print_models(unprinted, completed):
    while unprinted:
        current = unprinted.pop()
        print(f"Printing model: {current}")
        completed.append(current)


designs = ["phone case", "robot pendant", "dodecahedron"]
completed = []
print_models(designs[:], completed)   # 传副本，原列表保留
print(designs, completed)

# ---- 任意数量实参：*args 收元组，**kwargs 收字典 ----


def make_pizza(size, *toppings):
    print(f"Making a {size}-inch pizza with:")
    for topping in toppings:
        print(f"- {topping}")


make_pizza(16, "pepperoni")
make_pizza(12, "mushrooms", "green peppers", "extra cheese")


def build_profile(first, last, **user_info):
    user_info["first_name"] = first
    user_info["last_name"] = last
    return user_info


print(build_profile("albert", "einstein", location="princeton", field="physics"))

# 函数也是值：存进字典按名字分发——项目 TOOLS 就是这个机制
TOOLS = {"greet": greet_user_by_name}
TOOLS["greet"]("chenxi")

# 作用域：函数内变量外面看不到
# print(username)   # 取消注释会 NameError

print("06 跑完")
