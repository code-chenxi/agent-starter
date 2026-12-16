# 阶段 0 学习计划：前置基础（15 项）

对应清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md) 阶段 0（0.1–0.15）。
节奏：6 次学习，每次 60–90 分钟，总计约 6–8 小时；按每周 3–4 小时算约 2 周。
学法：每项先预测运行结果 → 在 openidea 亲手写一小段并运行 → 对照项目代码 → 口头讲清才算过。只看懂不打勾。

## 第 1 次：函数与类型注解（0.1、0.2）

- 学什么：`def` 定义与调用、参数、缩进、`return` 与 `print` 的区别；`str`、`dict`、`str | None`、`list[...]` 等注解写给谁看（人、编辑器、FastAPI/Pydantic），运行时默认不强制。
- 动手：练习文件里写 `add`、`greet` 并预测输出；给自己写的函数补注解；对照 `agent_tools.py` 的 `make_todo(text: str) -> str` 和 `app.py` 的 `tool: str | None`。
- 验收：能解释为什么没写 `return` 的函数拿到的是 `None`；能读懂项目里所有函数签名。

## 第 2 次：类与装饰器（0.3、0.4）

- 学什么：类是模板、对象是实例、`self` 是什么、继承为什么能复用；装饰器本质是「把函数传进去、返回一个新函数」，`@` 只是语法糖。
- 动手：写一个简单类并实例化；自己写一个打印日志的装饰器并套到函数上；对照 `class AgentRequest(BaseModel)`、`@app.get("/health")`、`@field_validator("text")`。
- 验收：能说清 `@app.get` 在什么时候执行、做了什么；能解释 `AgentRequest` 为什么不用自己写校验代码。

## 第 3 次：异常、with、生成器（0.5、0.6、0.7）

- 学什么：`try/except` 兜底、异常向上抛的路径、`raise`；`with` 自动释放资源；`yield` 逐个产出、和 `return` 一次给完的区别（为后面流式输出打底）。
- 动手：故意触发并捕获一个异常；用 `with` 读一个文件；写一个 `yield` 逐个产出数字的生成器并迭代；对照 `run_once` 的 `try/except` 兜底。
- 验收：能追踪 `calculator` 抛出的 `ValueError` 最后在哪里被接住、变成什么响应。

## 第 4 次：async/await、模块、虚拟环境（0.8、0.9、0.10）

- 学什么：同步等待 vs 异步等待、事件循环一句话模型、`async def` 调用得到的是协程对象；`import` 如何找模块、包与 `__init__.py`；venv 隔离什么、`pyproject.toml` 记录什么。
- 动手：写两个 `async` 假任务用 `asyncio.gather` 并发跑，对比同步耗时；画出 `app.py → agent_tools.py` 的导入关系；看一遍项目 `pyproject.toml` 并说清每段用途。
- 验收：能解释模型调用为什么要用异步；能说清 `.venv` 和全局 Python 的区别、包装到哪里去了。

## 第 5 次：HTTP、JSON、REST（0.11、0.12、0.13）

- 学什么：请求/响应结构、GET/POST 等方法、常用状态码（200/404/422/500）；JSON 的类型与 Python 对象的对应；REST 是用方法和路径表达资源的约定。
- 动手：启动项目后用浏览器 `/docs` 和 PowerShell 分别调 `/health`、`/agent`，故意发错参数看 422 长什么样；把一次请求和响应逐行拆开标注。
- 验收：看到任意一次接口调用，能指出方法、路径、请求体、状态码、响应体各是哪部分。

## 第 6 次：Pydantic、命令行与 Git、阶段验收（0.14、0.15）

- 学什么：`BaseModel` 声明字段即校验、`Field` 约束、校验失败如何变成 422；常用命令与 Git 的工作区/暂存/提交/远程四区模型（推送仍由 Muse 做，用户只需会看状态、Pull 同步）。
- 动手：改一个字段约束并观察 422 变化；给 `ToolCall` 喂缺字段数据看报错；本地看 `git status`、`git diff` 并 Pull 一次。
- 阶段验收：合上笔记，逐项口头讲 0.1–0.15 每项一句话 + 指出项目里对应的代码位置；讲不清的项回炉，不进阶段 1。

## 目录规划

本文件是阶段 0 的入口（计划 + 进度索引）。自学模式：每次学习由 Muse 推送一篇讲解文档（本目录）+ 一份可运行示例代码（仓库根目录 `examples/stage0/`，代码与文档分开、按阶段分子文件夹），学习者 Pull 下来自己看、自己跑，不懂再问。笔记文件学完才建，不预建空文件：

| 次 | 笔记文件（学完后创建） | 内容 |
|---|---|---|
| 第 1 次 | 01–07 共 7 篇（见下） | 0.1 基础语法与函数、0.2 类型注解；代码 `examples/stage0/01–07_*.py` |
| 第 2 次 | `02-classes-and-decorators.md` | 0.3 类、0.4 装饰器 |
| 第 3 次 | `03-exceptions-with-generators.md` | 0.5 异常、0.6 with、0.7 生成器 |
| 第 4 次 | `04-async-modules-venv.md` | 0.8 async/await、0.9 模块、0.10 虚拟环境 |
| 第 5 次 | `05-http-json-rest.md` | 0.11 HTTP、0.12 JSON、0.13 REST |
| 第 6 次 | `06-pydantic-git-and-review.md` | 0.14 Pydantic、0.15 命令行与 Git、阶段验收 |

示例代码进 `examples/stage0/`，与本文档同编号对应；自己改着玩的练习不用提交。

第 1 次按《Python 编程：从入门到实践（第三版）》第 2–8 章结构拆为 7 篇，配套讲义：https://scruel.github.io/pcc_3e_slides/

每篇两份：`提炼版/` 是要点提炼（复习用），`详细版/` 是逐节展开（学习用），同名同编号。

1. 变量和简单的数据类型：[提炼版](提炼版/01-variables-and-types.md)／[详细版](详细版/01-variables-and-types.md)
2. 列表：[提炼版](提炼版/02-lists.md)／[详细版](详细版/02-lists.md)
3. if 语句：[提炼版](提炼版/03-if-statements.md)／[详细版](详细版/03-if-statements.md)
4. 字典：[提炼版](提炼版/04-dictionaries.md)／[详细版](详细版/04-dictionaries.md)
5. 用户输入和 while 循环：[提炼版](提炼版/05-input-and-while.md)／[详细版](详细版/05-input-and-while.md)
6. 函数：[提炼版](提炼版/06-functions.md)／[详细版](详细版/06-functions.md)
7. 类型注解：[提炼版](提炼版/07-type-annotations.md)／[详细版](详细版/07-type-annotations.md)

## 记录方式

- 每学完一项：清单 `fastapi-prerequisites.md` 对应项打勾，笔记写进本目录（`docs/learning/stages/stage0/`），由 Muse 提交推送（走 Issue/PR 流程），用户本地 Pull 同步。
- 已在第 1 周接触过的项（0.5、0.10、0.11、0.12、0.14、0.15）不跳过，但以快速验收为主，讲得清就过。

## 阶段 0 之后

- 阶段 1 官方教程 51 节：只深学 ⭐ 项（约 20 节），其余理解概念、用到再学；与 12 周计划的周任务穿插推进。
- 阶段 2 进阶 39 节、阶段 3 部署 9 节：只学 ⭐ 项，其余按需。
- 阶段 4 配套知识（pytest、httpx、SQLite、日志、Docker、LLM 接口、Agent Loop、评估）：随 12 周项目进度逐项落进代码。
