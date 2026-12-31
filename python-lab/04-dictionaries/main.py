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

# ---- 遍历三件套细看：keys / values / items 与视图 ----
user = {"name": "ada", "age": 28, "city": "london"}
assert list(user.keys()) == ["name", "age", "city"]
assert list(user.values()) == ["ada", 28, "london"]
assert list(user.items()) == [("name", "ada"), ("age", 28), ("city", "london")]
assert [k for k in sorted(user)] == ["age", "city", "name"]   # 按键排序遍历
langs = {"jen": "python", "sarah": "c", "phil": "python"}
assert sorted(set(langs.values())) == ["c", "python"]          # 值去重
for key, value in user.items():
    print(key, value)

# ---- setdefault：分组「没有就建」；get 计数 ----
groups = {}
for person, lang in [("ada", "python"), ("bob", "c"), ("cy", "python")]:
    groups.setdefault(lang, []).append(person)
assert groups == {"python": ["ada", "cy"], "c": ["bob"]}
counts = {}
for word in ["a", "b", "a"]:
    counts[word] = counts.get(word, 0) + 1     # get 只读不写，计数更顺
assert counts == {"a": 2, "b": 1}
print(groups, counts)

# ---- 嵌套三形态与逐层 get 兜底 ----
records = [{"name": "ada", "tools": ["calc", "search"]}, {"name": "bob", "tools": ["weather"]}]
assert records[0]["tools"][1] == "search"
by_id = {"u1": {"name": "ada"}, "u2": {"name": "bob"}}
assert by_id["u1"]["name"] == "ada"
call2 = {"tool": "calculator", "args": {"expr": "1+1"}}
assert call2.get("args", {}).get("expr") == "1+1"
assert call2.get("missing", {}).get("expr") is None   # 中间缺层也不崩
records[0]["tools"].append("translate")        # 改里层直接生效
assert records[0]["tools"][-1] == "translate"
print(records)

print("04 跑完")
