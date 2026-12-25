# 模板引擎

清单：[阶段2 19-templates](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/templates/（MIT 许可）

## 本节目标

- 能渲染带变量与循环的模板
- 知道自动转义与 |safe 风险
- 会用 extends 继承骨架

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **Jinja2Templates(directory=...)**：模板放独立目录，TemplateResponse(request, 'x.html', {...}) 渲染
- **request 必须传**：新版 TemplateResponse 第一参是 request，url_for 等才能工作
- **自动转义防 XSS**：Jinja2 默认转义变量，|safe 要慎用
- **静态文件配套**：CSS/JS 用 StaticFiles 挂载，模板里 url_for('static', path=...) 引用
- **适合场景有限**：管理后台、通知邮件、状态页；复杂交互仍是前端框架的活
- **模板也是代码**：逻辑别堆模板里，数据在接口层算好再传

</details>

---
render_macros: false
---

### 模板 { #templates }

你可以在 **FastAPI** 中使用任何你想用的模板引擎。

常见选择是 Jinja2，它也是 Flask 和其他工具使用的模板引擎。

有一些工具可以轻松配置它，你可以直接在 **FastAPI** 应用中使用（由 Starlette 提供）。

### 安装依赖项 { #install-dependencies }

将 `jinja2` 添加到你的项目中：

```console
$ uv add jinja2

---> 100%
```

### 使用 `Jinja2Templates` { #using-jinja2templates }

* 导入 `Jinja2Templates`。
* 创建可复用的 `templates` 对象。
* 在返回模板的*路径操作*中声明 `Request` 参数。
* 使用你创建的 `templates` 渲染并返回 `TemplateResponse`，传递模板的名称、请求对象以及一个包含多个键值对（用于 Jinja2 模板）的 "context" 字典。

```python
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

@app.get("/items/{id}", response_class=HTMLResponse)
async def read_item(request: Request, id: str):
    return templates.TemplateResponse(
        request=request, name="item.html", context={"id": id}
    )
```

> **注意：注意**
>
>
> 在 FastAPI 0.108.0，Starlette 0.29.0 之前，`name` 是第一个参数。
>
> 并且，在此之前的旧版本中，`request` 对象是作为 Jinja2 的 context 中的键值对的一部分传递的。
>

> **提示：提示**
>
>
> 通过声明 `response_class=HTMLResponse`，文档 UI 就能知道响应会是 HTML。
>

> **注意：技术细节**
>
>
> 你还可以使用 `from starlette.templating import Jinja2Templates`。
>
> **FastAPI** 将同一个 `starlette.templating` 作为 `fastapi.templating` 提供，只是为了方便开发者使用。但绝大多数可用响应都直接来自 Starlette。`Request` 和 `StaticFiles` 也一样。
>

### 编写模板 { #writing-templates }

然后你可以在 `templates/item.html` 编写一个模板，例如：

```jinja hl_lines="7"
{!../../docs_src/templates/templates/item.html!}
```

#### 模板上下文值 { #template-context-values }

在包含如下语句的 HTML 中：

```jinja
Item ID: {{ id }}
```

...它会显示你传入的 "context" `dict` 中取得的 `id`：

```Python
{"id": id}
```

例如，当 ID 为 `42` 时，会渲染成：

```html
Item ID: 42
```

#### 模板 `url_for` 参数 { #template-url-for-arguments }

你还可以在模板内使用 `url_for()`，其参数与*路径操作函数*使用的参数相同。

所以，该部分：

```jinja
<a href="{{ url_for('read_item', id=id) }}">
```

...将生成一个链接，指向由*路径操作函数* `read_item(id=id)` 处理的同一个 URL。

`url_for()` 根据当前请求返回一个包含协议和主机的绝对 URL。

例如，如果你的应用部署在 `https://example.com`，当 ID 为 `42` 时，会渲染成：

```html
<a href="https://example.com/items/42">
```

#### 模板中的 URL 路径 { #url-paths-in-templates }

对于指向同一站点的链接，你可以使用 `.path` 属性仅获取 URL 路径，例如，在 `templates/item_path.html` 中：

```jinja hl_lines="4 7"
{!../../docs_src/templates/templates/item_path.html!}
```

将模板名称传递给 `TemplateResponse`：

```python
@app.get("/items/{id}", response_class=HTMLResponse)
async def read_item(request: Request, id: str):
    return templates.TemplateResponse(
        request=request, name="item_path.html", context={"id": id}
    )
```

使用同一个示例，条目链接会渲染成：

```html
<a href="/items/42">
```

开头的 `/` 表示该路径相对于当前站点的根路径。

`.path` 属性不包含协议、主机、查询参数和片段。对于指向其他主机的链接，请使用完整 URL。

> **提示：提示**
>
>
> 如果你的应用位于代理之后，请按照[代理背后](https://fastapi.tiangolo.com/zh/behind-a-proxy/)中的说明配置转发请求头和 `root_path`。
>

### 模板与静态文件 { #templates-and-static-files }

你还可以在模板内部使用 `url_for()`，例如将它与你挂载的 `name="static"` 的 `StaticFiles` 一起使用。

```jinja hl_lines="4"
{!../../docs_src/templates/templates/item.html!}
```

在这个示例中，它会通过以下内容链接到 `static/styles.css` 中的 CSS 文件：

```CSS hl_lines="4"
{!../../docs_src/templates/static/styles.css!}
```

而且因为你使用了 `StaticFiles`，该 CSS 文件会由你的 **FastAPI** 应用在 URL `/static/styles.css` 自动提供。

### 更多说明 { #more-details }

包括如何测试模板在内的更多详情，请查看 [Starlette 的模板文档](https://starlette.dev/templates/)。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
templates = <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Jinja2Templates</span>(directory=&#x27;templates&#x27;)<br>
<br>
@app.get(&#x27;/items/{id}&#x27;, response_class=HTMLResponse)<br>
def page(<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">request</span>: Request, id: int):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return templates.TemplateResponse(request, &#x27;item.html&#x27;, {&#x27;id&#x27;: id})
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Jinja2Templates(directory=...)</b>：模板放独立目录，TemplateResponse(request, &#x27;x.html&#x27;, {...}) 渲染</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">request 必须传</b>：新版 TemplateResponse 第一参是 request，url_for 等才能工作</span></div>
</div>
</div>

## 一问一答

**问**：TemplateResponse 第一参是什么？

<details><summary>看答案</summary>
request。
</details>

**问**：默认转义防什么？

<details><summary>看答案</summary>
XSS。
</details>

**问**：模板适合什么页面？

<details><summary>看答案</summary>
管理页/报告/邮件等简单服务端页面。
</details>

## 项目对照（agent-starter）

对照 agent-starter：给评估结果做个简单 HTML 报告页、或服务状态页，用模板最省事；正式聊天界面仍走前端。示例用临时目录建模板，不依赖仓库文件。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

服务端渲染 HTML 用 Jinja2Templates：接口准备数据、模板负责长相，适合管理页、邮件、简单站点，不替代前端框架。

- TemplateResponse 忘传 request
- 用户输入 |safe 输出，XSS

## 本章自检

- [ ] 能渲染带变量与循环的模板
- [ ] 知道自动转义与 |safe 风险
- [ ] 会用 extends 继承骨架
- [ ] 示例 `examples/stage2/19_templates.py` 能独立跑通并看懂每条断言
