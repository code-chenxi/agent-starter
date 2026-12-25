# 子应用挂载

清单：[阶段2 17-sub-applications](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/sub-applications/（MIT 许可）

## 本节目标

- 能用 app.mount 挂载独立子应用
- 能分别访问主应用与子应用各自的文档
- 知道子应用有独立的 OpenAPI 与文档 UI
- 知道挂载靠 root_path 处理路径前缀且可嵌套挂载
