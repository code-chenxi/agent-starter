# 模板引擎

清单：[阶段2 19-templates](../../fastapi-prerequisites.md#阶段-2高级用户指南)

官方链接：https://fastapi.tiangolo.com/zh/advanced/templates/（MIT 许可）

## 本节目标

- 能用 Jinja2Templates 加 TemplateResponse 渲染模板
- 知道路径操作要声明 Request 参数并传 context 字典
- 能在模板里用 url_for 生成链接、加 .path 只取路径
- 能挂载 StaticFiles 并在模板里引用静态文件
- 知道 response_class=HTMLResponse 让文档知道返 HTML
