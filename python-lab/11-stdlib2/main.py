# 运行：python python-lab/11-stdlib2/main.py
"""阶段 0 · 11 标准库概览第二部分：官方教程第 11 章示例（格式化/模板/struct/线程/日志/弱引用/列表工具/decimal）。"""

import bisect
import gc
import heapq
import logging
import pprint
import queue
import reprlib
import struct
import tempfile
import textwrap
import threading
import weakref
import zipfile
from array import array
from collections import deque
from decimal import Decimal, getcontext
from pathlib import Path
from string import Template


class BatchRename(Template):
    """11.2 自定义分隔符的 Template 子类。"""

    delimiter = "%"


class AsyncZip(threading.Thread):
    """11.4 后台压缩线程。"""

    def __init__(self, infile, outfile):
        super().__init__()
        self.infile = infile
        self.outfile = outfile

    def run(self):
        with zipfile.ZipFile(self.outfile, "w", zipfile.ZIP_DEFLATED) as f:
            f.write(self.infile)


class A:
    """11.6 弱引用示例对象。"""

    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return str(self.value)


def main():
    """逐项验证官方示例并打印结果。"""
    # 11.1 输出的格式化
    short = reprlib.repr(set("supercalifragilisticexpialidocious"))
    assert short.endswith(", ...}")
    t = [[ [["black", "cyan"], "white", ["green", "red"]], [["magenta", "yellow"], "blue"]]]
    pretty = pprint.pformat(t, width=30)
    assert "black" in pretty and "\n" in pretty
    doc = (
        "The wrap() method is just like fill() except that it returns "
        "a list of strings instead of one big string with newlines to separate "
        "the wrapped lines."
    )
    filled = textwrap.fill(doc, width=40)
    assert all(len(line) <= 40 for line in filled.splitlines())
    print("reprlib:", short)
    print(filled)

    # 11.2 模板
    tpl = Template("${village}folk send $$10 to $cause.")
    assert tpl.substitute(village="Nottingham", cause="the ditch fund") == (
        "Nottinghamfolk send $10 to the ditch fund."
    )
    tpl2 = Template("Return the $item to $owner.")
    try:
        tpl2.substitute(dict(item="unladen swallow"))
        raise AssertionError("缺占位符应抛 KeyError")
    except KeyError:
        pass
    assert tpl2.safe_substitute(dict(item="unladen swallow")) == "Return the unladen swallow to $owner."
    rename = BatchRename("Ashley_%n%f")
    assert rename.substitute(d="01Jan26", n=0, f=".jpg") == "Ashley_0.jpg"
    print("Template:", tpl.substitute(village="Nottingham", cause="the ditch fund"))

    # 11.3 操作二进制数据记录布局
    packed = struct.pack("<IIIHH", 1, 2, 3, 4, 5)
    assert struct.unpack("<IIIHH", packed) == (1, 2, 3, 4, 5)
    print("struct:", struct.unpack("<IIIHH", packed))

    # 11.4 多线程 + queue 协调
    with tempfile.TemporaryDirectory() as tmp:
        infile = Path(tmp) / "mydata.txt"
        outfile = Path(tmp) / "myarchive.zip"
        infile.write_text("hello", encoding="utf-8")
        background = AsyncZip(str(infile), str(outfile))
        background.start()
        background.join()
        assert outfile.exists()
        with zipfile.ZipFile(outfile) as zf:
            assert len(zf.namelist()) == 1
    q = queue.Queue()
    q.put("task")
    assert q.get() == "task"
    print("threading/queue: 后台 zip 完成")

    # 11.5 日志记录（捕获到列表验证级别过滤，不污染输出）
    records = []

    class ListHandler(logging.Handler):
        def emit(self, record):
            records.append(record.getMessage())

    logger = logging.getLogger("stage0-stdlib2")
    logger.handlers = [ListHandler()]
    logger.setLevel(logging.WARNING)
    logger.propagate = False
    logger.debug("Debugging information")
    logger.warning("Warning:config file %s not found", "server.conf")
    logger.error("Error occurred")
    logger.critical("Critical error -- shutting down")
    assert records == [
        "Warning:config file server.conf not found",
        "Error occurred",
        "Critical error -- shutting down",
    ]
    print("logging:", records)

    # 11.6 弱引用
    a = A(10)
    d = weakref.WeakValueDictionary()
    d["primary"] = a
    assert d["primary"].value == 10
    del a
    gc.collect()
    assert "primary" not in d
    print("weakref: 条目已被自动移除")

    # 11.7 用于操作列表的工具
    arr = array("H", [4000, 10, 700, 22222])
    assert sum(arr) == 26932 and list(arr[1:3]) == [10, 700]
    tasks = deque(["task1", "task2", "task3"])
    tasks.append("task4")
    assert tasks.popleft() == "task1"
    scores = [(100, "perl"), (200, "tcl"), (400, "lua"), (500, "python")]
    bisect.insort(scores, (300, "ruby"))
    assert scores[2] == (300, "ruby")
    data = [1, 3, 5, 7, 9, 2, 4, 6, 8, 0]
    heapq.heapify(data)
    heapq.heappush(data, -5)
    assert [heapq.heappop(data) for _ in range(3)] == [-5, 0, 1]
    print("array/deque/bisect/heapq:", sum(arr), list(tasks), scores)

    # 11.8 十进制浮点算术
    assert round(Decimal("0.70") * Decimal("1.05"), 2) == Decimal("0.74")
    assert round(0.70 * 1.05, 2) == 0.73
    assert Decimal("1.00") % Decimal(".10") == Decimal("0.00")
    assert sum([Decimal("0.1")] * 10) == Decimal("1.0")
    assert 0.1 * 10 == 1.0  # 单次乘法与连加不同，连加见官方示例
    assert (0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 + 0.1 == 1.0) is False
    getcontext().prec = 36
    assert Decimal(1) / Decimal(7) == Decimal("0.142857142857142857142857142857142857")
    print("decimal:", Decimal(1) / Decimal(7))
    print("全部断言通过")


if __name__ == "__main__":
    main()
