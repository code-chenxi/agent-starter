# 测试：用 TestClient 锁住接口行为 ⭐

清单：[阶段1 49-testing](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/testing/

## 本节目标

- 会用 TestClient 测接口三类用例
- 会用 parametrize 与 fixture 组织用例
- 知道依赖覆盖隔离外部依赖

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **TestClient 免起服务**：`client = TestClient(app)` 后 `client.get/post` 直接发请求，返回带 `status_code`、`json()`、`headers` 的响应对象。
- **断言状态码加响应体**：只测 200 不够：响应 JSON 的关键字段、错误时的 detail、响应头都要断言，行为才算锁住。
- **错误路径同样要测**：422 校验失败、401 未认证、404 不存在——错误分支是最容易在重构时被改坏的。
- **pytest 组织用例**：函数名 `test_*` 自动发现；`@pytest.mark.parametrize` 把多组输入压成一个用例；fixture 共享 client 与测试数据。
- **外部依赖要隔离**：调真实模型 API 的代码在测试里 mock 掉（monkeypatch 或依赖覆盖），测试不花钱、不 flaky、不依赖网络。
- **测试数据库独立**：用内存 SQLite 或临时库，`app.dependency_overrides[get_db]` 换掉真库依赖（进阶 25 节细讲），测完即弃。
- **raise_server_exceptions**：默认 True：服务端未捕获异常直接在测试里抛出方便定位；想断言 500 响应时设 False。
- **流式与后台任务可测**：流式响应读全文按行断言（43 节）；后台任务在 TestClient 下会执行完再返回，可直接断言副作用（45 节）。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

感谢 [Starlette](https://starlette.dev/testclient/)，测试**FastAPI** 应用轻松又愉快。

它基于 [HTTPX](https://www.python-httpx.org)，而HTTPX又是基于Requests设计的，所以很相似且易懂。

有了它，你可以直接与**FastAPI**一起使用 [pytest](https://docs.pytest.org/)。

### 使用 `TestClient` { #using-testclient }

> **注意：注意**
>
>
> 要使用 `TestClient`，先要安装 [`httpx`](https://www.python-httpx.org)。
>
> 将它添加到你的项目中：
>
> ```console
> $ uv add httpx
> ```
>

导入 `TestClient`。

通过传入你的**FastAPI**应用创建一个 `TestClient` 。

创建名字以 `test_` 开头的函数（这是标准的 `pytest` 约定）。

像使用 `httpx` 那样使用 `TestClient` 对象。

为你需要检查的地方用标准的Python表达式写个简单的 `assert` 语句（重申，标准的`pytest`）。

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/")
async def read_main():
    return {"msg": "Hello World"}

client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"msg": "Hello World"}
```

> **提示：提示**
>
>
> 注意测试函数是普通的 `def`，不是 `async def`。
>
> 还有client的调用也是普通的调用，不是用 `await`。
>
> 这让你可以直接使用 `pytest` 而不会遇到麻烦。
>

> **注意：技术细节**
>
>
> 你也可以用 `from starlette.testclient import TestClient`。
>
> **FastAPI** 提供了和 `starlette.testclient` 一样的 `fastapi.testclient`，只是为了方便开发者。但它直接来自Starlette。
>

> **提示：提示**
>
>
> 除了发送请求之外，如果你还想测试时在FastAPI应用中调用 `async` 函数（例如异步数据库函数）， 可以在高级教程中看下[异步测试](https://fastapi.tiangolo.com/zh/tutorial/.advanced/async-tests/)。
>

### 分离测试 { #separating-tests }

在实际应用中，你可能会把你的测试放在另一个文件里。

你的**FastAPI**应用程序也可能由一些文件/模块组成等等。

#### **FastAPI** app 文件 { #fastapi-app-file }

假设你有一个像[更大的应用](https://fastapi.tiangolo.com/zh/tutorial/bigger-applications/)中所描述的文件结构:

```
.
├── app
│   ├── __init__.py
│   └── main.py
```

在 `main.py` 文件中你有一个 **FastAPI** app:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def read_main():
    return {"msg": "Hello World"}
```

#### 测试文件 { #testing-file }

然后你会有一个包含测试的文件 `test_main.py` 。它可以位于同一个 Python 包中（一样是目录，但有个 `__init__.py` 文件）：

``` hl_lines="5"
.
├── app
│   ├── __init__.py
│   ├── main.py
│   └── test_main.py
```

因为这文件在同一个包中，所以你可以通过相对导入从 `main` 模块（`main.py`）导入`app`对象：

```python
from fastapi.testclient import TestClient

from .main import app

client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"msg": "Hello World"}
```

...然后测试代码和之前一样的。

### 测试：扩展示例 { #testing-extended-example }

现在让我们扩展这个例子，并添加更多细节，看下如何测试不同部分。

#### 扩展后的 **FastAPI** app 文件 { #extended-fastapi-app-file }

让我们继续之前的文件结构：

```
.
├── app
│   ├── __init__.py
│   ├── main.py
│   └── test_main.py
```

假设现在包含**FastAPI** app的文件 `main.py` 有些其他**路径操作**。

有个 `GET` 操作可能返回一个错误。

有个 `POST` 操作可能返回多个错误。

两个*路径操作* 都需要一个`X-Token` 头。

```python
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

fake_secret_token = "coneofsilence"

fake_db = {
    "foo": {"id": "foo", "title": "Foo", "description": "There goes my hero"},
    "bar": {"id": "bar", "title": "Bar", "description": "The bartenders"},
}

app = FastAPI()

class Item(BaseModel):
    id: str
    title: str
    description: str | None = None

@app.get("/items/{item_id}", response_model=Item)
async def read_main(item_id: str, x_token: Annotated[str, Header()]):
    if x_token != fake_secret_token:
        raise HTTPException(status_code=400, detail="Invalid X-Token header")
    if item_id not in fake_db:
        raise HTTPException(status_code=404, detail="Item not found")
    return fake_db[item_id]

@app.post("/items/")
async def create_item(item: Item, x_token: Annotated[str, Header()]) -> Item:
    if x_token != fake_secret_token:
        raise HTTPException(status_code=400, detail="Invalid X-Token header")
    if item.id in fake_db:
        raise HTTPException(status_code=409, detail="Item already exists")
    fake_db[item.id] = item.model_dump()
    return item
```

#### 扩展后的测试文件 { #extended-testing-file }

然后你可以使用扩展后的测试更新`test_main.py`：

```python
from fastapi.testclient import TestClient

from .main import app

client = TestClient(app)

def test_read_item():
    response = client.get("/items/foo", headers={"X-Token": "coneofsilence"})
    assert response.status_code == 200
    assert response.json() == {
        "id": "foo",
        "title": "Foo",
        "description": "There goes my hero",
    }

def test_read_item_bad_token():
    response = client.get("/items/foo", headers={"X-Token": "hailhydra"})
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid X-Token header"}

def test_read_nonexistent_item():
    response = client.get("/items/baz", headers={"X-Token": "coneofsilence"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Item not found"}

def test_create_item():
    response = client.post(
        "/items/",
        headers={"X-Token": "coneofsilence"},
        json={"id": "foobar", "title": "Foo Bar", "description": "The Foo Barters"},
    )
    assert response.status_code == 200
    assert response.json() == {
        "id": "foobar",
        "title": "Foo Bar",
        "description": "The Foo Barters",
    }

def test_create_item_bad_token():
    response = client.post(
        "/items/",
        headers={"X-Token": "hailhydra"},
        json={"id": "bazz", "title": "Bazz", "description": "Drop the bazz"},
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "Invalid X-Token header"}

def test_create_existing_item():
    response = client.post(
        "/items/",
        headers={"X-Token": "coneofsilence"},
        json={
            "id": "foo",
            "title": "The Foo ID Stealers",
            "description": "There goes my stealer",
        },
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "Item already exists"}
```

每当你需要客户端在请求中传递信息，但你不知道如何传递时，你可以通过搜索（谷歌）如何用 `httpx` 做，或者是用 `requests` 做，毕竟HTTPX的设计是基于Requests的设计的。

接着只需在测试中同样操作。

示例：

* 传一个*路径* 或*查询* 参数，添加到URL上。
* 传一个JSON体，传一个Python对象(例如一个`dict`)到参数 `json`。
* 如果你需要发送 *Form Data* 而不是 JSON，使用 `data` 参数。
* 要发送 *headers*，传 `dict` 给 `headers` 参数。
* 对于 *cookies*，传 `dict` 给 `cookies` 参数。

关于如何传数据给后端的更多信息（使用 `httpx` 或 `TestClient`），请查阅 [HTTPX 文档](https://www.python-httpx.org)。

> **注意：注意**
>
>
> 注意 `TestClient` 接收可以被转化为JSON的数据，而不是Pydantic模型。
>
> 如果你在测试中有一个Pydantic模型，并且你想在测试时发送它的数据给应用，你可以使用在[JSON 兼容编码器](https://fastapi.tiangolo.com/zh/tutorial/encoder/)介绍的`jsonable_encoder` 。
>

### 运行起来 { #run-it }

之后，你只需要安装 `pytest`。

将它添加到你的项目中：

```console
$ uv add pytest

---> 100%
```

它会自动检测文件和测试，执行测试，然后向你报告结果。

执行测试：

```console
$ uv run pytest

================ test session starts ================
platform linux -- Python 3.6.9, pytest-5.3.5, py-1.8.1, pluggy-0.13.1
rootdir: /home/user/code/superawesome-cli/app
plugins: forked-1.1.3, xdist-1.31.0, cov-2.8.1
collected 6 items

---> 100%

test_main.py ......                            [100%]

================= 1 passed in 0.03s =================
```

## 增补：标注图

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

## 增补：一问一答

**问**：一个接口至少配哪三类用例？

<details><summary>看答案</summary>
正常、校验失败、业务错误。
</details>

**问**：隔离数据库用什么机制？

<details><summary>看答案</summary>
dependency_overrides 把 get_db 换成测试库。
</details>

**问**：断言粒度怎么把握？

<details><summary>看答案</summary>
状态码加关键字段，不逐字锁死含随机值的整包。
</details>

## 增补：项目对照（agent-starter）

agent-starter 测试演进路线：现有 test_app.py 锁住 mock Agent 行为；加认证（38 节）补 401/登录用例；
加落库（41 节）用 dependency_overrides 换内存库测 CRUD；加流式（43 节）按行解析断言事件序列；接真实模型时 mock 模型层，保留一组手动冒烟用例验证真接口。每周任务的验收标准里写明新增用例，推送前全量绿灯。

## 增补：动手任务

1. 用 TestClient 写一个断言状态码和响应体的测试并跑通。
2. 故意改错断言，看失败输出长什么样。

## 总结

一句话：**TestClient 进程内测接口，锁住行为**。三类用例齐全，外部依赖用 dependency_overrides 隔离。

## 本章自检

- [ ] 会用 TestClient 测接口三类用例
- [ ] 会用 parametrize 与 fixture 组织用例
- [ ] 知道依赖覆盖隔离外部依赖
