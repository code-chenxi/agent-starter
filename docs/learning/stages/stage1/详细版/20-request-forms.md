# 表单请求

清单：[阶段1 20-request-forms](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/request-forms/

## 本节目标

- 能说清表单编码与 JSON 编码的区别，以及各自适用场景。
- 会用 `Annotated[..., Form()]` 声明带校验的表单字段。
- 知道 python-multipart 的作用，客户端发送方式不会用错。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- JSON 接口字段靠模型或裸参数推断；表单字段必须显式写 `Annotated[str, Form()]`，否则会被当查询参数。
- 表单编码长得像查询串：`username=ada&password=s3cret`，放在请求体里，Content-Type 是 `application/x-www-form-urlencoded`。
- **必须装 `python-multipart`** 才能解析表单与文件，没装时接口直接报错，这是新手最常见的坑。
- `Form()` 与 `Query()/Path()` 用法一致：`min_length`、`ge/le`、默认值、可选字段都能写，校验失败同样 422。
- 表单值全是字符串，`score: int` 会自动把 `"5"` 转成 `5`，转不了 422。
- 客户端发送方式：浏览器原生 `<form>`、curl 用 `-d`、TestClient/httpx 用 `data=`；**用 `json=` 发表单接口必然 422**。
- 什么时候用表单：OAuth2 密码模式登录（规范要求）、对接只支持表单的第三方、简单 HTML 页面提交。
- 什么时候不用：自家前后端 API 优先 JSON，结构化、嵌套、类型都更清楚；表单只适合扁平键值。
- 密码字段照样只进不出：响应、日志里都不回显，示例用断言验证了这一点。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

当你需要接收表单字段而不是 JSON 时，可以使用 `Form`。

> **注意：注意**
>
>
> 要使用表单，首先安装 [`python-multipart`](https://github.com/Kludex/python-multipart)。
>
> 将其添加到你的项目中：
>
> ```console
> $ uv add python-multipart
> ```
>

### 导入 `Form` { #import-form }

从 `fastapi` 导入 `Form`：

```python
from typing import Annotated

from fastapi import FastAPI, Form

app = FastAPI()

@app.post("/login/")
async def login(username: Annotated[str, Form()], password: Annotated[str, Form()]):
    return {"username": username}
```

### 定义 `Form` 参数 { #define-form-parameters }

创建表单参数的方式与 `Body` 或 `Query` 相同：

```python
from typing import Annotated

from fastapi import FastAPI, Form

app = FastAPI()

@app.post("/login/")
async def login(username: Annotated[str, Form()], password: Annotated[str, Form()]):
    return {"username": username}
```

例如，在 OAuth2 规范的一种使用方式（称为“密码流”）中，要求将 `username` 和 `password` 作为表单字段发送。

<dfn title="规范">规范</dfn>要求这些字段必须精确命名为 `username` 和 `password`，并且作为表单字段发送，而不是 JSON。

使用 `Form` 可以像使用 `Body`（以及 `Query`、`Path`、`Cookie`）一样声明相同的配置，包括校验、示例、别名（例如将 `username` 写成 `user-name`）等。

> **注意：注意**
>
>
> `Form` 是直接继承自 `Body` 的类。
>

> **提示：提示**
>
>
> 要声明表单请求体，必须显式使用 `Form`，否则这些参数会被当作查询参数或请求体（JSON）参数。
>

### 布尔表单字段 { #boolean-form-fields }

浏览器在提交 HTML 表单时会忽略未选中的复选框。将布尔表单参数的默认值声明为 `False`，即可在复选框未选中时接收到 `False`：

```python
from typing import Annotated

from fastapi import FastAPI, Form

app = FastAPI()

@app.post("/preferences/")
async def update_preferences(subscribe: Annotated[bool, Form()] = False):
    return {"subscribe": subscribe}
```

选中的复选框会发送其值，默认值为 `"on"`。**FastAPI** 会将 `"on"` 解析为 `True`。

### 关于 "表单字段" { #about-form-fields }

HTML 表单（`<form></form>`）向服务器发送数据时通常会对数据使用一种“特殊”的编码方式，这与 JSON 不同。

**FastAPI** 会确保从正确的位置读取这些数据，而不是从 JSON 中读取。

> **警告：表单字段中的 `Json`**
>
>
> 包含 JSON 的表单字段仍然是表单数据。如果你使用 Pydantic 的 `Json[Item]` 声明该字段，Pydantic 会在 **FastAPI** 读取表单后解析该字段中的文本。浏览器可以从另一个源提交该表单，而无需进行 CORS 预检。
>
> 你很少需要在表单字段中使用 Pydantic 的 `Json`，我们也不建议在这里使用它。如果提交表单会更改数据，请考虑你的应用如何防止跨站请求伪造（CSRF）。
>

> **注意：技术细节**
>
>
> 表单数据通常使用“媒体类型” `application/x-www-form-urlencoded` 进行编码。
>
> 但当表单包含文件时，会编码为 `multipart/form-data`。你将在下一章阅读如何处理文件。
>
> 你可以使用 `Form(media_type="multipart/form-data")` 在 OpenAPI 中描述多部分表单。组合使用表单参数或模型时，只需在一个参数上设置即可。
>
> 如果你想了解更多关于这些编码和表单字段的信息，请参阅 [<abbr title="Mozilla Developer Network - Mozilla 开发者网络">MDN</abbr> Web 文档的 `POST`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods/POST)。
>

> **警告：警告**
>
>
> 你可以在一个*路径操作*中声明多个 `Form` 参数，但不能同时再声明要接收为 JSON 的 `Body` 字段，因为此时请求体会使用 `application/x-www-form-urlencoded` 而不是 `application/json` 进行编码。
>
> 这不是 **FastAPI** 的限制，而是 HTTP 协议的一部分。
>

### 小结 { #recap }

使用 `Form` 来声明表单数据输入参数。

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&quot;/login&quot;)<br>
def login(username: Annotated[str, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Form()</span>],<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;password: Annotated[str, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Form()</span>]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;username&quot;: username}<br>
# 客户端: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">data={</span>&quot;username&quot;: &quot;ada&quot;, &quot;password&quot;: &quot;...&quot;}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Form()</b>：声明字段从表单编码取，约等于 Spring 的 @RequestParam 表单绑定</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">表单字段</b>：Content-Type 是 application/x-www-form-urlencoded，不是 JSON</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">data=</b>：客户端用 data= 发表单，json= 发 JSON，别混</span></div>
</div>
</div>

## 增补：一问一答

**问**：表单接口用 `json=` 发送会怎样，为什么？

<details><summary>看答案</summary>
422。Content-Type 对不上，框架按表单编码解析不到字段。
</details>

**问**：没装 python-multipart 时表单接口会怎样？

<details><summary>看答案</summary>
解析直接失败报错，表单与文件上传都依赖它。
</details>

**问**：自家 API 为什么优先 JSON 而不是表单？

<details><summary>看答案</summary>
JSON 支持嵌套结构与明确类型，表单只有扁平字符串键值。
</details>

## 增补：项目对照（agent-starter）

- `/agent` 保持 JSON 不变，`AgentRequest` 模型就是正确形态。
- 将来加登录鉴权时，`POST /login` 必须按 OAuth2 规范收表单，本节的 `login` 示例就是雏形；真实实现要查库验哈希、发 token，密码绝不回显（示例断言了响应不含密码）。
- 若想做个零构建的调试页（原生 `<form>` 直接提交 prompt），后端需要一个表单版入口；但正式前端走 JSON，不要为调试页污染主接口。
- 字段超过四五个就升级到表单模型（21 节），签名保持干净。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**表单字段用 Form() 声明，编码是 urlencoded 不是 JSON**。OAuth2 登录就是表单，客户端 data= 与 json= 不能混。

## 本章自检

- [ ] 能说清表单编码与 JSON 编码在结构、类型、Content-Type 上的区别。
- [ ] 能写出带校验与默认值的 `Form()` 字段，并用 `data=` 正确发送。
- [ ] 知道 OAuth2 登录为什么必须是表单。
- [ ] 运行示例，确认正常登录、json 误发 422、评分校验 422 三处断言通过。
