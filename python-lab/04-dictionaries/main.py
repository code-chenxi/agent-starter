# 运行：python python-lab/04-dictionaries/main.py
"""阶段0 Python 学习 · 04：字典（清单 0.1；参考《从入门到实践》第 6 章结构）。

配套文档：docs/learning/stages/stage0/04-dictionaries.md
"""

# ---- 创建与访问：键 -> 值，键不存在用 [] 会 KeyError ----
alien = {"color": "green", "points": 5}
print(alien["color"], alien["points"])
print(alien.get("speed"))                 # get 取不到返回 None
print(alien.get("speed", "No speed value assigned."))

# 添加、修改、删除键值对
alien["x_position"] = 0
alien["y_position"] = 25
alien["color"] = "yellow"
print(alien)
del alien["points"]
print(alien)

# 用字典存对象状态：根据速度移动（书中经典例子）
alien = {"x_position": 0, "y_position": 25, "speed": "medium"}
if alien["speed"] == "slow":
    x_increment = 1
elif alien["speed"] == "medium":
    x_increment = 2
else:
    x_increment = 3
alien["x_position"] += x_increment
print(f"New x-position: {alien['x_position']}")

# ---- 遍历：items 键值对，keys 键，values 值 ----
favorite_languages = {
    "jen": "python", "sarah": "c", "edward": "rust", "phil": "python",
}
for name, language in favorite_languages.items():
    print(f"{name.title()}'s favorite language is {language.title()}.")
for name in sorted(favorite_languages.keys()):   # 按键排序遍历
    print(name.title())
for language in set(favorite_languages.values()):  # set 去重
    print(language.title())

# ---- 嵌套：字典列表、字典里存列表、字典里存字典 ----
aliens = []
for n in range(3):
    aliens.append({"color": "green", "points": 5, "speed": "slow"})
for a in aliens[:2]:
    if a["color"] == "green":
        a["color"] = "yellow"
        a["speed"] = "medium"
        a["points"] = 10
print(aliens)

pizza = {"crust": "thick", "toppings": ["mushrooms", "extra cheese"]}
print(f"You ordered a {pizza['crust']}-crust pizza with:")
for topping in pizza["toppings"]:
    print("\t" + topping)

users = {
    "aeinstein": {"first": "albert", "last": "einstein", "location": "princeton"},
    "mcurie": {"first": "marie", "last": "curie", "location": "paris"},
}
for username, info in users.items():
    print(username, info["first"].title(), info["last"].title(), info["location"].title())

# 项目对照：模型输出就是嵌套字典
call = {"tool": "calculator", "args": {"expr": "12*8+5"}}
print(call["tool"], call["args"]["expr"], call.get("reply", ""))

print("04 跑完")
