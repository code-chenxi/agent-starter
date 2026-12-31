# 运行：python python-lab/17-json/main.py
# 阶段0 Python 学习 · 17：JSON 数据格式（清单 0.12）
import json

obj = {"name": "小明", "age": 28, "tools": ["calc", "search"], "vip": True, "note": None}
s = json.dumps(obj, ensure_ascii=False, indent=2)
print(s)
back = json.loads(s)
print(back["name"], back["vip"], back["note"])

try:
    json.loads("{不是合法JSON}")
except json.JSONDecodeError as e:
    print("解析失败已接住:", e.msg)
print("17 跑完")
