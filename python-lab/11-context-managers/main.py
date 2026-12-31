# 运行：python python-lab/11-context-managers/main.py
# 阶段0 Python 学习 · 11：上下文管理器 with（清单 0.6）
import os
import tempfile
import time
from contextlib import contextmanager


class Timer:
    def __enter__(self):
        self.start = time.time()
        return self

    def __exit__(self, *exc):
        print(f"耗时 {time.time() - self.start:.3f}s")
        return False


@contextmanager
def timer2():
    start = time.time()
    try:
        yield
    finally:
        print(f"生成器版耗时 {time.time() - start:.3f}s")


with Timer():
    time.sleep(0.02)

with timer2():
    time.sleep(0.02)

# with 写读文件，出块自动关闭
path = os.path.join(tempfile.gettempdir(), "stage0_demo.txt")
with open(path, "w", encoding="utf-8") as f:
    f.write("hello with")
with open(path, encoding="utf-8") as f:
    print(f.read())
os.remove(path)
print("11 跑完")
