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

## 最小示例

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

## 自测题

1. 为什么测试里要 mock 模型 API？
   <details><summary>看答案</summary>
   避免花钱、网络不稳定与结果不可复现。
   </details>
2. 只断言 status_code==200 够吗？
   <details><summary>看答案</summary>
   不够，响应体字段错了也测不出来。
   </details>
3. raise_server_exceptions=False 何时用？
   <details><summary>看答案</summary>
   想断言 500 响应本身而不是让异常抛进测试时。
   </details>

## 总结

一句话：**TestClient 进程内测接口，锁住行为**。三类用例齐全，外部依赖用 dependency_overrides 隔离。
