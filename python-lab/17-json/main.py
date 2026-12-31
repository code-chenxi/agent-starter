# 运行：python python-lab/17-json/main.py
# 阶段0 Python 学习 · 17：JSON 数据格式（清单 0.12）
import io
import json
from datetime import datetime

obj = {"name": "小明", "age": 28, "tools": ["calc", "search"], "vip": True, "note": None}

# ensure_ascii：默认转义中文，设 False 原样输出
print("默认转义:", json.dumps(obj))
print("中文原样:", json.dumps(obj, ensure_ascii=False))

# indent 美化排版（存文件/调试），不带 indent 是紧凑一行（发网络）
s = json.dumps(obj, ensure_ascii=False, indent=2)
print(s)
back = json.loads(s)
print(back["name"], back["vip"], back["note"])

# dump/load 处理文件对象（这里用内存文件演示，不落盘）
buf = io.StringIO()
json.dump(obj, buf, ensure_ascii=False, indent=2)
buf.seek(0)
print("load 读回:", json.load(buf)["name"])

# 类型不完全往返：元组变列表，整数键变字符串键
roundtrip = json.loads(json.dumps({"pair": (1, 2), 7: "seven"}))
print("元组回来是:", type(roundtrip["pair"]).__name__, "| 键 7 回来是:", list(roundtrip)[1], type(list(roundtrip)[1]).__name__)

# datetime 不能直接序列化：先 isoformat，或用 default 兜底
try:
    json.dumps({"at": datetime(2026, 12, 31, 12, 0, 0)})
except TypeError as e:
    print("datetime 直接 dumps 报错:", e)
print("isoformat 后:", json.dumps({"at": datetime(2026, 12, 31, 12, 0, 0).isoformat()}))
print("default 兜底:", json.dumps({"at": datetime(2026, 12, 31, 12, 0, 0)}, default=str))

# 外部 JSON 必须 try
try:
    json.loads("{不是合法JSON}")
except json.JSONDecodeError as e:
    print("解析失败已接住:", e.msg)
print("17 跑完")
