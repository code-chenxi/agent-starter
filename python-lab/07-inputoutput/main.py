# 运行：python python-lab/07-inputoutput/main.py
"""阶段 0 Python 学习 · 07：7. 输入与输出（官方教程第 7 章配套代码）。

配套文档：docs/learning/stages/stage0/07-inputoutput.md
覆盖：f-字符串、str.format()、手动格式化、旧式 % 格式化、str()/repr()、
读写文件（with、文件对象方法、seek/tell）、json 保存结构化数据。
文件读写在临时目录进行，不污染仓库。纯标准库，带断言自检。
"""

import json
import math
import tempfile
from pathlib import Path
from string import Template

# ---- 7.1 更复杂的输出格式 ----
year = 2016
event = "Referendum"
assert f"Results of the {year} {event}" == "Results of the 2016 Referendum"

yes_votes = 42_572_654
total_votes = 85_705_149
percentage = yes_votes / total_votes
assert "{:-9} YES votes  {:2.2%}".format(yes_votes, percentage) == " 42572654 YES votes  49.67%"
print(f"Results of the {year} {event}:", "{:2.2%}".format(percentage))

# str() 供人阅读，repr() 适于解释器读取
s = "Hello, world."
assert str(s) == "Hello, world."
assert repr(s) == "'Hello, world.'"
assert str(1 / 7) == "0.14285714285714285"
hello = "hello, world\n"
assert repr(hello) == "'hello, world\\n'"  # repr() 会添加引号和反斜杠
x, y = 10 * 3.25, 200 * 200
assert repr((x, y, ("spam", "eggs"))) == "(32.5, 40000, ('spam', 'eggs'))"

# string.Template：$x 占位符替换
assert Template("$who likes $what").substitute(who="tim", what="kung pao") == "tim likes kung pao"

# ---- 7.1.1 格式字符串字面值（f-字符串）----
assert f"The value of pi is approximately {math.pi:.3f}." == "The value of pi is approximately 3.142."
table = {"Sjoerd": 4127, "Jack": 4098, "Dcab": 7678}
lines = [f"{name:10} ==> {phone:10d}" for name, phone in table.items()]
assert lines[0] == "Sjoerd     ==>       4127"
for line in lines:
    print(line)
animals = "eels"
assert f"My hovercraft is full of {animals}." == "My hovercraft is full of eels."
assert f"My hovercraft is full of {animals!r}." == "My hovercraft is full of 'eels'."
bugs, count, area = "roaches", 13, "living room"
assert f"Debugging {bugs=} {count=} {area=}" == "Debugging bugs='roaches' count=13 area='living room'"

# ---- 7.1.2 字符串的 format() 方法 ----
assert 'We are the {} who say "{}!"'.format("knights", "Ni") == 'We are the knights who say "Ni!"'
assert "{0} and {1}".format("spam", "eggs") == "spam and eggs"
assert "{1} and {0}".format("spam", "eggs") == "eggs and spam"
assert "This {food} is {adjective}.".format(
    food="spam", adjective="absolutely horrible"
) == "This spam is absolutely horrible."
assert "The story of {0}, {1}, and {other}.".format(
    "Bill", "Manfred", other="Georg"
) == "The story of Bill, Manfred, and Georg."
table2 = {"Sjoerd": 4127, "Jack": 4098, "Dcab": 8637678}
assert "Jack: {0[Jack]:d}; Sjoerd: {0[Sjoerd]:d}; Dcab: {0[Dcab]:d}".format(table2) == \
    "Jack: 4098; Sjoerd: 4127; Dcab: 8637678"
assert "Jack: {Jack:d}; Sjoerd: {Sjoerd:d}; Dcab: {Dcab:d}".format(**table2) == \
    "Jack: 4098; Sjoerd: 4127; Dcab: 8637678"
rows = ["{0:2d} {1:3d} {2:4d}".format(i, i * i, i * i * i) for i in range(1, 11)]
assert rows[0] == " 1   1    1" and rows[-1] == "10 100 1000"
for row in rows:
    print(row)

# ---- 7.1.3 手动格式化字符串 ----
manual = [
    f"{repr(i).rjust(2)} {repr(i * i).rjust(3)} {repr(i * i * i).rjust(4)}"
    for i in range(1, 11)
]
assert manual == rows  # 与 format() 版逐行一致
assert "12".zfill(5) == "00012"
assert "-3.14".zfill(7) == "-003.14"
assert "3.14159265359".zfill(5) == "3.14159265359"  # 太长不截断

# ---- 7.1.4 旧式字符串格式化方法 ----
assert "The value of pi is approximately %5.3f." % math.pi == \
    "The value of pi is approximately 3.142."

# ---- 7.2 读写文件（临时目录）----
with tempfile.TemporaryDirectory() as tmp:
    workfile = Path(tmp) / "workfile"

    with open(workfile, "w", encoding="utf-8") as f:
        assert f.write("This is the first line of the file.\n") == 36
        f.write("Second line of the file\n")
    assert f.closed  # with 子句体结束后文件已自动关闭

    with open(workfile, encoding="utf-8") as f:  # mode 省略默认 'r'
        read_data = f.read()
    assert read_data == "This is the first line of the file.\nSecond line of the file\n"

    # 7.2.1 文件对象的方法：read / readline / 迭代 / write / tell / seek
    with open(workfile, encoding="utf-8") as f:
        assert f.readline() == "This is the first line of the file.\n"
        assert f.readline() == "Second line of the file\n"
        assert f.readline() == ""  # 到达文件末尾返回空字符串
    with open(workfile, encoding="utf-8") as f:
        assert [line for line in f] == [
            "This is the first line of the file.\n",
            "Second line of the file\n",
        ]
    with open(workfile, encoding="utf-8") as f:
        assert f.read() != "" and f.read() == ""  # 第二次 read 已到末尾

    textfile = Path(tmp) / "test.txt"
    with open(textfile, "w", encoding="utf-8") as f:
        assert f.write("This is a test\n") == 15
        value = ("the answer", 42)
        assert f.write(str(value)) == 18  # 写入前先转化为字符串

    binfile = Path(tmp) / "binfile"
    with open(binfile, "wb+") as f:  # 二进制模式读写 bytes
        assert f.write(b"0123456789abcdef") == 16
        assert f.seek(5) == 5  # 定位到文件中的第 6 个字节
        assert f.read(1) == b"5"
        assert f.seek(-3, 2) == 13  # 定位到倒数第 3 个字节
        assert f.read(1) == b"d"
        assert f.tell() == 14

    # 关闭后再使用文件对象会失败
    try:
        f.read()
    except ValueError as err:
        assert "closed file" in str(err)
    else:
        raise AssertionError("关闭的文件不应可读")

    # ---- 7.2.2 使用 json 保存结构化数据 ----
    data = [1, "simple", "list"]
    assert json.dumps(data) == '[1, "simple", "list"]'
    jsonfile = Path(tmp) / "data.json"
    with open(jsonfile, "w", encoding="utf-8") as f:
        json.dump({"name": "jack", "scores": [4098, 4127]}, f)  # 序列化到 text file
    with open(jsonfile, encoding="utf-8") as f:
        loaded = json.load(f)  # 再次解码对象
    assert loaded == {"name": "jack", "scores": [4098, 4127]}
    print("json 往返：", loaded)

print("全部断言通过：07-inputoutput")
