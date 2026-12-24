# Cookie 参数模型

清单：[阶段1 15-cookie-param-models](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/cookie-param-models/

## 本节目标

- 能定义并注入 Cookie 模型
- 知道 extra 策略与查询模型的差异原因

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **Cookie 模型 = BaseModel + `Annotated[Model, Cookie()]`**，字段即 Cookie 名，默认值即缺失时的取值。
- **`extra='forbid'` 在 Cookie 模型上要慎用**：浏览器会带一堆无关 Cookie（统计、广告），forbid 会把正常请求全 422。
- **字段约束照常可用**：Field(pattern=...) 校验会话 id 格式等。
- **模型复用**：多个接口共用同一组 Cookie（会话+主题+语言），定义一次处处注入。
- **与查询模型的区别只有来源**：Query() 换 Cookie()，其余写法、校验、文档生成一致。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

如果你有一组相关的 **cookie**，你可以创建一个 **Pydantic 模型**来声明它们。🍪

这将允许你在**多个地方**能够**重用模型**，并且可以一次性声明所有参数的验证方式和元数据。😎

> **注意：注意**
>
>
> 自 FastAPI 版本 `0.115.0` 起支持此功能。🤓
>

> **提示：提示**
>
>
> 此技术同样适用于 `Query` 、 `Cookie` 和 `Header` 。😎
>

### 带有 Pydantic 模型的 Cookie { #cookies-with-a-pydantic-model }

在 **Pydantic** 模型中声明所需的 **cookie** 参数，然后将参数声明为 `Cookie` ：

```python
from typing import Annotated

from fastapi import Cookie, FastAPI
from pydantic import BaseModel

app = FastAPI()

class Cookies(BaseModel):
    session_id: str
    fatebook_tracker: str | None = None
    googall_tracker: str | None = None

@app.get("/items/")
async def read_items(cookies: Annotated[Cookies, Cookie()]):
    return cookies
```

**FastAPI** 将从请求中接收到的 **cookie** 中**提取**出**每个字段**的数据，并提供你定义的 Pydantic 模型。

### 查看文档 { #check-the-docs }

你可以在文档 UI 的 `/docs` 中查看定义的 cookie：

![官方示意图](../assets/15-cookie-param-models-official-image01.png)

> **注意：注意**
>
>
> 请记住，由于**浏览器**以特殊方式**处理 cookie**，并在后台进行操作，因此它们**不会**轻易允许 **JavaScript** 访问这些 cookie。
>
> 如果你访问 `/docs` 的 **API 文档 UI**，你将能够查看你*路径操作*的 cookie **文档**。
>
> 但是即使你**填写数据**并点击“执行”，由于文档界面使用 **JavaScript**，cookie 将不会被发送。而你会看到一条**错误**消息，就好像你没有输入任何值一样。
>

### 禁止额外的 Cookie { #forbid-extra-cookies }

在某些特殊使用情况下（可能并不常见），你可能希望**限制**你想要接收的 cookie。

你的 API 现在可以控制自己的 <dfn title="只是个玩笑，别当真。和 cookie 同意无关，不过连 API 现在都能拒绝可怜的 cookie，挺好玩的。来，吃块小饼干吧。🍪">cookie 同意</dfn>。🤪🍪

你可以使用 Pydantic 的模型配置来禁止（ `forbid` ）任何额外（ `extra` ）字段：

```python
from typing import Annotated

from fastapi import Cookie, FastAPI
from pydantic import BaseModel

app = FastAPI()

class Cookies(BaseModel):
    model_config = {"extra": "forbid"}

    session_id: str
    fatebook_tracker: str | None = None
    googall_tracker: str | None = None

@app.get("/items/")
async def read_items(cookies: Annotated[Cookies, Cookie()]):
    return cookies
```

如果客户端尝试发送一些**额外的 cookie**，他们将收到**错误**响应。

可怜的 cookie 通知条，费尽心思为了获得你的同意，却被<dfn title="又是个玩笑，别理我。给你的小饼干配点咖啡吧。☕">API 拒绝了</dfn>。🍪

例如，如果客户端尝试发送一个值为 `good-list-please` 的 `santa_tracker` cookie，客户端将收到一个**错误**响应，告知他们 `santa_tracker` <dfn title="圣诞老人不赞成没有小饼干。🎅 好吧，不再讲 cookie 的笑话了。">cookie 是不允许的</dfn>：

```json
{
    "detail": [
        {
            "type": "extra_forbidden",
            "loc": ["cookie", "santa_tracker"],
            "msg": "Extra inputs are not permitted",
            "input": "good-list-please",
        }
    ]
}
```

### 组合参数模型 { #combine-parameter-models }

你可以将多个 cookie 参数模型与单独的 cookie 参数及依赖项组合使用。每个模型都会独立提取和验证，具体说明请参阅[查询参数模型](https://fastapi.tiangolo.com/zh/tutorial/query-param-models/#combine-parameter-models)。

每个模型的 `extra` 配置适用于所有 cookie 参数，包括在其他模型或依赖项中声明的参数。使用 `extra="forbid"` 时，该模型之外的任何 cookie 都会被拒绝。使用 `extra="allow"` 时，这些 cookie 会作为模型的额外字段包含在内。

### 可选 Cookie 参数模型 { #optional-cookie-parameter-models }

使用 `| None` 并将默认值设为 `None` 来声明 cookie 参数模型，即可将这组参数设为可选。

```python
from typing import Annotated

from fastapi import Cookie, FastAPI
from pydantic import BaseModel

app = FastAPI()

class Preferences(BaseModel):
    theme: str
    locale: str

@app.get("/items/")
async def read_items(preferences: Annotated[Preferences | None, Cookie()] = None):
    return preferences
```

如果既未发送 `theme` 也未发送 `locale`，则 `preferences` 为 `None`。如果发送了其中任意一个，FastAPI 就会验证模型，并要求两个字段都存在。

默认值、额外字段和 OpenAPI 的规则与[可选查询参数模型](https://fastapi.tiangolo.com/zh/tutorial/query-param-models/#optional-query-parameter-models)相同。

### 总结 { #summary }

你可以使用 **Pydantic 模型**在 **FastAPI** 中声明 <dfn title="临走前再吃一块小饼干吧。🍪">**cookie**</dfn>。😎

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">class SessionCookies(BaseModel):</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;session_id: str | None = None<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">theme: str = &quot;light&quot;</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;lang: str = &quot;zh&quot;<br>
<br>
@app.get(&quot;/me&quot;)<br>
def me(cookies: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Annotated[SessionCookies, Cookie()]</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return cookies.model_dump()
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Cookie 模型</b>：一组 Cookie 打包成模型，字段带默认值和校验</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">默认值</b>：没带这个 Cookie 就用默认值，偏好类 Cookie 常用</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Cookie() 注入</b>：和查询参数模型同一套路，换个来源标记</span></div>
</div>
</div>

## 增补：一问一答

**问**：Cookie 模型怎么注入？

<details><summary>看答案</summary>
Annotated[模型类, Cookie()]。
</details>

**问**：为什么 Cookie 模型慎用 extra='forbid'？

<details><summary>看答案</summary>
浏览器会带无关 Cookie，forbid 会误杀正常请求。
</details>

**问**：和查询参数模型的区别？

<details><summary>看答案</summary>
只有来源标注不同（Cookie() vs Query()），其余同构。
</details>

## 增补：项目对照（agent-starter）

- 网页版 Agent 的会话、主题、语言三个 Cookie 收成 SessionCookies 模型，各接口统一注入。
- 切记别对 Cookie 模型开 extra='forbid'，浏览器杂 Cookie 会误伤。
- 模型字段给默认值，匿名访问（无 Cookie）也能正常走默认主题/语言。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**一组 Cookie 打包成 BaseModel，用 Cookie() 注入**。和查询/表单模型统一思路，默认值处理偏好类 Cookie。

## 本章自检

- [ ] 能定义并注入 Cookie 模型
- [ ] 知道 extra 策略与查询模型的差异原因
