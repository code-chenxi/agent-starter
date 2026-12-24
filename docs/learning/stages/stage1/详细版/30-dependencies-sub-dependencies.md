# 子依赖⭐

清单：[阶段1 30-dependencies-sub-dependencies](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/dependencies/sub-dependencies/

## 本节目标

- 会把依赖链式组装成分层结构（资源 → 身份 → 权限）。
- 理解同一请求内依赖结果缓存与 `use_cache=False` 的用途。
- 能区分 401/403 并在对应层抛出。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 子依赖写法与普通依赖相同：依赖函数的参数里写 `Annotated[dict, Depends(get_db)]`，框架递归先执行内层。
- 典型链：`get_db` 提供连接，`get_current_user` 依赖它 + token 头查用户，`require_admin` 再依赖当前用户查角色。
- **401 与 403 分工**：没认证/凭证无效 401，已认证但权限不足 403，子依赖链天然分层处理。
- **结果缓存**：同一请求内多处依赖同一函数，默认只执行一次、复用结果，不会重复查库开连接。
- `Depends(get_db, use_cache=False)` 强制每次重新执行，需要新鲜连接、随机值、时间戳时才用。
- 链中任一层抛 `HTTPException`，整条链短路，接口函数不执行。
- 依赖树在文档中合并展示：子依赖的查询/请求头参数都会出现在接口的 OpenAPI 描述里。
- 分层原则：底层依赖管资源（连接、配置），中层管身份（当前用户），上层管权限（角色、配额）。
- 类比 Spring：Bean 之间互相注入是同一思想，FastAPI 是按请求执行的函数链。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

FastAPI 支持创建含**子依赖项**的依赖项。

并且，可以按需声明任意**深度**的子依赖项嵌套层级。

**FastAPI** 负责处理解析不同深度的子依赖项。

### 第一层依赖项 “dependable” { #first-dependency-dependable }

你可以创建一个第一层依赖项（“dependable”），如下：

```python
from typing import Annotated

from fastapi import Cookie, Depends, FastAPI

app = FastAPI()

def query_extractor(q: str | None = None):
    return q

def query_or_cookie_extractor(
    q: Annotated[str, Depends(query_extractor)],
    last_query: Annotated[str | None, Cookie()] = None,
):
    if not q:
        return last_query
    return q

@app.get("/items/")
async def read_query(
    query_or_default: Annotated[str, Depends(query_or_cookie_extractor)],
):
    return {"q_or_cookie": query_or_default}
```

这段代码声明了类型为 `str` 的可选查询参数 `q`，然后返回这个查询参数。

这个函数很简单（不过也没什么用），但却有助于让我们专注于了解子依赖项的工作方式。

### 第二层依赖项，“dependable”和“dependant” { #second-dependency-dependable-and-dependant }

接下来，创建另一个依赖项函数（一个“dependable”），并同时为它自身再声明一个依赖项（因此它同时也是一个“dependant”）：

```python
from typing import Annotated

from fastapi import Cookie, Depends, FastAPI

app = FastAPI()

def query_extractor(q: str | None = None):
    return q

def query_or_cookie_extractor(
    q: Annotated[str, Depends(query_extractor)],
    last_query: Annotated[str | None, Cookie()] = None,
):
    if not q:
        return last_query
    return q

@app.get("/items/")
async def read_query(
    query_or_default: Annotated[str, Depends(query_or_cookie_extractor)],
):
    return {"q_or_cookie": query_or_default}
```

这里重点说明一下声明的参数：

* 尽管该函数自身是依赖项（“dependable”），但还声明了另一个依赖项（它“依赖”于其他对象）
    * 该函数依赖 `query_extractor`, 并把 `query_extractor` 的返回值赋给参数 `q`
* 同时，该函数还声明了类型是 `str` 的可选 cookie（`last_query`）
    * 用户未提供查询参数 `q` 时，则使用上次使用后保存在 cookie 中的查询

### 使用依赖项 { #use-the-dependency }

接下来，就可以使用依赖项：

```python
from typing import Annotated

from fastapi import Cookie, Depends, FastAPI

app = FastAPI()

def query_extractor(q: str | None = None):
    return q

def query_or_cookie_extractor(
    q: Annotated[str, Depends(query_extractor)],
    last_query: Annotated[str | None, Cookie()] = None,
):
    if not q:
        return last_query
    return q

@app.get("/items/")
async def read_query(
    query_or_default: Annotated[str, Depends(query_or_cookie_extractor)],
):
    return {"q_or_cookie": query_or_default}
```

> **注意：注意**
>
>
> 注意，这里在*路径操作函数*中只声明了一个依赖项，即 `query_or_cookie_extractor` 。
>
> 但 **FastAPI** 必须先处理 `query_extractor`，以便在调用 `query_or_cookie_extractor` 时使用 `query_extractor` 返回的结果。
>

```mermaid
graph TB

query_extractor(["query_extractor"])
query_or_cookie_extractor(["query_or_cookie_extractor"])

read_query["/items/"]

query_extractor --> query_or_cookie_extractor --> read_query
```

### 多次使用同一个依赖项 { #using-the-same-dependency-multiple-times }

如果在同一个*路径操作* 多次声明了同一个依赖项，例如，多个依赖项共用一个子依赖项，**FastAPI** 在处理同一请求时，只调用一次该子依赖项。

FastAPI 不会为同一个请求多次调用同一个依赖项，而是把依赖项的返回值进行<dfn title="用于存储已计算/生成的值，以便复用而无需再次计算的实用工具/系统">「缓存」</dfn>，并把它传递给同一请求中所有需要使用该返回值的「依赖方」。

在高级使用场景中，如果不想使用「缓存」值，而是需要在同一请求的每一步操作（可能多次）中都实际调用依赖项，可以在使用 `Depends` 时设置参数 `use_cache=False`：

**Python**

```Python hl_lines="2"
async def needy_dependency(
    fresh_value: Annotated[str, Depends(get_value, use_cache=False)],
):
    return {"fresh_value": fresh_value}
```

**Python 非 Annotated**

/// tip | 提示

尽可能优先使用 `Annotated` 版本。

///

```Python hl_lines="1"
async def needy_dependency(fresh_value: str = Depends(get_value, use_cache=False)):
    return {"fresh_value": fresh_value}
```

### 小结 { #recap }

千万别被本章里这些花里胡哨的词藻吓倒了，其实**依赖注入**系统非常简单。

依赖注入无非是与*路径操作函数*一样的函数罢了。

但它依然非常强大，能够声明任意嵌套深度的「图」或树状的依赖结构。

> **提示：提示**
>
>
> 这些简单的例子现在看上去虽然没有什么实用价值，
>
> 但在**安全**一章中，您会了解到这些例子的用途，
>
> 以及这些例子所能节省的代码量。
>

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
def query_extractor(q: str | None = None):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return q<br>
<br>
def query_or_cookie_extractor(<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;q: Annotated[str, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Depends(query_extractor)</span>],<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;last_query: Annotated[str | None, Cookie()] = None):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">q or last_query</span><br>
<br>
@app.get(&quot;/items/&quot;)<br>
def read_items(final: Annotated[str,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Depends(query_or_cookie_extractor)</span>]): ...
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">子依赖</b>：官方：依赖的参数里再写 Depends，框架递归解析整棵依赖树</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">分层组合</b>：下层抽取、上层组合，鉴权链就是这么叠的</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">接口只声明顶层</b>：同一依赖一请求内默认只执行一次，结果缓存复用</span></div>
</div>
</div>

## 增补：一问一答

**问**：同一请求两处依赖 `get_db`，执行几次？怎么强制每次执行？

<details><summary>看答案</summary>
默认一次、结果复用；`use_cache=False` 强制每次执行。
</details>

**问**：401 与 403 在子依赖链里各由哪层抛？

<details><summary>看答案</summary>
身份层（查不到用户）抛 401，权限层（角色不足）抛 403。
</details>

**问**：子依赖的参数会出现在接口文档里吗？

<details><summary>看答案</summary>
会，依赖树参数合并进接口的 OpenAPI 描述。
</details>

## 增补：项目对照（agent-starter）

规划中的依赖链：

- `get_settings`（资源层）：模型名、超时、配额上限等配置。
- `get_model_client` 依赖 settings：构造模型客户端，测试时覆盖成 mock。
- `get_current_user` 依赖数据库 + token：身份层，36 节正式形态。
- `check_quota` 依赖当前用户：权限层，超限 429 拦在调用模型之前，省钱也省时。
- 工具权限分层：只读工具普通用户可用，写操作工具走 `require_admin` 同类依赖，Agent 执行前先过权限层。
接口函数最终只声明最上层依赖，业务代码拿到的是已校验的用户与客户端，不再重复样板判断。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**依赖可以套依赖，框架递归解析**。同一依赖一请求只执行一次（use_cache 可关），分层做鉴权链。

## 本章自检

- [ ] 能默写 get_db → get_current_user → require_admin 三层链。
- [ ] 能用计数器验证缓存只执行一次，并说清 use_cache=False 的适用场景。
- [ ] 能说清 401/403 各在哪层抛。
- [ ] 运行示例，确认身份、权限、缓存、关缓存四组断言通过。
