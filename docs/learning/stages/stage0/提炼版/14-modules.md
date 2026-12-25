# 阶段 0-14：模块与包、导入机制（清单 0.9）

02-复习版。01-学习版见 `../详细版/14-modules.md`。配套代码：`examples/stage0/14_modules.py`。

- **一个 .py 文件就是一个模块**，文件夹加 `__init__.py` 是包（3.3+ 无 __init__ 也能当命名空间包，项目里建议加上）。
- 导入写法：`import json` 用 `json.dumps`；`from json import dumps` 直接用；`import numpy as np` 起别名。
- 导入时模块顶层代码执行一次，之后缓存，重复 import 不重跑。
- `if __name__ == "__main__":` 区分直接运行和被导入：直接跑时 __name__ 是 "__main__"，被导入时是模块名。测试/演示代码放这里。
- 查找顺序：当前目录、标准库、site-packages；同名文件会遮住标准库，别把文件起名 json.py。
- 相对导入 `from . import x` 只在包内用，直接运行包内文件会报错，要用 `python -m 包.模块`。
- 循环导入是常见坑：两个模块互相 import，拆公共部分或延迟导入解决。
- 项目对照：app 包结构、tools 模块拆分、uvicorn app.main:app 就是模块路径。

## 自测题

1. __name__ 什么时候是 "__main__"？
2. 文件起名 json.py 会怎样？
3. 循环导入怎么解？

<details><summary>答案</summary>

1. 直接运行该文件时；被导入时是模块名。
2. 遮住标准库 json，import json 拿到自己的文件。
3. 抽公共模块、延迟到函数内导入、或合并。

</details>
