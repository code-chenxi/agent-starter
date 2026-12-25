# 直接使用 Request 对象

清单：[阶段2 14-using-request-directly](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/using-request-directly/（MIT 许可）

## 本节目标

- 能声明 Request 参数直接访问请求对象
- 能用 request.client.host 取客户端地址
- 知道直接从 Request 取的数据不经验证、转换与文档化
- 知道其余正常声明的参数仍可验证转换并进文档
