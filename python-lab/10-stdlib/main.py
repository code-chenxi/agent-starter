# 运行：python python-lab/10-stdlib/main.py
"""阶段 0 · 10 标准库概览：官方教程第 10 章示例（os/glob/argparse/re/math/datetime/zlib 等）。

互联网访问（10.7）需联网与本地邮件服务器，示例中只导入确认可用，不实际发请求。
"""

import argparse
import datetime as dt
import doctest
import glob
import math
import os
import random
import re
import shutil
import statistics
import sys
import tempfile
import unittest
import zlib
from timeit import Timer


def average(values):
    """计算数字列表的算术平均值

    >>> print(average([20, 30, 70]))
    40.0
    """
    return sum(values) / len(values)


class TestStatisticalFunctions(unittest.TestCase):
    """10.11 unittest 示例。"""

    def test_average(self):
        self.assertEqual(average([20, 30, 70]), 40.0)
        self.assertEqual(round(average([1, 5, 7]), 1), 4.3)
        with self.assertRaises(ZeroDivisionError):
            average([])
        with self.assertRaises(TypeError):
            average(20, 30, 70)


def main():
    """逐项验证官方示例并打印结果。"""
    # 10.1 操作系统接口 / 10.2 文件通配符（在临时目录中演示，不动工作区）
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "data.db")
        dst = os.path.join(tmp, "archive.db")
        with open(src, "wb") as f:
            f.write(b"demo")
        assert shutil.copyfile(src, dst) == dst
        py_files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(tmp, "*.db")))
        assert py_files == ["archive.db", "data.db"]
        print("os/shutil/glob:", os.getcwd(), py_files)

    # 10.3 命令行参数
    parser = argparse.ArgumentParser(prog="top", description="Show top lines from each file")
    parser.add_argument("filenames", nargs="+")
    parser.add_argument("-l", "--lines", type=int, default=10)
    args = parser.parse_args(["--lines=5", "alpha.txt", "beta.txt"])
    assert args.lines == 5 and args.filenames == ["alpha.txt", "beta.txt"]
    print("argparse:", args, "| sys.argv[0] =", sys.argv[0])

    # 10.4 错误输出重定向
    sys.stderr.write("Warning, log file not found starting a new one\n")

    # 10.5 字符串模式匹配
    assert re.findall(r"\bf[a-z]*", "which foot or hand fell fastest") == ["foot", "fell", "fastest"]
    assert re.sub(r"(\b[a-z]+) \1", r"\1", "cat in the the hat") == "cat in the hat"
    assert "tea for too".replace("too", "two") == "tea for two"
    print("re:", re.findall(r"\bf[a-z]*", "which foot or hand fell fastest"))

    # 10.6 数学
    assert math.isclose(math.cos(math.pi / 4), 0.7071067811865476)
    assert math.log(1024, 2) == 10.0
    random.seed(0)  # 固定种子使随机示例可复现、可断言
    assert random.choice(["apple", "pear", "banana"]) in {"apple", "pear", "banana"}
    sample = random.sample(range(100), 10)
    assert len(set(sample)) == 10
    assert 0.0 <= random.random() < 1.0
    assert 0 <= random.randrange(6) < 6
    data = [2.75, 1.75, 1.25, 0.25, 0.5, 1.25, 3.5]
    assert statistics.median(data) == 1.25
    print("math/statistics:", math.cos(math.pi / 4), statistics.mean(data), statistics.variance(data))

    # 10.7 互联网访问：仅确认模块可导入，不联网
    import smtplib  # noqa: F401
    from urllib.request import urlopen  # noqa: F401

    print("urllib.request/smtplib: 可导入（未联网）")

    # 10.8 日期和时间（用官方示例的固定日期断言）
    now = dt.date(2003, 12, 2)
    assert now.strftime("%m-%d-%y. %d %b %Y is a %A on the %d day of %B.") == (
        "12-02-03. 02 Dec 2003 is a Tuesday on the 02 day of December."
    )
    assert (now - dt.date(1964, 7, 31)).days == 14368
    print("datetime:", now, (now - dt.date(1964, 7, 31)).days)

    # 10.9 数据压缩
    s = b"witch which has which witches wrist watch"
    t = zlib.compress(s)
    assert len(s) == 41 and len(t) == 37
    assert zlib.decompress(t) == s and zlib.crc32(s) == 226805979
    print("zlib:", len(s), "->", len(t), zlib.crc32(s))

    # 10.10 性能测量（只确认能测，不对耗时大小下断言）
    t1 = Timer("t=a; a=b; b=t", "a=1; b=2").timeit(number=10000)
    t2 = Timer("a,b = b,a", "a=1; b=2").timeit(number=10000)
    assert t1 > 0 and t2 > 0
    print("timeit:", round(t1, 6), round(t2, 6))

    # 10.11 质量控制
    results = doctest.testmod(verbose=False)
    assert results.failed == 0 and results.attempted >= 1
    suite = unittest.TestLoader().loadTestsFromTestCase(TestStatisticalFunctions)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    assert result.wasSuccessful()
    print("doctest/unittest: 通过")
    print("全部断言通过")


if __name__ == "__main__":
    main()
