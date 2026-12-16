# 第 1 周学习笔记：Python 坑与计算器原理

## bool 是 int 的子类

Python 里 `isinstance(True, int)` 为真，`True + 1 == 2`。计算器若只判断「是不是数字」，`calc True+1` 会算出 2。修复：先单独拒绝 bool，再判断 int/float。顺序不能反。

## 浮点非有限值

- `1e999` 解析为 `inf`（无穷大），不是报错
- `1e308 * 10` 运算溢出同样得到 `inf`
- `inf - inf` 得到 `nan`
- 用 `math.isfinite` 检查 float；整数没有这个问题，大整数乘法正常，不要误伤

修复原则：每个数字常量、每次运算结果、负号结果都过一遍有限性检查，而不是只查入口——溢出发生在运算中途。

## 计算器为什么用 AST 而不是 eval

`eval("12*8+5")` 能算，但也能执行任意代码（如 `__import__('os').system(...)`），把用户输入直接 eval 是安全漏洞。本仓库做法：

1. `ast.parse` 把表达式解析成语法树（只解析，不执行）
2. 递归遍历节点，只允许数字常量、四则运算、负号
3. 其他节点（函数调用、变量名、属性访问）一律拒绝

这是白名单思路：只放行已知安全的结构，其余默认拒绝。和工具名白名单、模型输出校验是同一种思想——外部输入（用户或模型）永远先校验再执行。

## 虚拟环境与 pyproject.toml

- `.venv` 是项目独立的 Python 环境，依赖装在里面，不污染全局；IDE 解释器必须指向 `.venv`，否则会出现「装了却找不到模块」
- `pyproject.toml` 声明项目元信息、运行依赖与开发依赖（`[project.optional-dependencies] dev`），`pip install -e ".[dev]"` 一次装齐
- Windows 下虚拟环境路径是 `.venv\Scripts\`，Linux/macOS 是 `.venv/bin/`，写命令时别混
