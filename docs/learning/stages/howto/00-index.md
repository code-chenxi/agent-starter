# 通用 - 如何操作 - 诀窍

清单：[如何操作 00-index](../../fastapi-prerequisites.md#如何操作---诀窍)

官方链接：https://fastapi.tiangolo.com/zh/how-to/general/（MIT 许可）

## 本节目标

- 能说清「诀窍」一节在官方文档中的定位：不是教程主线，而是按需查阅的专题集合；
- 能把七个主题归成三组，并知道每个主题解决什么问题、什么时候才需要；
- 知道读这一节的前置条件：阶段 1、2 的路由、依赖、响应模型已经熟悉。

这里是一些指向文档中其他部分的链接，用于解答一般性或常见问题。

## 数据过滤 - 安全性 { #data-filtering-security }

为确保不返回超过需要的数据，请阅读 [教程 - 响应模型 - 返回类型](https://fastapi.tiangolo.com/zh/tutorial/response-model/) 文档。

## 优化响应性能 - 响应模型 - 返回类型 { #optimize-response-performance-response-model-return-type }

在返回 JSON 数据时优化性能，请使用返回类型或响应模型，这样 Pydantic 会在 Rust 侧处理到 JSON 的序列化，而无需经过 Python。更多内容请阅读 [教程 - 响应模型 - 返回类型](https://fastapi.tiangolo.com/zh/tutorial/response-model/) 文档。

在文档界面中添加**路径操作**的标签和进行分组，请阅读 [教程 - 路径操作配置 - Tags](https://fastapi.tiangolo.com/zh/tutorial/path-operation-configuration/#tags) 文档。

## 文档的概要和描述 - OpenAPI { #docs-summary-and-description-openapi }

在文档界面中添加**路径操作**的概要和描述，请阅读 [教程 - 路径操作配置 - Summary 和 Description](https://fastapi.tiangolo.com/zh/tutorial/path-operation-configuration/#summary-and-description) 文档。

## 文档的响应描述 - OpenAPI { #docs-response-description-openapi }

在文档界面中定义并显示响应描述，请阅读 [教程 - 路径操作配置 - 响应描述](https://fastapi.tiangolo.com/zh/tutorial/path-operation-configuration/#response-description) 文档。

## 文档弃用**路径操作** - OpenAPI { #docs-deprecate-path-operation-openapi }

在文档界面中显示弃用的**路径操作**，请阅读 [教程 - 路径操作配置 - 弃用](https://fastapi.tiangolo.com/zh/tutorial/path-operation-configuration/#deprecate-a-path-operation) 文档。

## 将任何数据转换为 JSON 兼容格式 { #convert-any-data-to-json-compatible-format }

要将任何数据转换为 JSON 兼容格式，请阅读 [教程 - JSON 兼容编码器](https://fastapi.tiangolo.com/zh/tutorial/encoder/) 文档。

要添加 OpenAPI 的元数据，包括许可证、版本、联系方式等，请阅读 [教程 - 元数据和文档 URL](https://fastapi.tiangolo.com/zh/tutorial/metadata/) 文档。

## OpenAPI 自定义 URL { #openapi-custom-url }

要自定义 OpenAPI 的 URL（或删除它），请阅读 [教程 - 元数据和文档 URL](https://fastapi.tiangolo.com/zh/tutorial/metadata/#openapi-url) 文档。

## OpenAPI 文档 URL { #openapi-docs-url }

要更改自动生成的文档用户界面所使用的 URL，请阅读 [教程 - 元数据和文档 URL](https://fastapi.tiangolo.com/zh/tutorial/metadata/#docs-urls)。
