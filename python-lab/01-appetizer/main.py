# 运行：python python-lab/01-appetizer/main.py
"""阶段 0 Python 学习 · 01：1. 课前甜点。

对应文档：docs/learning/stages/stage0/01-appetizer.md
（Python 官方教程 3.15 中文版第 1 章）
本文件把本章提到的用途各演示一小段：文本查找替换、按规则重命名照片、
高级数据类型（列表/字典）、当计算器用、复用标准模块。
"""

import json
import math

# ---- 自动化任务一：对文本做查找、替换 ----
text = "hello python, hello world"
replaced = text.replace("hello", "你好")
assert replaced == "你好 python, 你好 world"
print(replaced)

# ---- 自动化任务二：按复杂规则重命名、重排序一堆照片文件 ----
photos = ["IMG_20261231_003.jpg", "IMG_20261230_001.jpg", "IMG_20261231_001.jpg"]
renamed = [f"photo-{i:02d}.jpg" for i, _ in enumerate(sorted(photos), start=1)]
assert renamed == ["photo-01.jpg", "photo-02.jpg", "photo-03.jpg"]
print(sorted(photos), "->", renamed)

# ---- 高级数据类型：列表与字典，单一语句表述复杂操作 ----
scores = {"语文": 90, "数学": 85, "英语": 95}
average = sum(scores.values()) / len(scores)
assert average == 90.0
print(scores, "平均分", average)

# ---- 解释型语言、超好用的计算器：表达式直接求值 ----
assert 2 + 2 == 4
assert (50 - 5 * 6) / 4 == 5.0
print("2 + 2 =", 2 + 2)

# ---- 缩进实现代码块分组；无需预声明变量或参数 ----
total = 0
for n in range(1, 11):
    if n % 2 == 0:
        total += n
assert total == 30  # 2+4+6+8+10
print("1..10 中偶数之和", total)

# ---- 标准模块当作开发程序的基础：math 算数、json 存结构化数据 ----
assert math.isqrt(144) == 12
payload = json.dumps(scores, ensure_ascii=False)
assert json.loads(payload) == scores
print(payload)

print("01-appetizer 跑完")
