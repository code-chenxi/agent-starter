# 元数据与文档地址：把 API 文档做专业（清单 阶段1 46-metadata）

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/metadata/ 。配套示例：`examples/stage1/46_metadata.py`，提炼版见 `../提炼版/46-metadata.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

`FastAPI(...)` 的参数决定 OpenAPI 文档的门面：标题、描述、版本、联系方式，以及 `/docs`、`/redoc`、`/openapi.json` 三个地址的开关。
文档是给调用方看的合同，元数据写全能省大量沟通；生产环境则要考虑是否关掉文档入口。

## 代码骨架（与配套示例对应）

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

## FastAPI 构造参数一览

常用参数：`title`、`summary`、`description`、`version`、`terms_of_service`、`contact`（name/url/email）、`license_info`（name/url）、`openapi_tags`。它们全部进入 OpenAPI 的 `info` 段。description 支持 Markdown，可以写标题、列表、代码块，把认证、分页、错误格式等全局约定写在一处。

## 三个文档地址

- `/docs`：Swagger UI，可在线试调，开发期主力。
- `/redoc`：ReDoc，只读排版，长文档阅读体验好。
- `/openapi.json`：机器可读的完整描述，代码生成与工具导入用。

三者都可改路径或设 None 关闭。注意只关 `/docs` 不关 `openapi_url` 等于没关——结构照样能从 JSON 拿到。生产是否关闭看场景：内部服务加了认证可保留，对公网的服务通常关闭或加访问控制。

## openapi_tags：分组说明

```python
tags_metadata = [
    {"name": "agent", "description": "对话与工具调用",
     "externalDocs": {"description": "事件格式约定", "url": "https://example.com/docs"}},
    {"name": "system", "description": "健康检查"},
]
app = FastAPI(openapi_tags=tags_metadata)
```

路由的 `tags=["agent"]` 与这里的 name 对应。42 节拆 router 时 tags 写在 router 上，元数据说明集中在组装层定义，分工清晰。

## 路由级文档字段

路由装饰器可加 `summary`（短标题）、`description`（长说明，也可用函数 docstring 代替）、`response_description`（响应说明）、`deprecated=True`。函数 docstring 会自动成为 description——写好 docstring 等于写好文档，这是 FastAPI 的便利之一。summary 缺省时由函数名生成，正式接口建议手写。

## 版本管理与元数据

`version` 是 API 文档版本，与代码版本、URL 版本（/api/v1）是不同概念，但应保持可对应：发版时同步 bump。调用方报 bug 时先问 version，能快速定位其对接的是哪一版合同。配合 42 节的 prefix 叠加，新旧版本可并存过渡，旧版路由标 deprecated 并在 description 写下线时间。

## 示例验证点

配套示例验证：`/openapi.json` 的 info 含标题、版本、联系人；tags 分组说明存在；废弃接口在 OpenAPI 中带 `deprecated: true`；另一个关闭文档的 app 访问 `/docs` 与 `/openapi.json` 均 404。

## 常见坑

- 只关 docs_url 不关 openapi_url，接口结构仍可从 JSON 获取。
- description 里写真实密钥、内网地址等敏感信息，文档页全公开。
- version 从不更新，调用方无从判断对接版本。
- tags 名字与 openapi_tags 的 name 对不上，分组说明不生效。

## 落到 agent-starter

agent-starter 元数据落地方案：title=「Agent Starter API」，description 写三件事——认证流程（/token + Bearer）、
流式事件格式（type 字段约定）、错误响应格式（detail 字段）。openapi_tags 按 auth/agent/conversations/system 四组写说明。本地开发开文档，部署到公网时用环境变量控制是否关闭三件套。

## 本章自检

1. 关文档要关哪三个参数？
2. 函数 docstring 在文档里起什么作用？
3. version 与 URL 里的 v1 关系？

<details><summary>答案</summary>

1. docs_url、redoc_url、openapi_url 全设 None。
2. 自动成为该接口的 description。
3. 不同概念但应可对应，发版同步更新。

</details>
