# 测试：用 TestClient 锁住接口行为（清单 阶段1 49-testing） ⭐

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/testing/ 。配套示例：`examples/stage1/49_testing.py`，详细版见 `../详细版/49-testing.md`。

## 一句话理解

`TestClient` 在进程内直接调 ASGI 应用，不用起服务器、不用占端口，请求响应和真 HTTP 一致。接口测试就靠它加 pytest 断言。
项目已有 `tests/test_app.py` 在用这套。本节把写法系统化：测什么、怎么组织、外部依赖怎么隔离。

## 核心要点

- **TestClient 免起服务**：`client = TestClient(app)` 后 `client.get/post` 直接发请求，返回带 `status_code`、`json()`、`headers` 的响应对象。
- **断言状态码加响应体**：只测 200 不够：响应 JSON 的关键字段、错误时的 detail、响应头都要断言，行为才算锁住。
- **错误路径同样要测**：422 校验失败、401 未认证、404 不存在——错误分支是最容易在重构时被改坏的。
- **pytest 组织用例**：函数名 `test_*` 自动发现；`@pytest.mark.parametrize` 把多组输入压成一个用例；fixture 共享 client 与测试数据。
- **外部依赖要隔离**：调真实模型 API 的代码在测试里 mock 掉（monkeypatch 或依赖覆盖），测试不花钱、不 flaky、不依赖网络。
- **测试数据库独立**：用内存 SQLite 或临时库，`app.dependency_overrides[get_db]` 换掉真库依赖（进阶 25 节细讲），测完即弃。
- **raise_server_exceptions**：默认 True：服务端未捕获异常直接在测试里抛出方便定位；想断言 500 响应时设 False。
- **流式与后台任务可测**：流式响应读全文按行断言（43 节）；后台任务在 TestClient 下会执行完再返回，可直接断言副作用（45 节）。

## 最小例子

```python
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["mode"] == "mock"

def test_agent_calc():
    r = client.post("/agent", json={"text": "calc 12*8+5"})
    assert r.status_code == 200
    assert r.json()["result"] == "101"

def test_empty_text_rejected():
    r = client.post("/agent", json={"text": "   "})
    assert r.status_code == 422
```

## 和 agent-starter 的关系

agent-starter 的 `tests/test_app.py` 已覆盖健康检查、计算器、待办、除零、空输入等用例，是第 1 周的成果。
后续每加一个接口（认证、会话、流式）同步加测试：正常路径、错误路径、权限路径各至少一条，推送前全量跑一遍。

## 自测题

1. 为什么测试里要 mock 模型 API？
2. 只断言 status_code==200 够吗？
3. raise_server_exceptions=False 何时用？

<details><summary>答案</summary>

1. 避免花钱、网络不稳定与结果不可复现。
2. 不够，响应体字段错了也测不出来。
3. 想断言 500 响应本身而不是让异常抛进测试时。

</details>
