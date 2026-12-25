# 测试依赖覆盖 ⭐

清单：[阶段2 25-testing-dependencies](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/testing-dependencies/（MIT 许可）

## 本节目标

- 能默写覆盖+清理并解释 key 必须是函数对象
- 能设计成功/失败/记录调用三类假依赖
- 能说出本项目 /agent 的重构步骤与四种假模型测试

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 前提：**外部资源必须走 Depends 注入**，接口里直接 import 全局客户端就没法覆盖——可测性是设计出来的。
- key 是**原函数对象本身**，不是函数名字符串；写错 key 不报错、只是不生效，是最阴的坑。
- 假依赖签名要兼容：可以无参返回固定值，也可以带参数模拟分支（成功/超时/报错）。
- **用完必须 `app.dependency_overrides.clear()`**，最好放 fixture 的 finally/yield 后，否则污染后续测试。
- 覆盖对子依赖同样生效：覆盖底层 `get_db`，上层依赖链自动用假的。
- 鉴权依赖也能覆盖：测试里直接返回假当前用户，跳过真登录流程（但要另留一条真鉴权测试）。

</details>

### 测试时覆盖依赖项 { #overriding-dependencies-during-testing }

有些场景下，您可能需要在测试时覆盖依赖项。

即不希望运行原有依赖项（及其子依赖项）。

反之，要在测试期间（或只是为某些特定测试）提供只用于测试的依赖项，并使用此依赖项的值替换原有依赖项的值。

#### 用例：外部服务 { #use-cases-external-service }

常见实例是调用外部第三方身份验证应用。

向第三方应用发送令牌，然后返回经验证的用户。

但第三方服务商处理每次请求都可能会收费，并且耗时通常也比调用写死的模拟测试用户更长。

一般只要测试一次外部验证应用就够了，不必每次测试都去调用。

此时，最好覆盖调用外部验证应用的依赖项，使用返回模拟测试用户的自定义依赖项就可以了。

#### 使用 `app.dependency_overrides` 属性 { #use-the-app-dependency-overrides-attribute }

对于这些用例，**FastAPI** 应用支持 `app.dependency_overrides` 属性，该属性就是**字典**。

要在测试时覆盖原有依赖项，这个字典的键应当是原依赖项（函数），值是覆盖依赖项（另一个函数）。

这样一来，**FastAPI** 就会调用覆盖依赖项，不再调用原依赖项。

```python
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return {"message": "Hello Items!", "params": commons}

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return {"message": "Hello Users!", "params": commons}

client = TestClient(app)

async def override_dependency(q: str | None = None):
    return {"q": q, "skip": 5, "limit": 10}

app.dependency_overrides[common_parameters] = override_dependency

def test_override_in_items():
    response = client.get("/items/")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Items!",
        "params": {"q": None, "skip": 5, "limit": 10},
    }

def test_override_in_items_with_q():
    response = client.get("/items/?q=foo")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Items!",
        "params": {"q": "foo", "skip": 5, "limit": 10},
    }

def test_override_in_items_with_params():
    response = client.get("/items/?q=foo&skip=100&limit=200")
    assert response.status_code == 200
    assert response.json() == {
        "message": "Hello Items!",
        "params": {"q": "foo", "skip": 5, "limit": 10},
    }
```

> **提示：提示**
>
>
> **FastAPI** 应用中的任何位置都可以实现覆盖依赖项。
>
> 原依赖项可用于*路径操作函数*、*路径操作装饰器*（不需要返回值时）、`.include_router()` 调用等。
>
> FastAPI 可以覆盖这些位置的依赖项。
>

然后，使用 `app.dependency_overrides` 把覆盖依赖项重置为空**字典**：

```Python
app.dependency_overrides = {}
```

> **提示：提示**
>
>
> 如果只在某些测试时覆盖依赖项，您可以在测试开始时（在测试函数内）设置覆盖依赖项，并在结束时（在测试函数结尾）重置覆盖依赖项。
>

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
app.dependency_overrides[get_llm] = fake_llm<br>
try:<br>
&nbsp;&nbsp;&nbsp;&nbsp;assert client.post(&quot;/agent&quot;).json()[&quot;mode&quot;] == &quot;mock&quot;<br>
finally:<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">app.dependency_overrides.clear</span>()
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">用完必须 `app.dependency_overrides.clear()`</b>：，最好放 fixture 的 finally/yield 后，否则污染后续测试。</span></div>
</div>
</div>

## 一问一答

**问**：为什么接口里直接调用全局客户端就没法覆盖？
2. overrides 的 key 写成字符串会怎样？
3. 不 clear 有什么后果？

<details><summary>看答案</summary>
1. 覆盖机制只拦截依赖注入的解析过程，硬编码调用绕过了它。
2. 不报错也不生效，测试悄悄走真依赖，可能真发请求。
3. 后续测试继续用假依赖，出现顺序依赖的假通过/假失败。
</details>

## 项目对照（agent-starter）

本项目现在 mock 模型写死在 `agent_tools.mock_llm`，接口直接调用，没法在测试里换成「返回非法结构/未知工具」的假模型来测兜底逻辑。正确改造：`get_llm()` 依赖返回模型客户端，`/agent` 用 Depends 拿；测试覆盖成各种假实现，验证 422 兜底。这正是第 2 周接真模型前该做的重构。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

**测试时用 `app.dependency_overrides[原依赖] = 假依赖` 把真模型/真数据库换掉，测完清掉。**

- 覆盖没生效先查三件事：key 是不是同一个函数对象、接口是不是真走 Depends、clear 是不是提前执行了。
- 假依赖返回结构要和真的一致，否则测的是假象。

## 本章自检

- [ ] 能默写覆盖+清理并解释 key 必须是函数对象
- [ ] 能设计成功/失败/记录调用三类假依赖
- [ ] 能说出本项目 /agent 的重构步骤与四种假模型测试
