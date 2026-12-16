# 学习示例代码

自学用的可运行示例，和 `docs/` 里的讲解文档配套：文档讲原理，这里跑代码。目录与学习阶段对应，以后新阶段只往这里加子目录，不平铺到仓库根目录。

```text
examples/
└── stage0/    # 阶段 0 前置基础（对应 docs/learning/stages/stage0/）
```

## 怎么跑

在 openidea 里打开示例文件，确认解释器是项目 `.venv`，点编辑器左侧绿色三角运行即可。每个文件都是独立脚本，只用标准库，不依赖项目代码，改坏了不影响 `app.py` 和测试。

建议看法：先读配套文档，再运行代码对照输出；代码里标了「先预测」的地方，先猜结果再看输出。练习题在配套文档末尾，答案折叠在题后。

| 阶段 | 示例 | 配套文档 |
|---|---|---|
| 阶段 0-01 | [01_variables_and_types.py](stage0/01_variables_and_types.py) | [变量和简单的数据类型](../docs/learning/stages/stage0/提炼版/01-variables-and-types.md) |
| 阶段 0-02 | [02_lists.py](stage0/02_lists.py) | [列表](../docs/learning/stages/stage0/提炼版/02-lists.md) |
| 阶段 0-03 | [03_if_statements.py](stage0/03_if_statements.py) | [if 语句](../docs/learning/stages/stage0/提炼版/03-if-statements.md) |
| 阶段 0-04 | [04_dictionaries.py](stage0/04_dictionaries.py) | [字典](../docs/learning/stages/stage0/提炼版/04-dictionaries.md) |
| 阶段 0-05 | [05_input_and_while.py](stage0/05_input_and_while.py) | [用户输入和 while 循环](../docs/learning/stages/stage0/提炼版/05-input-and-while.md) |
| 阶段 0-06 | [06_functions.py](stage0/06_functions.py) | [函数](../docs/learning/stages/stage0/提炼版/06-functions.md) |
| 阶段 0-07 | [07_type_annotations.py](stage0/07_type_annotations.py) | [类型注解](../docs/learning/stages/stage0/提炼版/07-type-annotations.md) |
