# 阶段0 Python 学习 · 14：模块与包、导入机制（清单 0.9）

参考：《流畅的 Python》无对应主题，本篇参考 Python 官方文档（教程的「模块」与导入系统说明）。配套代码：`python-lab/14-modules/main.py`。讲解与例子均为原创表述，不照抄原文。

## 本节目标

- 分清模块与包，知道 `__init__.py` 的作用。
- 说清导入时发生了什么：查找、执行、缓存。
- 理解 `sys.path` 的构成与同名遮蔽坑。
- 会用相对导入，知道包内文件为什么要用 `python -m` 运行。
- 遇到循环导入知道三种解法。

## 模块与包

**一个 .py 文件就是一个模块**，文件名就是模块名。文件夹是包，传统上要放 `__init__.py`（可以是空的），Python 3.3+ 没有也能当命名空间包，但项目里加上更明确：它标记「这是个包」，且导入包时先执行它。`__init__.py` 里可以统一导出常用名字，让使用者写 `from app import calculator` 而不用记内部文件布局；配合 `__all__` 还能声明包的公开接口。注意别在 `__init__.py` 里堆重逻辑——导入包的任何子模块都会先跑它，太重会拖慢所有导入、还容易引出循环导入。

```python
import json                 # 用 json.dumps
from json import dumps      # 直接 dumps
import json as js           # 别名
from pathlib import Path
```

`from x import *` 不要用，污染命名空间、看不出名字哪来的（除非模块用 `__all__` 明确声明了导出清单，库代码偶尔用）。

## 导入时发生了什么

第一次 import 时，解释器按顺序做三件事：**查找**模块文件、**执行**模块顶层代码一次建好名字表、把模块对象**缓存**进 `sys.modules`。重复 import 直接用缓存不重跑。所以模块顶层别放重活和副作用，定义函数类就好，启动逻辑放 main 函数里。验证缓存：`import json` 两次拿到的是同一个对象，`sys.modules["json"]` 就是它。

## sys.path：去哪找模块

查找顺序由 `sys.path` 列表决定，大致是：

1. 入口脚本所在目录（用 `python -m` 运行时是当前工作目录）；
2. 环境变量 `PYTHONPATH` 里的目录；
3. 标准库目录；
4. site-packages（pip/uv 装的第三方包，虚拟环境里就是 .venv 的那份）。

打印 `sys.path` 就能看到自己机器上的实际顺序，导入问题先看它。**同名遮蔽**是经典坑：自己文件叫 json.py 且在脚本目录，`import json` 就拿到自己的，标准库被挡住，报错还很怪（比如 json 没有 dumps）。文件名避开标准库名（json、random、email、test 等），也避开已装的第三方包名。

另一个常见困惑：在 A 目录能导入、在 B 目录不能——因为入口脚本目录变了，`sys.path[0]` 跟着变。用 `python -m 包.模块` 从项目根运行，路径最可预测。

## `__name__` 与入口

```python
def main():
    print("运行")

if __name__ == "__main__":
    main()
```

直接运行文件时 `__name__` 是 `"__main__"`，被 import 时是模块名（如 `"app.tools"`）。这行判断让文件既能当程序跑、又能被导入复用，演示和自测代码放里面，导入时不执行。包还可以放 `__main__.py`，这样 `python -m 包名` 就能直接运行整个包。

## 相对导入与运行方式

包内模块互相引用用相对导入：一个点是当前包，两个点是上一层包：

```python
from .tools import calculator    # 同包的 tools 模块
from .. import config            # 上一层包的 config
from . import models             # 同包的 models 模块
```

好处是包改名、整体搬移时内部引用不用改。代价：相对导入需要知道「我属于哪个包」（即模块的 `__package__`），**包内文件不能直接当脚本跑**（`python app/main.py` 时 `__package__` 为空，相对导入报错 `attempted relative import with no known parent package`），要用模块方式运行 `python -m app.main`，从项目根目录执行。uvicorn 的 `app.main:app` 就是「模块路径:对象名」。

绝对导入（`from app.tools import calculator`）在任何运行方式下都能用，只要项目根在 `sys.path` 上。项目里二选一保持一致即可，混用容易让人糊涂。

## 循环导入

A import B、B import A，加载到一半名字还没定义就报错（`ImportError: cannot import name ... from partially initialized module`）。三种解法，按推荐顺序：

1. **抽公共部分到第三个模块**：A、B 都依赖 C，C 不依赖它们。循环导入通常是结构问题信号，这是治本。
2. **延迟导入**：把 import 移到函数内部，用到时再导。此时两个模块都已加载完，能绕开。代价是每次调用多一次缓存查询（很便宜），但掩盖结构问题，只作临时手段。
3. **只导入模块、不导入名字**：`import b` 后用 `b.func()`，只要调用时 b 已加载完就没事；出问题的是 `from b import func` 在加载期就要拿到名字。类型注解场景还可用 `typing.TYPE_CHECKING` 把导入限制在类型检查期，运行时不执行。

## 动手练习

打开 `python-lab/14-modules/main.py`，先跑一遍（它会在临时目录现造一个小包演示相对导入），再改：

1. 打印 `sys.path` 前三项，分别从仓库根和 python-lab 目录里运行，对比第一项变化。
2. 在临时包里给 `__init__.py` 加一行导出，让外部能 `from demo_pkg import greet`，验证成功。
3. 故意造循环导入：让两个模块互相 `from .x import 名字`，看报错原文，再用延迟导入修好。
4. 把某个文件改名成 `json.py` 放在脚本同目录运行，观察遮蔽报错，然后改回来。

## 常见坑

- **文件名撞标准库**：json.py、random.py 遮蔽标准库，报错莫名其妙。
- **包内文件直接当脚本跑**：相对导入报错；改 `python -m 包.模块` 并在项目根执行。
- **模块顶层放重活/副作用**：import 就执行，拖慢启动、测试难做；逻辑进函数，入口用 `__name__` 判断。
- **import ***：名字来源不清，还可能覆盖已有名字。
- **改了模块不重启进程**：缓存里是旧代码，交互式环境里尤其明显；重启或用 importlib.reload（有坑，慎用）。
- **__init__.py 太重**：导入任何子模块都先跑它，容易拖慢并引出循环导入；保持轻量，只做导出。

## 项目对照

agent-starter 的 app 包按职责拆模块：main 入口、tools 工具、models 模型。以后加功能先想放哪个模块，入口只组装不堆逻辑。出现循环导入先想是不是职责拆错了，而不是急着延迟导入打补丁。

## 小结

模块是文件、包是带 `__init__.py` 的文件夹；导入 = 按 `sys.path` 查找、执行顶层一次、缓存进 `sys.modules`。`__name__` 判断区分运行与导入；相对导入需要包上下文，包内程序用 `python -m` 从项目根跑；循环导入靠抽公共模块治本、延迟导入救急。

## 本章自检

1. 模块顶层代码什么时候执行、执行几次？缓存在哪？
2. 为什么演示代码放 `__name__` 判断里？
3. 包内文件为什么不能直接运行？正确方式？
4. import * 为什么不用？
5. 循环导入的三种解法分别是什么？哪个治本？

<details><summary>答案</summary>

1. 第一次导入时执行一次，之后走 `sys.modules` 缓存。
2. 被导入时不执行，只在直接运行时跑。
3. 相对导入需要包上下文；用 `python -m 包.模块` 从项目根运行。
4. 污染命名空间，名字来源不清。
5. 抽公共模块（治本）、延迟到函数内导入、只导入模块不导入名字。

</details>
