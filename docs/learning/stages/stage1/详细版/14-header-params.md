# 请求头参数

清单：[阶段1 14-header-params](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/header-params/

## 本节目标

- 能用 Header() 读头并说清命名转换
- 知道重复头的 list 接收方式
- 知道头的适用场景与边界

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **`Header()` 标注来源是请求头**：`user_agent: Annotated[str | None, Header()] = None` 读 User-Agent 头。
- **下划线自动转连字符**：参数名 user_agent 对应头名 User-Agent（大小写不敏感），这是 HTTP 头命名习惯的适配。
- **不想转换用 `convert_underscores=False`**：Header(convert_underscores=False) 后按参数名原样匹配（少用）。
- **重复头用 list[str]**：同一头出现多次（如 X-Token 传两遍）时标 list 接收全部值。
- **校验同构**：Header(min_length=...) 等规则与 Query 一致；必填头缺失 422。
- **认证头别手读**：Authorization 的标准处理在安全章节（OAuth2/API Key 依赖），手读易漏校验。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

定义 `Header` 参数的方式与定义 `Query`、`Path`、`Cookie` 参数相同。

### 导入 `Header` { #import-header }

首先，导入 `Header`：

```python
from typing import Annotated

from fastapi import FastAPI, Header

app = FastAPI()

@app.get("/items/")
async def read_items(user_agent: Annotated[str | None, Header()] = None):
    return {"User-Agent": user_agent}
```

### 声明 `Header` 参数 { #declare-header-parameters }

然后，使用和 `Path`、`Query`、`Cookie` 一样的结构定义 header 参数。

第一个值是默认值，还可以传递所有验证参数或注释参数：

```python
from typing import Annotated

from fastapi import FastAPI, Header

app = FastAPI()

@app.get("/items/")
async def read_items(user_agent: Annotated[str | None, Header()] = None):
    return {"User-Agent": user_agent}
```

> **注意：技术细节**
>
>
> `Header` 是 `Path`、`Query`、`Cookie` 的**兄弟类**，都继承自共用的 `Param` 类。
>
> 注意，从 `fastapi` 导入的 `Query`、`Path`、`Header` 等对象，实际上是返回特殊类的函数。
>

> **注意：note**
>
>
> 必须使用 `Header` 声明 header 参数，否则该参数会被解释为查询参数。
>

### 自动转换 { #automatic-conversion }

`Header` 比 `Path`、`Query` 和 `Cookie` 提供了更多功能。

大部分标准请求头用**连字符**分隔，即**减号**（`-`）。

但是 `user-agent` 这样的变量在 Python 中是无效的。

因此，默认情况下，`Header` 把参数名中的字符由下划线（`_`）改为连字符（`-`）来提取并存档请求头 。

同时，HTTP 的请求头不区分大小写，可以使用 Python 标准样式（即 **snake_case**）进行声明。

因此，可以像在 Python 代码中一样使用 `user_agent` ，无需把首字母大写为 `User_Agent` 等形式。

如需禁用下划线自动转换为连字符，可以把 `Header` 的 `convert_underscores` 参数设置为 `False`：

```python
from typing import Annotated

from fastapi import FastAPI, Header

app = FastAPI()

@app.get("/items/")
async def read_items(
    strange_header: Annotated[str | None, Header(convert_underscores=False)] = None,
):
    return {"strange_header": strange_header}
```

> **警告：note**
>
>
> 注意，使用 `convert_underscores = False` 要慎重，有些 HTTP 代理和服务器不支持使用带有下划线的请求头。
>

### 重复的请求头 { #duplicate-headers }

有时，可能需要接收重复的请求头。即同一个请求头有多个值。

类型声明中可以使用 `list` 定义多个请求头。

使用 Python `list` 可以接收重复请求头所有的值。

例如，声明 `X-Token` 多次出现的请求头，可以写成这样：

```python
from typing import Annotated

from fastapi import FastAPI, Header

app = FastAPI()

@app.get("/items/")
async def read_items(x_token: Annotated[list[str] | None, Header()] = None):
    return {"X-Token values": x_token}
```

与*路径操作*通信时，以下面的方式发送两个 HTTP 请求头：

```
X-Token: foo
X-Token: bar
```

响应结果是：

```JSON
{
    "X-Token values": [
        "bar",
        "foo"
    ]
}
```

### 小结 { #recap }

使用 `Header` 声明请求头的方式与 `Query`、`Path` 、`Cookie` 相同。

不用担心变量中的下划线，**FastAPI** 可以自动转换。

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/whoami&quot;)<br>
def whoami(<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">user_agent</span>: Annotated[str | None, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Header()</span>] = None,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">x_request_id</span>: Annotated[str | None, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Header()</span>] = None):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">user_agent</span>&quot;: user_agent}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Header()</b>：从请求头取数，约等于 Spring 的 @RequestHeader</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">user_agent</b>：下划线自动对应连字符：user_agent ↔ User-Agent 头</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">x_request_id</b>：自定义头 X-Request-Id 同理，追踪 ID 常用它传递</span></div>
</div>
</div>

## 增补：一问一答

**问**：参数 x_request_id 对应哪个头？

<details><summary>看答案</summary>
X-Request-Id，下划线自动转连字符、大小写不敏感。
</details>

**问**：同一头传多次怎么接收？

<details><summary>看答案</summary>
参数标 list[str] 并用 Header()。
</details>

**问**：Authorization 头该手读吗？

<details><summary>看答案</summary>
不推荐，用安全章节的标准依赖处理。
</details>

## 增补：项目对照（agent-starter）

- 给 /agent 加 X-Request-Id 头做链路追踪，日志里带上它，排查问题能串起一次调用。
- 将来接 API Key 鉴权时，key 放 X-API-Key 头，用 Header 读或走安全依赖。
- 读 User-Agent 区分调用方是浏览器还是脚本，统计与限流策略可不同。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**请求头用 Header() 声明，下划线自动转连字符匹配**。重复头用 list[str] 收，追踪类信息走头不走参数。

## 本章自检

- [ ] 能用 Header() 读头并说清命名转换
- [ ] 知道重复头的 list 接收方式
- [ ] 知道头的适用场景与边界
