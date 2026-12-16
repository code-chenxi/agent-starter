# FastAPI 官方教程练习截图

第 1 周前置学习记录：按 FastAPI 官方教程完成 First Steps 与 Path Parameters 两节练习的实操截图。

## First Steps：第一个接口与自动文档

启动开发服务器，自动发现入口 `main:app`：

![启动开发服务器](../images/guides-02-firststeps-01-启动开发服务器.png)

访问根路径，返回 JSON：

![根路径 JSON 响应](../images/guides-02-firststeps-02-根路径JSON响应.png)

Swagger UI 交互式文档（`/docs`）：

![Swagger UI 文档页](../images/guides-02-firststeps-03-SwaggerUI文档页.png)

![Swagger 接口详情](../images/guides-02-firststeps-04-Swagger接口详情.png)

ReDoc 文档（`/redoc`）：

![ReDoc 文档页](../images/guides-02-firststeps-05-ReDoc文档页.png)

OpenAPI 规范原文（`/openapi.json`），文档页由它生成：

![OpenAPI 规范 JSON](../images/guides-02-firststeps-06-OpenAPI规范JSON.png)

## Path Parameters：路径参数

路径参数在 Swagger UI 中的呈现，含类型与 422 校验错误说明：

![Swagger UI 路径参数](../images/guides-03-pathparams-01-SwaggerUI路径参数.png)

![ReDoc 路径参数](../images/guides-03-pathparams-02-ReDoc路径参数.png)

枚举类型路径参数在文档页中以下拉框呈现：

![枚举参数下拉选择](../images/guides-03-pathparams-03-枚举参数下拉选择.png)
