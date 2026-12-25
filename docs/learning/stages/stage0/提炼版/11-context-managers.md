# 阶段 0-11：上下文管理器 with（清单 0.6）

02-复习版。01-学习版见 `../详细版/11-context-managers.md`。配套代码：`examples/stage0/11_context_managers.py`。

- `with` 保证资源用完自动释放，哪怕中途报错：`with open("a.txt") as f:` 块结束自动关文件。
- 原理：对象实现 `__enter__`（进入时调用，返回值赋给 as 变量）和 `__exit__`（退出时调用，负责清理）。
- 常见场景：文件、数据库连接、锁、临时目录、计时。
- `@contextmanager` 装饰器用生成器写上下文管理器：yield 前是进入、yield 后是退出，中间 try/finally 保证清理。
- 多个资源一行开：`with open(a) as fa, open(b) as fb:`。
- 项目对照：读配置、写日志、数据库会话、HTTP 客户端都用 with，避免连接泄漏。

## 自测题

1. with 块里报错，文件还会关吗？
2. __enter__ 和 __exit__ 分别什么时候调用？
3. @contextmanager 里 yield 起什么作用？

<details><summary>答案</summary>

1. 会，__exit__ 无论如何执行。
2. 进入 with 时和退出 with 时。
3. 分界点：yield 前进入逻辑，yield 的值给 as 变量，yield 后退出清理。

</details>
