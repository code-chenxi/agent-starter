# 元数据与文档地址：把 API 文档做专业

清单：[阶段1 46-metadata](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/metadata/

`FastAPI(...)` 的参数决定 OpenAPI 文档的门面：标题、描述、版本、联系方式，以及 `/docs`、`/redoc`、`/openapi.json` 三个地址的开关。
文档是给调用方看的合同，元数据写全能省大量沟通；生产环境则要考虑是否关掉文档入口。

## 本节目标

- 会配 FastAPI 构造参数（title/description/version）
- 知道 /docs、/redoc、/openapi.json 三个地址
- 会用 openapi_tags 给分组写说明

## 核心要点速览

- **title/version 必写**：`FastAPI(title="Agent API", version="0.1.0")`，显示在文档页顶部并写入 OpenAPI 的 info 段。
- **description 支持 Markdown**：长描述用 Markdown 写清认证方式、限流、错误码约定，文档页直接渲染。
- **summary 一句话定位**：`summary` 是短句版介绍，与长 description 并存，工具生成客户端时也会用到。
- **openapi_tags 给分组加说明**：定义每个 tag 的描述甚至外部文档链接，`/docs` 里分组标题下显示说明，不只是光秃秃的分组名。
- **contact/license/terms**：联系人、许可证、服务条款写进元数据，对外发布的 API 显得正规，内部项目也可省略。
- **文档地址可改可关**：`docs_url="/api-docs"` 改路径；`docs_url=None, redoc_url=None, openapi_url=None` 全关，生产环境防接口结构裸奔。
- **路由级 summary/description**：每个路由可写 `summary`、`description`、`deprecated=True`，文档里逐接口说明，废弃接口有醒目标记。
- **openapi.json 是机器合同**：前端代码生成、接口测试、网关导入都吃这份 JSON；元数据质量直接影响生成物质量。

## 1. 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

```python
from fastapi import FastAPI

tags_metadata = [
    {"name": "agent", "description": "对话与工具调用"},
    {"name": "system", "description": "健康检查等系统接口"},
]

app = FastAPI(
    title="Agent Starter API",
    summary="Mock Agent 演示服务",
    description="## 说明\n- 先调 /token 登录\n- 请求头带 Bearer token",
    version="0.1.0",
    openapi_tags=tags_metadata,
    contact={"name": "维护者", "email": "dev@example.com"},
)

@app.get("/health", tags=["system"], summary="健康检查")
async def health():
    return {"status": "ok"}
```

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

![FastAPI 官方文档示意图](../assets/46-metadata-image01.png)

![FastAPI 官方文档示意图](../assets/46-metadata-image02.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/metadata/)（MIT 许可）</small>

**问**：关文档要关哪三个参数？

<details><summary>看答案</summary>
docs_url、redoc_url、openapi_url 全设 None。
</details>

## 2. FastAPI 构造参数一览

常用参数：`title`、`summary`、`description`、`version`、`terms_of_service`、`contact`（name/url/email）、`license_info`（name/url）、`openapi_tags`。它们全部进入 OpenAPI 的 `info` 段。description 支持 Markdown，可以写标题、列表、代码块，把认证、分页、错误格式等全局约定写在一处。

**问**：函数 docstring 在文档里起什么作用？

<details><summary>看答案</summary>
自动成为该接口的 description。
</details>

## 3. 三个文档地址

- `/docs`：Swagger UI，可在线试调，开发期主力。
- `/redoc`：ReDoc，只读排版，长文档阅读体验好。
- `/openapi.json`：机器可读的完整描述，代码生成与工具导入用。

三者都可改路径或设 None 关闭。注意只关 `/docs` 不关 `openapi_url` 等于没关——结构照样能从 JSON 拿到。生产是否关闭看场景：内部服务加了认证可保留，对公网的服务通常关闭或加访问控制。

**问**：version 与 URL 里的 v1 关系？

<details><summary>看答案</summary>
不同概念但应可对应，发版同步更新。
</details>

## 4. openapi_tags：分组说明

```python
tags_metadata = [
    {"name": "agent", "description": "对话与工具调用",
     "externalDocs": {"description": "事件格式约定", "url": "https://example.com/docs"}},
    {"name": "system", "description": "健康检查"},
]
app = FastAPI(openapi_tags=tags_metadata)
```

路由的 `tags=["agent"]` 与这里的 name 对应。42 节拆 router 时 tags 写在 router 上，元数据说明集中在组装层定义，分工清晰。

## 5. 路由级文档字段

路由装饰器可加 `summary`（短标题）、`description`（长说明，也可用函数 docstring 代替）、`response_description`（响应说明）、`deprecated=True`。函数 docstring 会自动成为 description——写好 docstring 等于写好文档，这是 FastAPI 的便利之一。summary 缺省时由函数名生成，正式接口建议手写。

## 6. 版本管理与元数据

`version` 是 API 文档版本，与代码版本、URL 版本（/api/v1）是不同概念，但应保持可对应：发版时同步 bump。调用方报 bug 时先问 version，能快速定位其对接的是哪一版合同。配合 42 节的 prefix 叠加，新旧版本可并存过渡，旧版路由标 deprecated 并在 description 写下线时间。

## 7. 示例验证点

配套示例验证：`/openapi.json` 的 info 含标题、版本、联系人；tags 分组说明存在；废弃接口在 OpenAPI 中带 `deprecated: true`；另一个关闭文档的 app 访问 `/docs` 与 `/openapi.json` 均 404。

## 8. 常见坑

- 只关 docs_url 不关 openapi_url，接口结构仍可从 JSON 获取。
- description 里写真实密钥、内网地址等敏感信息，文档页全公开。
- version 从不更新，调用方无从判断对接版本。
- tags 名字与 openapi_tags 的 name 对不上，分组说明不生效。

## 9. 落到 agent-starter

agent-starter 元数据落地方案：title=「Agent Starter API」，description 写三件事——认证流程（/token + Bearer）、
流式事件格式（type 字段约定）、错误响应格式（detail 字段）。openapi_tags 按 auth/agent/conversations/system 四组写说明。本地开发开文档，部署到公网时用环境变量控制是否关闭三件套。

## 总结

一句话：**元数据写在 FastAPI() 构造里，文档自动专业**。三地址 /docs、/redoc、/openapi.json，生产可关。

## 本章自检

- [ ] 会配 FastAPI 构造参数（title/description/version）
- [ ] 知道 /docs、/redoc、/openapi.json 三个地址
- [ ] 会用 openapi_tags 给分组写说明
