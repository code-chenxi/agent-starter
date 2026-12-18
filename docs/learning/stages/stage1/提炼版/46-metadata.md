# 元数据与文档地址：把 API 文档做专业（清单 阶段1 46-metadata）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/metadata/ 。配套示例：`examples/stage1/46_metadata.py`，详细版见 `../详细版/46-metadata.md`。

## 一句话理解

`FastAPI(...)` 的参数决定 OpenAPI 文档的门面：标题、描述、版本、联系方式，以及 `/docs`、`/redoc`、`/openapi.json` 三个地址的开关。
文档是给调用方看的合同，元数据写全能省大量沟通；生产环境则要考虑是否关掉文档入口。

## 核心要点

- **title/version 必写**：`FastAPI(title="Agent API", version="0.1.0")`，显示在文档页顶部并写入 OpenAPI 的 info 段。
- **description 支持 Markdown**：长描述用 Markdown 写清认证方式、限流、错误码约定，文档页直接渲染。
- **summary 一句话定位**：`summary` 是短句版介绍，与长 description 并存，工具生成客户端时也会用到。
- **openapi_tags 给分组加说明**：定义每个 tag 的描述甚至外部文档链接，`/docs` 里分组标题下显示说明，不只是光秃秃的分组名。
- **contact/license/terms**：联系人、许可证、服务条款写进元数据，对外发布的 API 显得正规，内部项目也可省略。
- **文档地址可改可关**：`docs_url="/api-docs"` 改路径；`docs_url=None, redoc_url=None, openapi_url=None` 全关，生产环境防接口结构裸奔。
- **路由级 summary/description**：每个路由可写 `summary`、`description`、`deprecated=True`，文档里逐接口说明，废弃接口有醒目标记。
- **openapi.json 是机器合同**：前端代码生成、接口测试、网关导入都吃这份 JSON；元数据质量直接影响生成物质量。

## 最小例子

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

## 和 agent-starter 的关系

agent-starter 的文档门面：标题写清是 Agent 服务，description 里写认证流程（38 节）和流式接口（43 节）的事件格式约定。
这些约定散落在聊天记录里迟早丢，写进元数据随代码走，打开 `/docs` 一目了然。

## 自测题

1. 生产环境为什么常关 docs？
2. openapi_tags 比光写 tags 多什么？
3. deprecated=True 的效果？

<details><summary>答案</summary>

1. 避免接口结构与参数细节对公网裸奔，减少攻击面。
2. 给每个分组加描述和外部链接，文档可读性更好。
3. 文档中标记接口已废弃，提醒调用方迁移。

</details>
