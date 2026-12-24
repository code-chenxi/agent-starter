# 静态文件：挂载图片、CSS 与上传目录

清单：[阶段1 48-static-files](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/static-files/

`StaticFiles` 把一个目录挂到某个 URL 前缀下，目录里的文件按相对路径直接访问。图片、CSS、JS、用户上传文件都走它。
和 47 节 frontend() 的区别：StaticFiles 是通用挂载，没有 SPA fallback 等前端框架约定。

## 本节目标

- 会用 StaticFiles 挂载静态目录
- 知道 html 模式与 url_for 生成地址
- 能说清静态文件的安全边界

## 核心要点速览

- **app.mount 挂载**：`app.mount("/static", StaticFiles(directory="static"), name="static")`，`/static/logo.png` 对应 `static/logo.png`。
- **name 给 url_for 用**：命名后模板/代码里 `request.url_for("static", path="logo.png")` 生成 URL，前缀改了不用全局替换。
- **html=True 找 index**：挂载时 `html=True`，访问目录路径返回其中的 `index.html`，适合挂纯静态小站。
- **目录必须存在**：默认启动时检查目录，缺失直接报错；`check_dir=False` 可推迟，但请求时缺失会 500，慎用。
- **挂载顺序有讲究**：mount 匹配前缀下全部路径，放在 API 路由之后注册，避免把本该走路由的路径吞掉。
- **别挂敏感目录**：挂载目录里的一切都可被直接访问，`.env`、数据库文件、源码绝不能放进去；上传目录也要防脚本文件被当静态资源下载。
- **缓存靠文件名哈希**：静态资源长缓存的前提是文件名带内容哈希（如 app.a1b2.js），改内容换文件名；同名文件更新会被浏览器缓存挡住。

## 1. 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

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

**问**：mount 为什么要放在 API 路由之后？

<details><summary>看答案</summary>
前缀匹配覆盖面大，先注册会抢走本该走路由的路径。
</details>

## 2. 挂载的本质：子应用

`app.mount` 把一个 ASGI 子应用挂到路径前缀下，StaticFiles 就是这样的子应用：收到 `/static/a/b.png`，剥掉前缀去目录里找 `a/b.png`。理解这点就明白顺序问题：mount 按注册顺序匹配，前缀覆盖面大，放在 API 路由之后才不会抢路径。47 节 frontend() 内部也是类似机制，只是额外做了 API 优先与 fallback 语义。

**问**：html=True 适合什么？

<details><summary>看答案</summary>
挂纯静态站，目录路径返回 index.html。
</details>

## 3. html 模式与目录索引

`StaticFiles(directory="site", html=True)` 时，访问 `/` 返回 `site/index.html`，访问子目录返回其 index.html，找不到返回 404（或目录下的 404.html）。适合挂文档站、纯静态页。普通资源目录不要开 html，避免目录结构被当页面暴露。

**问**：上传文件直链的风险举一例？

<details><summary>看答案</summary>
HTML/SVG 存储型 XSS，或敏感文件被猜名下载。
</details>

## 4. url_for 生成地址

```python
@app.get("/page")
async def page(request: Request):
    css = request.url_for("static", path="style.css")
```

硬编码 `/static/style.css` 在改前缀、加反向代理子路径时全要改；url_for 按挂载名生成，自动带上正确前缀。模板（Jinja2，进阶 19 节）里同样用 `url_for('static', path=...)`。

## 5. 安全边界

StaticFiles 会做路径规范化，`../` 穿越到挂载目录外会被拒绝。但防不住你自己把敏感文件放进目录。上传场景的清单：校验扩展名与内容类型、限制大小、文件名用随机 ID 而非用户原名、上传目录与代码/配置目录分离、必要时下载走鉴权接口而非直链。用户上传的 HTML/SVG 直链打开可能执行脚本（存储型 XSS），要设 Content-Disposition 或独立域名隔离。

## 6. 缓存与性能

静态文件由 Starlette 直接发送，带 ETag/Last-Modified，浏览器可协商缓存。生产大流量时通常让 Nginx/CDN serve 静态文件，FastAPI 只管 API；小项目一个进程全包足够。文件名带哈希 + 长缓存头是前端构建工具的默认产出，配合 47 节使用。

## 7. 示例验证点

配套示例用临时目录造 static 目录，验证：文件按路径可访问且内容正确、子目录文件可访问、不存在文件 404、html=True 时根路径返回 index.html、url_for 生成的地址能真正访问。

## 8. 大文件与下载场景

StaticFiles 支持 Range 请求，浏览器播视频、断点续传能用。但大文件下载会占着应用进程的连接与带宽，量大时应把文件放对象存储（S3/OSS）用预签名 URL 直链，FastAPI 只负责签发地址与鉴权。判断标准：文件只是偶尔下载的小附件，挂载足够；成为主要流量，就迁出去。下载时想强制保存而非预览，用独立接口返回 FileResponse 并设文件名，或在代理层加 Content-Disposition 头。

## 9. 常见坑

- mount 放在 API 路由前且前缀过宽，接口路径被静态挂载吞掉 404。
- 把上传目录与项目根混放，`.env`、数据库文件被直链下载。
- 用户原名存上传文件，路径穿越与重名覆盖风险。
- 静态文件同名更新后浏览器仍用缓存，以为部署没生效。

## 10. 落到 agent-starter

agent-starter 静态文件规划：前端构建产物走 47 节 frontend()；用户上传附件单独目录挂 `/files` 并做类型/大小校验与随机命名；
生成的图表图片等产物放独立输出目录挂载只读。三个目录互不混放，挂载前逐个确认里面没有不该公开的文件。
上传接口的校验清单：扩展名白名单、大小上限、随机文件名、存入后记录元数据到数据库（41 节）。
下载走挂载直链还是鉴权接口，取决于文件是否公开：公开附件直链省事，
私有文件必须走带 current_user 依赖的下载接口，校验归属后再 FileResponse 返回。
这条界线在设计上传功能时先定好，后补鉴权往往要改前端全部链接。
定期清理无主文件：数据库记录与磁盘文件对账，删掉过期且无引用的，
避免上传目录只涨不消。清理任务可放后台任务（45 节）低频执行，
但删除前先记录清单，误删能追溯。
清理结果写日志，异常时能定位是哪一轮删的。

## 总结

一句话：**StaticFiles 挂目录直出文件，mount 是子应用挂载**。上传目录对外前想清安全边界，别挂敏感文件。

## 本章自检

- [ ] 会用 StaticFiles 挂载静态目录
- [ ] 知道 html 模式与 url_for 生成地址
- [ ] 能说清静态文件的安全边界
