# 测试 lifespan

清单：[阶段2 24-testing-lifespan](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-lifespan/（MIT 许可）

## 本节目标

- 能解释 with 与裸用 TestClient 的区别
- 能写启动可用、关闭释放、启动失败三类断言
- 知道异步测试里 lifespan 要手动触发

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **裸 `TestClient(app)` 不跑 lifespan**：启动时建的资源不存在，接口取 `app.state` 会报错或拿到空。
- 进 `with` = startup 已执行；出 `with` = shutdown 已执行。用计数器/标志位断言各跑一次。
- 测启动失败：让 lifespan 里抛错，断言进 with 时抛异常，而不是接口悄悄 500。
- 每个测试新建 app 或重置状态，避免上个测试的 state 残留污染。
- 异步测试里 lifespan 不随 httpx.AsyncClient 自动触发，要手动跑（见 26-async-tests）。

</details>

要测试使用生命周期依赖项的*路径操作*，请在 `with TestClient(app) as client` 代码块内发送请求。进入代码块时会执行启动逻辑，离开时会执行清理逻辑。

例如，[生命周期依赖项](https://fastapi.tiangolo.com/zh/lifespan/#share-an-http-client-across-requests)中的 `/version` 和 `/release-notes` 都使用 GitHub。只需覆盖一次共享的 HTTP 客户端，就能使用已知的发布版本离线测试这两个路由。

### 使用固定的 GitHub 响应进行测试 { #test-with-a-fixed-github-response }

为应用的 HTTP 客户端配置一个 `MockTransport`，让它在每次向外发送请求时调用 `github_response()`。该函数返回一个版本号和发布说明均已知的发布版本。

将一个空的 `__init__.py` 和下面的 `test_main.py` 放在 `main.py` 旁边，以便测试从 `.main` 导入应用。

```python
from fastapi.testclient import TestClient
from httpx2 import AsyncClient, MockTransport, Request, Response

from .main import app, github_client

def github_response(request: Request):
    assert request.url.path == "/repos/fastapi/fastapi/releases/latest"
    return Response(200, json={"tag_name": "1.2.3", "body": "Added CSV export."})

async def override_github_client():
    async with AsyncClient(
        base_url="https://api.github.com", transport=MockTransport(github_response)
    ) as client:
        yield client

def test_release():
    app.dependency_overrides[github_client] = override_github_client
    try:
        with TestClient(app) as client:
            response = client.get("/version")
            assert response.status_code == 200
            assert response.json() == {"version": "1.2.3"}

            notes = client.get("/release-notes")
            assert notes.status_code == 200
            assert notes.text == "Added CSV export."
    finally:
        del app.dependency_overrides[github_client]
```

运行 `uv run pytest`。FastAPI 会在启动时查找生命周期依赖项，因此测试会在**进入** `with TestClient(app)` **之前**设置 `app.dependency_overrides[github_client]`。在代码块内，两个请求会读取测试发布版本的版本号和发布说明。离开代码块时会关闭共享的 HTTP 客户端。在 `finally` 中移除[依赖项覆盖](https://fastapi.tiangolo.com/zh/testing-dependencies/)，可为后续测试恢复原始依赖项。

通过 `FastAPI(lifespan=...)` 传入生命周期处理函数的应用，也使用相同的 `with TestClient(app)` 模式。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
with <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">TestClient</span>(app) as client:&nbsp;&nbsp; # startup 已跑<br>
&nbsp;&nbsp;&nbsp;&nbsp;assert client.get(&quot;/tools&quot;).json()[&quot;tools&quot;]<br>
# shutdown 已跑，可断言资源释放
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">裸 `TestClient(app)` 不跑 lifespan</b>：启动时建的资源不存在，接口取 `app.state` 会报错或拿到空。</span></div>
</div>
</div>

## 一问一答

**问**：为什么裸 TestClient 测不出 lifespan 问题？
2. 怎么测「启动失败应用不该起来」？
3. 多个测试共用一个 app 有什么风险？

<details><summary>看答案</summary>
1. 它不发 lifespan 事件，启动/关闭代码根本没执行。
2. 让 lifespan 抛错，断言进入 with 时抛异常。
3. app.state 等残留状态跨测试污染，出现顺序依赖的假失败/假通过。
</details>

## 项目对照（agent-starter）

接真模型后，`/health` 应反映 lifespan 里建好的客户端是否就绪。测试写法：with 内断言 health 正常、出 with 后断言客户端已关闭。示例演示了裸用与 with 的差别：裸用时 cache 为空、started=0，with 内才有数据。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

**`with TestClient(app)` 才触发 lifespan；想测启动/关闭逻辑，就把断言放在 with 内外对比。**

- 症状记忆：接口报 app.state 没属性、缓存为空，先查测试有没有进 with，别先怀疑业务代码。
- 只断言启动不断言关闭，连接泄漏没人发现；started/stopped 计数要成对断言。
- 异步测试（26）里 lifespan 不自动触发，症状和裸 TestClient 一模一样。

## 本章自检

- [ ] 能解释 with 与裸用 TestClient 的区别
- [ ] 能写启动可用、关闭释放、启动失败三类断言
- [ ] 知道异步测试里 lifespan 要手动触发
