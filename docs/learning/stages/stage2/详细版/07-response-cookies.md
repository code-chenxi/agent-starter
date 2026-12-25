# 响应 Cookie

清单：[阶段2 07-response-cookies](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/response-cookies/（MIT 许可）

## 本节目标

- 能种 httponly 登录 Cookie 并删除
- 说清三个安全开关各防什么
- 知道 Cookie 只放不透明值

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **set_cookie 在 Response 上**：注入 Response 参数或直接返回响应对象时调用
- **httponly 防 JS 读取**：登录 Cookie 必开，XSS 也偷不走
- **samesite 防 CSRF**：Lax 是常用默认，跨站嵌入才需要 None+Secure
- **secure 只走 HTTPS**：生产必开，本地 http 调试时开了会存不上
- **delete_cookie 要对齐参数**：path/domain 不一致删不掉，是经典坑
- **Cookie 不是保险箱**：明文存浏览器，敏感数据只放不透明 id 或签名值

</details>

### 使用 `Response` 参数 { #use-a-response-parameter }

你可以在*路径操作函数*中声明一个类型为 `Response` 的参数。

然后你可以在这个*临时*响应对象中设置 Cookie。

```python
from fastapi import FastAPI, Response

app = FastAPI()

@app.post("/cookie-and-object/")
def create_cookie(response: Response):
    response.set_cookie(key="fakesession", value="fake-cookie-session-value")
    return {"message": "Come to the dark side, we have cookies"}
```

然后你可以像平常一样返回所需的任何对象（`dict`、数据库模型等）。

如果你声明了 `response_model`，它仍会用于过滤和转换你返回的对象。

**FastAPI** 会使用这个*临时*响应来提取 Cookie（还有 header 和状态码），并将它们放入最终响应中；最终响应包含你返回的值，并经过任何 `response_model` 过滤。

你也可以在依赖项中声明 `Response` 参数，并在其中设置 Cookie（和 header）。

### 直接返回 `Response` { #return-a-response-directly }

在代码中直接返回 `Response` 时，你也可以创建 Cookie。

为此，你可以按照[直接返回 Response](https://fastapi.tiangolo.com/zh/response-directly/)中的说明创建一个响应。

然后在其中设置 Cookie，并返回它：

```python
from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI()

@app.post("/cookie/")
def create_cookie():
    content = {"message": "Come to the dark side, we have cookies"}
    response = JSONResponse(content=content)
    response.set_cookie(key="fakesession", value="fake-cookie-session-value")
    return response
```

> **提示：提示**
>
>
> 请记住，如果你直接返回响应，而不是使用 `Response` 参数，FastAPI 会直接返回它。
>
> 因此，你必须确保你的数据类型正确。例如，如果你返回的是 `JSONResponse`，数据就需要兼容 JSON。
>
> 并且还要确保你没有发送本应由 `response_model` 过滤的数据。
>

#### 更多信息 { #more-info }

> **注意：技术细节**
>
>
> 你也可以使用 `from starlette.responses import Response` 或者 `from starlette.responses import JSONResponse`。
>
> **FastAPI** 为了方便开发者，提供了与 `starlette.responses` 相同的 `fastapi.responses`。但大多数可用的响应都直接来自 Starlette。
>
> 由于 `Response` 经常用于设置 header 和 Cookie，**FastAPI** 也在 `fastapi.Response` 中提供了它。
>

要查看所有可用参数和选项，请查看 [Starlette 文档](https://starlette.dev/responses/#set-cookie)。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&#x27;/login&#x27;)<br>
def login(response: Response):<br>
&nbsp;&nbsp;&nbsp;&nbsp;response.<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">set_cookie</span>(&#x27;session&#x27;, &#x27;abc&#x27;, <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">httponly</span>=True, <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">samesite</span>=&#x27;lax&#x27;)<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&#x27;ok&#x27;: True}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">set_cookie 在 Response 上</b>：注入 Response 参数或直接返回响应对象时调用</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">httponly 防 JS 读取</b>：登录 Cookie 必开，XSS 也偷不走</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">samesite 防 CSRF</b>：Lax 是常用默认，跨站嵌入才需要 None+Secure</span></div>
</div>
</div>

## 一问一答

**问**：httponly 防什么？

<details><summary>看答案</summary>
JS 读取，缓解 XSS 偷 Cookie。
</details>

**问**：本地调试 Cookie 存不上先查什么？

<details><summary>看答案</summary>
是不是开了 secure 却在 http 下。
</details>

**问**：删不掉 Cookie 常见原因？

<details><summary>看答案</summary>
path/domain 与设置时不一致。
</details>

## 项目对照（agent-starter）

对照 agent-starter：将来加登录时，refresh token 放 httponly Cookie，access token 走 Authorization 头；记住上次选的模型这种偏好可放普通 Cookie。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

response.set_cookie 把状态种回浏览器：登录态、偏好、会话 id 都靠它，httponly/samesite/secure 三个开关决定安不安全。

- 登录 Cookie 没开 httponly
- 本地 http 开 secure，死活存不上还查不出原因

## 本章自检

- [ ] 能种 httponly 登录 Cookie 并删除
- [ ] 说清三个安全开关各防什么
- [ ] 知道 Cookie 只放不透明值
- [ ] 示例 `examples/stage2/07_response_cookies.py` 能独立跑通并看懂每条断言
