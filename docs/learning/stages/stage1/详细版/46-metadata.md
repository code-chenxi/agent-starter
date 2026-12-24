# 元数据与文档地址：把 API 文档做专业

清单：[阶段1 46-metadata](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/metadata/

## 本节目标

- 会配 FastAPI 构造参数（title/description/version）
- 知道 /docs、/redoc、/openapi.json 三个地址
- 会用 openapi_tags 给分组写说明

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **title/version 必写**：`FastAPI(title="Agent API", version="0.1.0")`，显示在文档页顶部并写入 OpenAPI 的 info 段。
- **description 支持 Markdown**：长描述用 Markdown 写清认证方式、限流、错误码约定，文档页直接渲染。
- **summary 一句话定位**：`summary` 是短句版介绍，与长 description 并存，工具生成客户端时也会用到。
- **openapi_tags 给分组加说明**：定义每个 tag 的描述甚至外部文档链接，`/docs` 里分组标题下显示说明，不只是光秃秃的分组名。
- **contact/license/terms**：联系人、许可证、服务条款写进元数据，对外发布的 API 显得正规，内部项目也可省略。
- **文档地址可改可关**：`docs_url="/api-docs"` 改路径；`docs_url=None, redoc_url=None, openapi_url=None` 全关，生产环境防接口结构裸奔。
- **路由级 summary/description**：每个路由可写 `summary`、`description`、`deprecated=True`，文档里逐接口说明，废弃接口有醒目标记。
- **openapi.json 是机器合同**：前端代码生成、接口测试、网关导入都吃这份 JSON；元数据质量直接影响生成物质量。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

你可以在 **FastAPI** 应用程序中自定义多个元数据配置。

### API 元数据 { #metadata-for-api }

你可以在设置 OpenAPI 规范和自动 API 文档 UI 中使用的以下字段：

| 参数 | 类型 | 描述 |
|------------|------|-------------|
| `title` | `str` | API 的标题。 |
| `summary` | `str` | API 的简短摘要。 <small>自 OpenAPI 3.1.0、FastAPI 0.99.0 起可用。</small> |
| `description` | `str` | API 的简短描述。可以使用 Markdown。 |
| `version` | `str` | API 的版本。这是你自己的应用程序的版本，而不是 OpenAPI 的版本。例如 `2.5.0`。 |
| `terms_of_service` | `str` | API 服务条款的 URL。如果提供，则必须是 URL。 |
| `contact` | `dict` | 公开的 API 的联系信息。它可以包含多个字段。<details><summary><code>contact</code> 字段</summary><table><thead><tr><th>参数</th><th>类型</th><th>描述</th></tr></thead><tbody><tr><td><code>name</code></td><td><code>str</code></td><td>联系人/组织的识别名称。</td></tr><tr><td><code>url</code></td><td><code>str</code></td><td>指向联系信息的 URL。必须采用 URL 格式。</td></tr><tr><td><code>email</code></td><td><code>str</code></td><td>联系人/组织的电子邮件地址。必须采用电子邮件地址的格式。</td></tr></tbody></table></details> |
| `license_info` | `dict` | 公开的 API 的许可证信息。它可以包含多个字段。<details><summary><code>license_info</code> 字段</summary><table><thead><tr><th>参数</th><th>类型</th><th>描述</th></tr></thead><tbody><tr><td><code>name</code></td><td><code>str</code></td><td><strong>必须</strong>（如果设置了 <code>license_info</code>）。用于 API 的许可证名称。</td></tr><tr><td><code>identifier</code></td><td><code>str</code></td><td>API 的 [SPDX](https://spdx.org/licenses/) 许可证表达式。字段 <code>identifier</code> 与字段 <code>url</code> 互斥。<small>自 OpenAPI 3.1.0、FastAPI 0.99.0 起可用。</small></td></tr><tr><td><code>url</code></td><td><code>str</code></td><td>用于 API 的许可证的 URL。必须采用 URL 格式。</td></tr></tbody></table></details> |

你可以按如下方式设置它们：

```python
from fastapi import FastAPI

description = """
ChimichangApp API helps you do awesome stuff. 🚀

### Items

You can **read items**.

### Users

You will be able to:

* **Create users** (_not implemented_).
* **Read users** (_not implemented_).
"""

app = FastAPI(
    title="ChimichangApp",
    description=description,
    summary="Deadpool's favorite app. Nuff said.",
    version="0.0.1",
    terms_of_service="http://example.com/terms/",
    contact={
        "name": "Deadpoolio the Amazing",
        "url": "http://x-force.example.com/contact/",
        "email": "dp@x-force.example.com",
    },
    license_info={
        "name": "Apache 2.0",
        "url": "https://www.apache.org/licenses/LICENSE-2.0.html",
    },
)

@app.get("/items/")
async def read_items():
    return [{"name": "Katana"}]
```

> **提示：提示**
>
>
> 你可以在 `description` 字段中编写 Markdown，它会在输出中渲染。
>

通过这样设置，自动 API 文档看起来会像：

![官方示意图](../assets/46-metadata-official-image01.png)

### 许可证标识符 { #license-identifier }

自 OpenAPI 3.1.0 和 FastAPI 0.99.0 起，你还可以在 `license_info` 中使用 `identifier` 而不是 `url`。

例如：

```python
from fastapi import FastAPI

description = """
ChimichangApp API helps you do awesome stuff. 🚀

### Items

You can **read items**.

### Users

You will be able to:

* **Create users** (_not implemented_).
* **Read users** (_not implemented_).
"""

app = FastAPI(
    title="ChimichangApp",
    description=description,
    summary="Deadpool's favorite app. Nuff said.",
    version="0.0.1",
    terms_of_service="http://example.com/terms/",
    contact={
        "name": "Deadpoolio the Amazing",
        "url": "http://x-force.example.com/contact/",
        "email": "dp@x-force.example.com",
    },
    license_info={
        "name": "Apache 2.0",
        "identifier": "Apache-2.0",
    },
)

@app.get("/items/")
async def read_items():
    return [{"name": "Katana"}]
```

### 标签元数据 { #metadata-for-tags }

你也可以通过参数 `openapi_tags` 为用于分组路径操作的不同标签添加额外的元数据。

它接收一个列表，列表中每个标签对应一个字典。

每个字典可以包含：

* `name`（**必填**）：一个 `str`，与在你的*路径操作*和 `APIRouter` 的 `tags` 参数中使用的标签名相同。
* `description`：一个 `str`，该标签的简短描述。可以使用 Markdown，并会显示在文档 UI 中。
* `externalDocs`：一个 `dict`，描述外部文档，包含：
    * `description`：一个 `str`，该外部文档的简短描述。
    * `url`（**必填**）：一个 `str`，该外部文档的 URL。

#### 创建标签元数据 { #create-metadata-for-tags }

让我们在带有标签的示例中为 `users` 和 `items` 试一下。

创建标签元数据并把它传递给 `openapi_tags` 参数：

```python
from fastapi import FastAPI

tags_metadata = [
    {
        "name": "users",
        "description": "Operations with users. The **login** logic is also here.",
    },
    {
        "name": "items",
        "description": "Manage items. So _fancy_ they have their own docs.",
        "externalDocs": {
            "description": "Items external docs",
            "url": "https://fastapi.tiangolo.com/",
        },
    },
]

app = FastAPI(openapi_tags=tags_metadata)

@app.get("/users/", tags=["users"])
async def get_users():
    return [{"name": "Harry"}, {"name": "Ron"}]

@app.get("/items/", tags=["items"])
async def get_items():
    return [{"name": "wand"}, {"name": "flying broom"}]
```

注意你可以在描述内使用 Markdown，例如「login」会显示为粗体（**login**）以及「fancy」会显示为斜体（_fancy_）。

> **提示：提示**
>
>
> 不必为你使用的所有标签都添加元数据。
>

#### 使用你的标签 { #use-your-tags }

将 `tags` 参数和*路径操作*（以及 `APIRouter`）一起使用，将其分配给不同的标签：

```python
from fastapi import FastAPI

tags_metadata = [
    {
        "name": "users",
        "description": "Operations with users. The **login** logic is also here.",
    },
    {
        "name": "items",
        "description": "Manage items. So _fancy_ they have their own docs.",
        "externalDocs": {
            "description": "Items external docs",
            "url": "https://fastapi.tiangolo.com/",
        },
    },
]

app = FastAPI(openapi_tags=tags_metadata)

@app.get("/users/", tags=["users"])
async def get_users():
    return [{"name": "Harry"}, {"name": "Ron"}]

@app.get("/items/", tags=["items"])
async def get_items():
    return [{"name": "wand"}, {"name": "flying broom"}]
```

> **注意：注意**
>
>
> 阅读更多关于标签的信息[路径操作配置](https://fastapi.tiangolo.com/zh/tutorial/path-operation-configuration/#tags)。
>

#### 查看文档 { #check-the-docs }

如果你现在查看文档，它们会显示所有附加的元数据：

![官方示意图](../assets/46-metadata-official-image02.png)

#### 标签顺序 { #order-of-tags }

每个标签元数据字典的顺序也定义了在文档用户界面显示的顺序。

例如按照字母顺序，即使 `users` 排在 `items` 之后，它也会显示在前面，因为我们将它的元数据添加为列表内的第一个字典。

### OpenAPI URL { #openapi-url }

默认情况下，OpenAPI 模式服务于 `/openapi.json`。

但是你可以通过参数 `openapi_url` 对其进行配置。

例如，将其设置为服务于 `/api/v1/openapi.json`：

```python
from fastapi import FastAPI

app = FastAPI(openapi_url="/api/v1/openapi.json")

@app.get("/items/")
async def read_items():
    return [{"name": "Foo"}]
```

如果你想完全禁用 OpenAPI 模式，可以将其设置为 `openapi_url=None`，这样也会禁用使用它的文档用户界面。

### 文档 URLs { #docs-urls }

你可以配置两个文档用户界面，包括：

* **Swagger UI**：服务于 `/docs`。
    * 可以使用参数 `docs_url` 设置它的 URL。
    * 可以通过设置 `docs_url=None` 禁用它。
* **ReDoc**：服务于 `/redoc`。
    * 可以使用参数 `redoc_url` 设置它的 URL。
    * 可以通过设置 `redoc_url=None` 禁用它。

例如，设置 Swagger UI 服务于 `/documentation` 并禁用 ReDoc：

```python
from fastapi import FastAPI

app = FastAPI(docs_url="/documentation", redoc_url=None)

@app.get("/items/")
async def read_items():
    return [{"name": "Foo"}]
```

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
app = FastAPI(<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">title=&quot;Mock Agent&quot;</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;description=&quot;Agent 对话与工具调用 API&quot;,<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">version=&quot;0.13.0&quot;</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">openapi_tags=</span>[{&quot;name&quot;: &quot;agent&quot;,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&quot;description&quot;: &quot;对话与工具调用&quot;}],<br>
)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">title</b>：官方：显示在文档页顶部，元数据只影响文档不影响行为</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">version</b>：API 版本写进 OpenAPI，客户端生成工具会读它</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">openapi_tags</b>：给 tags 分组写说明，文档页分组下有描述</span></div>
</div>
</div>

## 增补：一问一答

**问**：关文档要关哪三个参数？

<details><summary>看答案</summary>
docs_url、redoc_url、openapi_url 全设 None。
</details>

**问**：函数 docstring 在文档里起什么作用？

<details><summary>看答案</summary>
自动成为该接口的 description。
</details>

**问**：version 与 URL 里的 v1 关系？

<details><summary>看答案</summary>
不同概念但应可对应，发版同步更新。
</details>

## 增补：项目对照（agent-starter）

agent-starter 元数据落地方案：title=「Agent Starter API」，description 写三件事——认证流程（/token + Bearer）、
流式事件格式（type 字段约定）、错误响应格式（detail 字段）。openapi_tags 按 auth/agent/conversations/system 四组写说明。本地开发开文档，部署到公网时用环境变量控制是否关闭三件套。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**元数据写在 FastAPI() 构造里，文档自动专业**。三地址 /docs、/redoc、/openapi.json，生产可关。

## 本章自检

- [ ] 会配 FastAPI 构造参数（title/description/version）
- [ ] 知道 /docs、/redoc、/openapi.json 三个地址
- [ ] 会用 openapi_tags 给分组写说明
