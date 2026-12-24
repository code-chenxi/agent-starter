# 静态文件：挂载图片、CSS 与上传目录

清单：[阶段1 48-static-files](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/static-files/

## 本节目标

- 会用 StaticFiles 挂载静态目录
- 知道 html 模式与 url_for 生成地址
- 能说清静态文件的安全边界

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **app.mount 挂载**：`app.mount("/static", StaticFiles(directory="static"), name="static")`，`/static/logo.png` 对应 `static/logo.png`。
- **name 给 url_for 用**：命名后模板/代码里 `request.url_for("static", path="logo.png")` 生成 URL，前缀改了不用全局替换。
- **html=True 找 index**：挂载时 `html=True`，访问目录路径返回其中的 `index.html`，适合挂纯静态小站。
- **目录必须存在**：默认启动时检查目录，缺失直接报错；`check_dir=False` 可推迟，但请求时缺失会 500，慎用。
- **挂载顺序有讲究**：mount 匹配前缀下全部路径，放在 API 路由之后注册，避免把本该走路由的路径吞掉。
- **别挂敏感目录**：挂载目录里的一切都可被直接访问，`.env`、数据库文件、源码绝不能放进去；上传目录也要防脚本文件被当静态资源下载。
- **缓存靠文件名哈希**：静态资源长缓存的前提是文件名带内容哈希（如 app.a1b2.js），改内容换文件名；同名文件更新会被浏览器缓存挡住。

</details>

## 最小示例

```python
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/logo-url")
async def logo_url(request: Request):
    return {"url": str(request.url_for("static", path="logo.png"))}
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">app.mount(&quot;/static&quot;,</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">StaticFiles(directory=&quot;static&quot;)</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;name=&quot;static&quot;)<br>
<br>
@app.get(&quot;/page&quot;)<br>
async def page(request: Request):<br>
&nbsp;&nbsp;&nbsp;&nbsp;css = <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">request.url_for(&quot;static&quot;, path=&quot;style.css&quot;)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;css&quot;: str(css)}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">mount 挂载</b>：官方：把子应用挂到路径下，/static/* 都由它处理</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">StaticFiles</b>：目录里的文件按路径直出，图片/CSS/上传文件都行</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">url_for</b>：按挂载名生成地址，不硬编码路径</span></div>
</div>
</div>

## 增补：一问一答（自测题）

1. StaticFiles 与 app.frontend() 怎么选？
   <details><summary>看答案</summary>
   构建产物用 frontend()，通用文件目录用 StaticFiles。
   </details>
2. name 参数的作用？
   <details><summary>看答案</summary>
   给挂载命名，供 url_for 按名生成 URL。
   </details>
3. 为什么挂载目录不能放 .env？
   <details><summary>看答案</summary>
   目录内文件可被直接访问，等于公开密钥。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**StaticFiles 挂目录直出文件，mount 是子应用挂载**。上传目录对外前想清安全边界，别挂敏感文件。
