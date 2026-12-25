# 模板引擎

清单：[阶段2 19-templates](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/templates/（MIT 许可）

## 本节目标

- 能渲染带变量与循环的模板
- 知道自动转义与 |safe 风险
- 会用 extends 继承骨架

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **Jinja2Templates(directory=...)**：模板放独立目录，TemplateResponse(request, 'x.html', {...}) 渲染
- **request 必须传**：新版 TemplateResponse 第一参是 request，url_for 等才能工作
- **自动转义防 XSS**：Jinja2 默认转义变量，|safe 要慎用
- **静态文件配套**：CSS/JS 用 StaticFiles 挂载，模板里 url_for('static', path=...) 引用
- **适合场景有限**：管理后台、通知邮件、状态页；复杂交互仍是前端框架的活
- **模板也是代码**：逻辑别堆模板里，数据在接口层算好再传

</details>

## 最小示例

```python
templates = Jinja2Templates(directory='templates')

@app.get('/items/{id}', response_class=HTMLResponse)
def page(request: Request, id: int):
    return templates.TemplateResponse(request, 'item.html', {'id': id})
```

完整可运行示例：`examples/stage2/19_templates.py`

## 项目对照（agent-starter）

对照 agent-starter：给评估结果做个简单 HTML 报告页、或服务状态页，用模板最省事；正式聊天界面仍走前端。示例用临时目录建模板，不依赖仓库文件。

## 一问一答（自测题）

**问**：TemplateResponse 第一参是什么？

<details><summary>看答案</summary>
request。
</details>

**问**：默认转义防什么？

<details><summary>看答案</summary>
XSS。
</details>

**问**：模板适合什么页面？

<details><summary>看答案</summary>
管理页/报告/邮件等简单服务端页面。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

服务端渲染 HTML 用 Jinja2Templates：接口准备数据、模板负责长相，适合管理页、邮件、简单站点，不替代前端框架。

- TemplateResponse 忘传 request
- 用户输入 |safe 输出，XSS
