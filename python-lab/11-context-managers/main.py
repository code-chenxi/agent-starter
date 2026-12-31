# 运行：python python-lab/11-context-managers/main.py
# 阶段0 Python 学习 · 11：上下文管理器 with（清单 0.6）
# 内容：__enter__/__exit__ 返回值语义 / @contextmanager / suppress / ExitStack / 多 with
import os
import tempfile
import time
from contextlib import ExitStack, contextmanager, suppress


# ---- 类版：__exit__ 返回 False 不吞异常 ----
class Timer:
    def __enter__(self):
        self.start = time.time()
        return self  # as 变量拿到这个返回值

    def __exit__(self, exc_type, exc_value, traceback):
        print(f"耗时 {time.time() - self.start:.3f}s"
              f"（异常: {exc_type.__name__ if exc_type else '无'}）")
        return False


with Timer() as t:
    assert isinstance(t, Timer)
    time.sleep(0.02)

try:
    with Timer():
        raise ValueError("块里出错")
except ValueError:
    print("异常照常冒泡，__exit__ 已执行清理")
else:
    raise AssertionError("异常不该被吞")


# ---- __exit__ 返回 True 吞异常（只吞指定类型）----
class SuppressValueError:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return exc_type is not None and issubclass(exc_type, ValueError)


with SuppressValueError():
    int("abc")  # ValueError 被吞
print("ValueError 被吞掉")

try:
    with SuppressValueError():
        raise KeyError("别的异常")
except KeyError:
    print("KeyError 不吞，照常冒泡")


# ---- @contextmanager 生成器版 ----
cleaned = []


@contextmanager
def timer2():
    start = time.time()
    try:
        yield "as 拿到的值"
    finally:
        cleaned.append(True)  # 报错也清理
        print(f"生成器版耗时 {time.time() - start:.3f}s")


with timer2() as value:
    assert value == "as 拿到的值"
    time.sleep(0.02)

try:
    with timer2():
        raise RuntimeError("出错")
except RuntimeError:
    pass
assert cleaned == [True, True]  # 两次都清理了


# ---- suppress ----
with suppress(FileNotFoundError):
    os.remove(os.path.join(tempfile.gettempdir(), "stage0_不存在.txt"))
print("suppress: 文件不存在就算了")


# ---- 多 with：逆序关闭 ----
paths = [os.path.join(tempfile.gettempdir(), f"stage0_demo_{i}.txt") for i in range(2)]
with open(paths[0], "w", encoding="utf-8") as fa, open(paths[1], "w", encoding="utf-8") as fb:
    fa.write("hello with")
    fb.write("第二个文件")
assert fa.closed and fb.closed
with open(paths[0], encoding="utf-8") as f:
    assert f.read() == "hello with"
print("多 with 写读完成，出块自动关闭")


# ---- ExitStack：数量运行时才知道 ----
exit_order = []
with ExitStack() as stack:
    files = [stack.enter_context(open(p, encoding="utf-8")) for p in paths]
    stack.callback(exit_order.append, "回调清理")
    contents = [f.read() for f in files]
assert contents == ["hello with", "第二个文件"]
assert all(f.closed for f in files)
assert exit_order == ["回调清理"]
print("ExitStack 读到:", contents, "全部已关闭")

for p in paths:
    os.remove(p)

# for...else：没 break 才跑 else
for name in ["a", "b"]:
    if name == "目标":
        break
else:
    print("for-else: 没找到目标")

print("11 跑完")
