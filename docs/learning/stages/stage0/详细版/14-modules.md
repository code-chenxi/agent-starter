# 阶段 0-14 01-学习版：模块与包、导入机制（清单 0.9）

02-复习版见 `../提炼版/14-modules.md`。配套代码：`examples/stage0/14_modules.py`。讲解与例子均为自写。

## 模块与包

**一个 .py 文件就是一个模块**，文件名就是模块名。文件夹是包，传统上要放 `__init__.py`（可以是空的），Python 3.3+ 没有也能当命名空间包，但项目里加上更明确，`__init__.py` 里可以统一导出常用名字。

```python
import json                 # 用 json.dumps
from json import dumps      # 直接 dumps
import json as js           # 别名
from pathlib import Path
```

`from x import *` 不要用，污染命名空间、看不出名字哪来的。

## 导入时发生了什么

第一次 import 时模块顶层代码**执行一次**，建好名字表缓存起来，重复 import 直接用缓存不重跑。所以模块顶层别放重活和副作用，定义函数类就好，启动逻辑放 main 函数里。

查找顺序：当前脚本目录 → 环境变量 PYTHONPATH → 标准库 → site-packages（pip 装的）。**同名遮蔽**是经典坑：自己文件叫 json.py，`import json` 就拿到自己的，标准库被挡住。文件名避开标准库名。

## __name__ 与入口

```python
def main():
    print("运行")

if __name__ == "__main__":
    main()
```

直接运行文件时 `__name__` 是 `"__main__"`，被 import 时是模块名。这行判断让文件既能当程序跑、又能被导入复用，演示和自测代码放里面，导入时不执行。

## 相对导入与运行方式

包内模块互相引用用相对导入 `from .tools import calculator`、`from .. import config`。代价：包内文件不能直接当脚本跑（相对导入会报错），要用模块方式运行 `python -m app.main`，从项目根目录执行。uvicorn 的 `app.main:app` 就是「模块路径:对象名」。

## 循环导入

A import B、B import A，加载到一半名字还没定义就报错。解法：把公共部分抽到第三个模块；或把 import 延迟到函数内部（用到时再导）；或重新拆分职责。循环导入通常是结构问题信号。

## 项目对照

agent-starter 的 app 包按职责拆模块：main 入口、tools 工具、models 模型。以后加功能先想放哪个模块，入口只组装不堆逻辑。

## 本章自检

1. 模块顶层代码什么时候执行、执行几次？
2. 为什么演示代码放 __name__ 判断里？
3. 包内文件为什么不能直接运行？正确方式？
4. import * 为什么不用？

<details><summary>答案</summary>

1. 第一次导入时执行一次，之后走缓存。
2. 被导入时不执行，只在直接运行时跑。
3. 相对导入需要包上下文；用 python -m 包.模块。
4. 污染命名空间，名字来源不清。

</details>
