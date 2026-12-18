# pytest 测试（清单 阶段4 01-pytest）

## 一句话

**pytest 是 Python 的标准测试框架：写 `test_` 开头的函数、用普通 `assert` 断言，它负责发现、运行与报告。**

## 要点

- **发现规则**：文件名 `test_*.py`、函数名 `test_*`、类名 `Test*`，自动被收集。
- **断言就用 `assert`**：失败时 pytest 会展示表达式两边的值，不用学一堆 `assertEqual`。
- **fixture 管前置条件**：用 `@pytest.fixture` 准备数据/客户端，测试函数把 fixture 名写进参数即可注入，类似 Spring 的依赖注入。
- **monkeypatch 替换依赖**：临时改环境变量、打桩函数，测试结束自动还原。
- **参数化**：`@pytest.mark.parametrize` 一份逻辑跑多组数据。
- **异步测试**：`async def test_*` 需要 anyio/pytest-asyncio 配置，或用 TestClient 同步测接口。

## 项目对照

- 本仓库 `tests/` 已有接口测试，12 周计划每周围绕 pytest 验收，跑全量用 openidea 一键运行配置。
- 接 LLM 后用 monkeypatch 打桩模型调用，**测试不真连外部 API**，快且稳定。
- fixture 注入 TestClient 是本项目测 FastAPI 的标准姿势。

## 常见误解

- 以为测试要写很多样板——pytest 的卖点就是**少样板**，函数+assert 即可。
- 以为测试通过=没 bug——测试只覆盖你写到的路径，边界与异常路径要主动补。

## 自测题

1. pytest 靠什么发现测试？
2. fixture 解决什么问题？
3. 为什么测 LLM 接口要用 monkeypatch 打桩？

<details>
<summary>折叠答案</summary>

1. 文件名 `test_*.py`、函数名 `test_*` 的命名约定自动收集。
2. 把重复的前置准备（数据、客户端、临时目录）抽出来按需注入、自动清理。
3. 避免真连外部 API：慢、收费、结果不稳定，打桩后可控可重复。

</details>

## 示例

运行 `examples/stage4/01_pytest.py`：自带小测试，可直接运行断言，也可用 pytest 收集运行。
