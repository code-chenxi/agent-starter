# 阶段 0 Python 学习：学习计划

按 Python 官方教程 3.15 中文版 16 章顺序学，正文为官方原文（© Python Software Foundation，PSF 许可），官方入口 https://docs.python.org/zh-cn/3.15/tutorial/ 。配套代码在仓库根 `python-lab/`，每章一个 `main.py`，边读边跑。勾选只在总清单 `../../fastapi-prerequisites.md` 打勾，以每章验收过关为准。官方未覆盖的主题（类型注解、装饰器、async 等）在配套知识杂项，学完本阶段、进阶段 1 前补。

## 1. 入门（第 1–3 章）

先知道 Python 能干什么、怎么进解释器，再把基本语法过一遍。

<details class="fold-list" open>
<summary>本组章节（3 章）</summary>

- [1. 课前甜点](01-appetizer.md)：Python 的定位与适用场景。验收：能说清为什么拿它写后端与 Agent。代码 `python-lab/01-appetizer/main.py`
- [2. 使用 Python 的解释器](02-interpreter.md)：启动解释器、脚本参数、编码声明。验收：能在终端进交互模式并运行一个 `.py` 文件。代码 `python-lab/02-interpreter/main.py`
- [3. Python 速览](03-introduction.md) ⭐：数字、字符串、列表与第一批语法。验收：不查文档写出列表增删改查与字符串切片。代码 `python-lab/03-introduction/main.py`

</details>

## 2. 语言核心（第 4–6 章）

控制流、数据结构、模块——后面所有代码的地基，⭐ 三章深学。

<details class="fold-list">
<summary>本组章节（3 章）</summary>

- [4. 更多控制流工具](04-controlflow.md) ⭐：`if`/`for`/`while`、函数定义、参数与解包。验收：能写带默认参数与 `*args`/`**kwargs` 的函数并解释作用域。代码 `python-lab/04-controlflow/main.py`
- [5. 数据结构](05-datastructures.md) ⭐：列表、元组、集合、字典与推导式。验收：能选对容器并用推导式替代简单循环。代码 `python-lab/05-datastructures/main.py`
- [6. 模块](06-modules.md) ⭐：`import`、包与 `__name__`。验收：能把代码拆成两个模块互相调用且不循环导入。代码 `python-lab/06-modules/main.py`

</details>

## 3. 输入输出与异常（第 7–8 章）

格式化输出、文件读写、异常处理，写真实程序天天用。

<details class="fold-list">
<summary>本组章节（2 章）</summary>

- [7. 输入与输出](07-inputoutput.md)：f-string 格式化、文件读写与 JSON。验收：能把字典写进 JSON 文件再读回来。代码 `python-lab/07-inputoutput/main.py`
- [8. 错误和异常](08-errors.md) ⭐：`try`/`except`/`finally`、自定义异常。验收：能区分语法错误与异常，并给文件操作加兜底。代码 `python-lab/08-errors/main.py`

</details>

## 4. 类与标准库（第 9–11 章）

面向对象入门，再扫一遍标准库知道有什么现成轮子。

<details class="fold-list">
<summary>本组章节（3 章）</summary>

- [9. 类](09-classes.md) ⭐：类、实例、继承、迭代器与生成器。验收：能写一个带 `__init__` 与方法的类并解释 `self`。代码 `python-lab/09-classes/main.py`
- [10. 标准库概览](10-stdlib.md)：`os`、`sys`、正则、数学、日期时间。验收：遇到路径、时间、正则需求先想标准库模块名。代码 `python-lab/10-stdlib/main.py`
- [11. 标准库概览 --- 第二部分](11-stdlib2.md)：输出格式化、日志、多线程、十进制浮点。验收：能用 `logging` 替代 `print` 调试。代码 `python-lab/11-stdlib2/main.py`

</details>

## 5. 环境与进阶（第 12–16 章）

虚拟环境是必修，其余按需查阅，不必深学。

<details class="fold-list">
<summary>本组章节（5 章）</summary>

- [12. 虚拟环境和包](12-venv.md)：`venv` 创建与 `pip` 管理包。验收：能独立建虚拟环境、装包并导出依赖清单。代码 `python-lab/12-venv/main.py`
- [13. 接下来？](13-whatnow.md)：官方指的后续学习资源。验收：知道查文档与标准库参考的入口。代码 `python-lab/13-whatnow/main.py`
- [14. 交互式编辑和编辑历史](14-interactive.md)：Tab 补全与历史记录。验收：能在交互模式补全并调出上一条命令。代码 `python-lab/14-interactive/main.py`
- [15. 浮点算术：问题和限制](15-floatingpoint.md)：二进制浮点的表示误差。验收：能解释 `0.1 + 0.2 != 0.3` 并知道金额计算用什么。代码 `python-lab/15-floatingpoint/main.py`
- [16. 附录](16-appendix.md)：交互模式细节附录。验收：按需查阅即可。代码 `python-lab/16-appendix/main.py`

</details>

验收（整阶段）：⭐ 章节（3、4、5、6、8、9）验收全过，能独立写一个读 JSON、处理异常、用类组织代码的小脚本，再进阶段 1。
