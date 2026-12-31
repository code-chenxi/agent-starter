# pytest 测试（清单 配套知识 01-pytest）

## 1. pytest 是什么

pytest 是 Python 生态最主流的测试框架。它和标准库 unittest 的最大区别是**少样板**：不需要继承 TestCase 类、不需要 `self.assertEqual`，普通函数 + `assert` 就是一个测试。类比 Java：地位相当于 JUnit，但写法更接近「写普通函数」。

运行方式：

```bash
pytest                # 发现并运行全部测试
pytest tests/ -q      # 只跑 tests 目录，安静模式
pytest -k health      # 只跑名字含 health 的测试
pytest -x             # 第一个失败就停
```

## 2. 发现规则

pytest 按命名约定自动收集：

- 文件：`test_*.py` 或 `*_test.py`；
- 函数：`test_*` 开头；
- 类：`Test*` 开头（不能带 `__init__`），里面的 `test_*` 方法。

命名不符合约定的测试**不会报错，只会被静默忽略**——这是最常见的「我写了测试却没跑」原因。跑完看输出的 collected 数量，心里有数。

## 3. 断言与失败信息

```python
def test_add():
    assert 1 + 2 == 3
    assert "agent" in "agent-starter"
    assert [1, 2] == [1, 2]
```

断言失败时 pytest 会重写表达式，展示两边实际值，例如 `assert 3 == 4` 会告诉你左边算出的是 3。这种「断言内省」是它比手写 assert 语句强的地方。测异常用 `pytest.raises`：

```python
import pytest

def test_divide_by_zero():
    with pytest.raises(ZeroDivisionError):
        1 / 0
```

## 4. fixture：前置条件注入

多个测试都要准备同样的东西（TestClient、临时数据库、示例数据）时，用 fixture 抽取：

```python
import pytest
from fastapi.testclient import TestClient
from app import app

@pytest.fixture
def client():
    return TestClient(app)

def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
```

测试函数参数里写 fixture 名，pytest 自动调用并注入——这正是依赖注入的思想，和 FastAPI 的 `Depends` 一脉相承。fixture 还能用 `yield` 做清理：

```python
@pytest.fixture
def temp_db(tmp_path):
    db = create_db(tmp_path / "test.db")
    yield db
    db.close()
```

`tmp_path` 是 pytest 内置 fixture，给每个测试一个独立临时目录，测文件/数据库必备。

作用域：默认每个测试函数一份（function），也可设 `scope="module"` 全文件共享。共享要谨慎，测试之间互相污染是最难查的问题之一。

## 5. monkeypatch：打桩与改环境

```python
def test_llm_reply(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setattr("app.call_llm", lambda prompt: "模拟回复")
    resp = client.post("/chat", json={"message": "你好"})
    assert resp.json()["reply"] == "模拟回复"
```

monkeypatch 的修改在测试结束后**自动还原**，不会污染其他测试。测 LLM 接口必须打桩：真连 API 慢、收费、结果每次不同，测试会变得不可重复。打桩点要选对：桩在「你代码调用外部服务的那一层」，而不是桩掉被测逻辑本身。

## 6. 参数化：一份逻辑多组数据

```python
@pytest.mark.parametrize("text,expected", [
    ("", 0),
    ("你好", 2),
    ("agent", 5),
])
def test_length(text, expected):
    assert len(text) == expected
```

每组数据是一个独立测试用例，失败时能定位到具体哪组。边界值、异常输入特别适合参数化罗列。

## 7. 异步测试

测 `async def` 函数需要插件支持（pytest-asyncio 或 anyio），配置后：

```python
import pytest

@pytest.mark.asyncio
async def test_fetch():
    result = await fetch_something()
    assert result is not None
```

测 FastAPI 接口则常用同步的 TestClient，它内部处理事件循环，不必每个接口测试都写 async。真正需要异步测试的是自己写的 async 工具函数（如异步 httpx 调用封装）。

## 8. 与本项目的关系

本仓库的验收节奏就是 pytest：每周任务完成以全量测试通过为准，openidea 里一键运行。写测试的顺序建议：先正常路径，再边界（空输入、超长），最后异常路径（依赖挂了、参数非法）。接 LLM 后，mock 层要与真实接口形状一致，否则测试全绿、上线全红。

## 常见坑

- **命名不符合发现规则**：测试静默不跑，还以为全绿。
- **测试互相依赖顺序**：单独跑某个就失败——每个测试必须独立。
- **fixture 共享可变状态**：module 级 fixture 被改脏，后面的测试莫名失败。
- **真连外部服务**：测试慢、 flaky、还可能产生费用；外部依赖一律打桩。
- **只测正常路径**：异常与边界才是 bug 高发区。
- **断言写太松**：只断言状态码不断言内容，接口返回错数据也测不出来。

## 本章自检

- [ ] 能说清发现规则并解释「测试没跑」的排查方法；
- [ ] 能写带 fixture 注入与 yield 清理的测试；
- [ ] 能用 monkeypatch 打桩外部调用并说明原因；
- [ ] 能用 parametrize 罗列边界用例；
- [ ] 知道异步测试与 TestClient 的适用分工。
