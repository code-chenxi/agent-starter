# 如何操作 - 诀窍

这一节对应 FastAPI 官方文档的 How-To Recipes，排在部署（阶段 3）之后、配套知识（阶段 4）之前。它不是一条必须从头读到尾的主线，而是七个「遇到具体问题时再翻」的专题：模型迁移、GraphQL、自定义路由类，以及四篇围绕 OpenAPI 与文档 UI 的定制技巧。

学习顺序按清单编号推进，勾选只在总清单 `../../fastapi-prerequisites.md` 打勾。每篇一份学习文档，示例代码在仓库根 `examples/howto/` 同编号对应，纯标准库模拟，可直接运行。

查证以 FastAPI 官方网页 https://fastapi.tiangolo.com 为准，每篇注明对应官方链接（MIT 许可），正文照抄官方中文版原文（MIT 许可），只套本仓库渲染风格。

- [00-index 通用总览](00-index.md)
- [01-pydantic-v2-migration 从 Pydantic v1 迁移到 Pydantic v2](01-pydantic-v2-migration.md)
- [02-graphql GraphQL](02-graphql.md)
- [03-custom-request-and-route 自定义 Request 和 APIRoute 类](03-custom-request-and-route.md)
- [04-conditional-openapi 按条件配置 OpenAPI](04-conditional-openapi.md)
- [05-extending-openapi 扩展 OpenAPI](05-extending-openapi.md)
- [06-separate-openapi-schemas 输入输出分别生成 Schema](06-separate-openapi-schemas.md)
- [07-custom-docs-ui-assets 自托管自定义文档 UI 静态资源](07-custom-docs-ui-assets.md)

## 学法建议

先读 00 总览建立地图；01 只在接手老项目时精读；02 先想清楚要不要 GraphQL 再动手；03 是理解框架内部机制的好材料；04–07 是一组，建议连着读，读完能独立掌控 `/docs` 的开关、外观与离线可用性。
