# FastAPI 特性

清单：[教程-用户指南 00-features](../../fastapi-prerequisites.md#教程-用户指南)

官方链接：https://fastapi.tiangolo.com/zh/features/（MIT 许可）

## 本节目标

- 知道 FastAPI 的关键特性：快、高效编码、更少 bug、直观、易用、简短、健壮、标准化
- 知道它基于 OpenAPI 与 JSON Schema 开放标准，自动生成交互式文档
- 知道它只用现代 Python 类型提示声明，一次声明多处生效

FastAPI 是一个用于构建 API 的现代、快速（高性能）的 Web 框架，使用 Python 并基于标准的 Python 类型提示。

关键特性：

- **快速**：极高性能，可与 **NodeJS** 和 **Go** 并肩（归功于 Starlette 和 Pydantic）。最快的 Python 框架之一。
- **高效编码**：功能开发速度提升约 200% ～ 300%。*
- **更少 bug**：人为（开发者）错误减少约 40%。*
- **直观**：极佳的编辑器支持。处处皆可*自动补全*。更少的调试时间。
- **易用**：为易用和易学而设计。更少的文档阅读时间。
- **简短**：最小化代码重复。一次参数声明即可获得多种功能。更少的 bug。
- **健壮**：生产可用级代码。并带有自动生成的交互式文档。
- **标准化**：基于（并完全兼容）API 的开放标准：OpenAPI（以前称为 Swagger）和 JSON Schema。

* 基于某内部开发团队在构建生产应用时的测试估算。

## 基于开放标准

- **OpenAPI**：用于创建 API 的开放标准，包括路径操作、参数、请求体、安全等声明。
- **JSON Schema**：用于 JSON 数据的模式定义标准。
- **OAuth2**、**OpenID Connect** 等安全标准开箱可用。

基于这些标准，FastAPI 自动生成交互式 API 文档（Swagger UI 与 ReDoc），也能生成客户端代码。

## 自动文档

声明好路径操作后，`/docs` 就有可交互的 API 文档，`/redoc` 有另一套文档界面，`/openapi.json` 是机器可读的 OpenAPI 规范。

## 仅仅是现代 Python

它全部基于 Python 类型提示（由 Pydantic 提供支持）。一次声明，处处生效：编辑器补全、数据校验、自动文档、依赖注入都读同一份声明。

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/items/{item_id}")
async def read_item(item_id: int, q: str | None = None):
    return {"item_id": item_id, "q": q}
```

## 还有更多特性

Starlette 提供的 WebSocket、GraphQL、后台任务、启动/关闭事件、测试客户端、CORS、GZip、静态文件、会话与 Cookie 等特性，FastAPI 都可直接使用；Pydantic 提供的编辑器支持、数据校验与设置管理同样开箱可用。
