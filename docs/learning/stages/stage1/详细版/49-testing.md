# 测试：用 TestClient 锁住接口行为（清单 阶段1 49-testing） ⭐

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/testing/ 。配套示例：`examples/stage1/49_testing.py`，提炼版见 `../提炼版/49-testing.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

`TestClient` 在进程内直接调 ASGI 应用，不用起服务器、不用占端口，请求响应和真 HTTP 一致。接口测试就靠它加 pytest 断言。
项目已有 `tests/test_app.py` 在用这套。本节把写法系统化：测什么、怎么组织、外部依赖怎么隔离。

## 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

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

## TestClient 的工作原理

TestClient 基于 httpx，把请求直接喂给 ASGI 应用在同进程执行，中间件、依赖、异常处理全走真路径，只是省了网络与端口。所以它测出的行为与 uvicorn 部署一致，速度却快几个量级。需要测 lifespan 启动逻辑时用 `with TestClient(app) as client:` 触发启动/关闭事件（进阶 24 节）。

## 一个接口测什么：三类用例

- **正常路径**：合法输入，断言状态码与响应体关键字段。
- **校验路径**：缺字段、类型错、超范围，断言 422 与 detail 指向正确字段。
- **业务错误路径**：不存在 404、未认证 401、无权限 403、冲突 409。

项目现有用例正是这个结构：`test_calculator` 正常、`test_empty_text_rejected` 校验、`test_calculator_division_by_zero_rejected` 业务错误。新接口照此配齐再算完成。

## parametrize 与 fixture

```python
@pytest.mark.parametrize("text", ["", "   ", "\t\n"])
def test_blank_rejected(text):
    assert client.post("/agent", json={"text": text}).status_code == 422

@pytest.fixture
def auth_headers():
    token = client.post("/token", data={...}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
```

parametrize 让一组边界输入共用断言逻辑，失败时指出是哪组；fixture 把登录、造数据等前置抽出来复用，用例本体只剩「发请求、断言」。

## 隔离外部依赖：mock 与覆盖

调模型、发邮件、查第三方 API 的代码，测试里必须隔离：用 `monkeypatch.setattr` 把函数换成假实现，或用 `app.dependency_overrides` 把依赖换成测试版（get_db 换内存库、get_current_user 换固定用户）。原则：**测试只测自己的逻辑，不测别人的服务**；真实联调另设少量冒烟测试手动跑。

## 断言的粒度

断言太松（只看状态码）测不出字段回归；断言太死（整包 JSON 逐字相等）改个无关字段全红。经验：断言状态码 + 业务关键字段 + 错误 detail 的关键信息。响应含时间戳、随机 id 时只断言存在与类型。项目里 `test_calculator` 整包断言是因为响应完全确定，适合；含生成文本的接口则断言结构与包含关系。

## 运行与组织

用例放 `tests/`，文件名 `test_*.py`，在 IDE 里一键跑全量（项目已配运行配置）。新功能先写或同步写测试，改 bug 先补一个能复现的用例再修。测试跑得快才会被经常跑：单个用例毫秒级、全量秒级是健康状态；慢了就查是不是混进了真网络/真睡眠。

## 示例验证点

配套示例内含一个迷你 Agent 应用和四条测试函数（健康、正常计算、空输入 422、未认证 401），直接运行即逐条执行并报告；用 pytest 跑同一文件也能收集执行。把它和项目 `tests/test_app.py` 对照看，结构完全一致。

## 常见坑

- 测试里真调模型 API，花钱且结果不稳定，CI 随机变红。
- 只测正常路径，错误分支在重构中被改坏无人知晓。
- 测试共用真数据库，互相污染数据、顺序依赖。
- 断言整包响应含时间戳/id，动不动假失败，最后没人信测试。

## 落到 agent-starter

agent-starter 测试演进路线：现有 test_app.py 锁住 mock Agent 行为；加认证（38 节）补 401/登录用例；
加落库（41 节）用 dependency_overrides 换内存库测 CRUD；加流式（43 节）按行解析断言事件序列；接真实模型时 mock 模型层，保留一组手动冒烟用例验证真接口。每周任务的验收标准里写明新增用例，推送前全量绿灯。

## 本章自检

1. 一个接口至少配哪三类用例？
2. 隔离数据库用什么机制？
3. 断言粒度怎么把握？

<details><summary>答案</summary>

1. 正常、校验失败、业务错误。
2. dependency_overrides 把 get_db 换成测试库。
3. 状态码加关键字段，不逐字锁死含随机值的整包。

</details>
