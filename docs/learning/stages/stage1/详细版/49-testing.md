# 测试：用 TestClient 锁住接口行为 ⭐

清单：[阶段1 49-testing](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/testing/

`TestClient` 在进程内直接调 ASGI 应用，不用起服务器、不用占端口，请求响应和真 HTTP 一致。接口测试就靠它加 pytest 断言。
项目已有 `tests/test_app.py` 在用这套。本节把写法系统化：测什么、怎么组织、外部依赖怎么隔离。

## 本节目标

- 会用 TestClient 测接口三类用例
- 会用 parametrize 与 fixture 组织用例
- 知道依赖覆盖隔离外部依赖

## 核心要点速览

- **TestClient 免起服务**：`client = TestClient(app)` 后 `client.get/post` 直接发请求，返回带 `status_code`、`json()`、`headers` 的响应对象。
- **断言状态码加响应体**：只测 200 不够：响应 JSON 的关键字段、错误时的 detail、响应头都要断言，行为才算锁住。
- **错误路径同样要测**：422 校验失败、401 未认证、404 不存在——错误分支是最容易在重构时被改坏的。
- **pytest 组织用例**：函数名 `test_*` 自动发现；`@pytest.mark.parametrize` 把多组输入压成一个用例；fixture 共享 client 与测试数据。
- **外部依赖要隔离**：调真实模型 API 的代码在测试里 mock 掉（monkeypatch 或依赖覆盖），测试不花钱、不 flaky、不依赖网络。
- **测试数据库独立**：用内存 SQLite 或临时库，`app.dependency_overrides[get_db]` 换掉真库依赖（进阶 25 节细讲），测完即弃。
- **raise_server_exceptions**：默认 True：服务端未捕获异常直接在测试里抛出方便定位；想断言 500 响应时设 False。
- **流式与后台任务可测**：流式响应读全文按行断言（43 节）；后台任务在 TestClient 下会执行完再返回，可直接断言副作用（45 节）。

## 1. 代码骨架（与配套示例对应）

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

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">client = TestClient(app)</span><br>
<br>
def test_read_main():<br>
&nbsp;&nbsp;&nbsp;&nbsp;response = client.get(&quot;/&quot;)<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">assert response.status_code == 200</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;assert response.json() == {&quot;msg&quot;: &quot;Hello World&quot;}<br>
<br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">@pytest.mark.parametrize</span>(&quot;text&quot;, [&quot;&quot;, &quot;   &quot;])<br>
def test_blank_rejected(text):<br>
&nbsp;&nbsp;&nbsp;&nbsp;assert client.post(&quot;/agent&quot;,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;json={&quot;text&quot;: text}).status_code == 422
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">TestClient</b>：官方：进程内调应用，不起服务器不占端口</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">断言状态码+体</b>：正常、校验失败、业务错误三类用例都要测</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">parametrize</b>：一组输入跑同一断言，边界值批量覆盖</span></div>
</div>
</div>

**问**：一个接口至少配哪三类用例？

<details><summary>看答案</summary>
正常、校验失败、业务错误。
</details>

## 2. TestClient 的工作原理

TestClient 基于 httpx，把请求直接喂给 ASGI 应用在同进程执行，中间件、依赖、异常处理全走真路径，只是省了网络与端口。所以它测出的行为与 uvicorn 部署一致，速度却快几个量级。需要测 lifespan 启动逻辑时用 `with TestClient(app) as client:` 触发启动/关闭事件（进阶 24 节）。

**问**：隔离数据库用什么机制？

<details><summary>看答案</summary>
dependency_overrides 把 get_db 换成测试库。
</details>

## 3. 一个接口测什么：三类用例

- **正常路径**：合法输入，断言状态码与响应体关键字段。
- **校验路径**：缺字段、类型错、超范围，断言 422 与 detail 指向正确字段。
- **业务错误路径**：不存在 404、未认证 401、无权限 403、冲突 409。

项目现有用例正是这个结构：`test_calculator` 正常、`test_empty_text_rejected` 校验、`test_calculator_division_by_zero_rejected` 业务错误。新接口照此配齐再算完成。

**问**：断言粒度怎么把握？

<details><summary>看答案</summary>
状态码加关键字段，不逐字锁死含随机值的整包。
</details>

## 4. parametrize 与 fixture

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

## 5. 隔离外部依赖：mock 与覆盖

调模型、发邮件、查第三方 API 的代码，测试里必须隔离：用 `monkeypatch.setattr` 把函数换成假实现，或用 `app.dependency_overrides` 把依赖换成测试版（get_db 换内存库、get_current_user 换固定用户）。原则：**测试只测自己的逻辑，不测别人的服务**；真实联调另设少量冒烟测试手动跑。

## 6. 断言的粒度

断言太松（只看状态码）测不出字段回归；断言太死（整包 JSON 逐字相等）改个无关字段全红。经验：断言状态码 + 业务关键字段 + 错误 detail 的关键信息。响应含时间戳、随机 id 时只断言存在与类型。项目里 `test_calculator` 整包断言是因为响应完全确定，适合；含生成文本的接口则断言结构与包含关系。

## 7. 运行与组织

用例放 `tests/`，文件名 `test_*.py`，在 IDE 里一键跑全量（项目已配运行配置）。新功能先写或同步写测试，改 bug 先补一个能复现的用例再修。测试跑得快才会被经常跑：单个用例毫秒级、全量秒级是健康状态；慢了就查是不是混进了真网络/真睡眠。

## 8. 示例验证点

配套示例内含一个迷你 Agent 应用和四条测试函数（健康、正常计算、空输入 422、未认证 401），直接运行即逐条执行并报告；用 pytest 跑同一文件也能收集执行。把它和项目 `tests/test_app.py` 对照看，结构完全一致。

## 9. 常见坑

- 测试里真调模型 API，花钱且结果不稳定，CI 随机变红。
- 只测正常路径，错误分支在重构中被改坏无人知晓。
- 测试共用真数据库，互相污染数据、顺序依赖。
- 断言整包响应含时间戳/id，动不动假失败，最后没人信测试。

## 10. 落到 agent-starter

agent-starter 测试演进路线：现有 test_app.py 锁住 mock Agent 行为；加认证（38 节）补 401/登录用例；
加落库（41 节）用 dependency_overrides 换内存库测 CRUD；加流式（43 节）按行解析断言事件序列；接真实模型时 mock 模型层，保留一组手动冒烟用例验证真接口。每周任务的验收标准里写明新增用例，推送前全量绿灯。

## 总结

一句话：**TestClient 进程内测接口，锁住行为**。三类用例齐全，外部依赖用 dependency_overrides 隔离。

## 本章自检

- [ ] 会用 TestClient 测接口三类用例
- [ ] 会用 parametrize 与 fixture 组织用例
- [ ] 知道依赖覆盖隔离外部依赖
