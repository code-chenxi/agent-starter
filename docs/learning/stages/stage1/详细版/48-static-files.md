# 静态文件：挂载图片、CSS 与上传目录（清单 阶段1 48-static-files）

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/static-files/ 。配套示例：`examples/stage1/48_static_files.py`，提炼版见 `../提炼版/48-static-files.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

`StaticFiles` 把一个目录挂到某个 URL 前缀下，目录里的文件按相对路径直接访问。图片、CSS、JS、用户上传文件都走它。
和 47 节 frontend() 的区别：StaticFiles 是通用挂载，没有 SPA fallback 等前端框架约定。

## 代码骨架（与配套示例对应）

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

## 挂载的本质：子应用

`app.mount` 把一个 ASGI 子应用挂到路径前缀下，StaticFiles 就是这样的子应用：收到 `/static/a/b.png`，剥掉前缀去目录里找 `a/b.png`。理解这点就明白顺序问题：mount 按注册顺序匹配，前缀覆盖面大，放在 API 路由之后才不会抢路径。47 节 frontend() 内部也是类似机制，只是额外做了 API 优先与 fallback 语义。

## html 模式与目录索引

`StaticFiles(directory="site", html=True)` 时，访问 `/` 返回 `site/index.html`，访问子目录返回其 index.html，找不到返回 404（或目录下的 404.html）。适合挂文档站、纯静态页。普通资源目录不要开 html，避免目录结构被当页面暴露。

## url_for 生成地址

```python
@app.get("/page")
async def page(request: Request):
    css = request.url_for("static", path="style.css")
```

硬编码 `/static/style.css` 在改前缀、加反向代理子路径时全要改；url_for 按挂载名生成，自动带上正确前缀。模板（Jinja2，进阶 19 节）里同样用 `url_for('static', path=...)`。

## 安全边界

StaticFiles 会做路径规范化，`../` 穿越到挂载目录外会被拒绝。但防不住你自己把敏感文件放进目录。上传场景的清单：校验扩展名与内容类型、限制大小、文件名用随机 ID 而非用户原名、上传目录与代码/配置目录分离、必要时下载走鉴权接口而非直链。用户上传的 HTML/SVG 直链打开可能执行脚本（存储型 XSS），要设 Content-Disposition 或独立域名隔离。

## 缓存与性能

静态文件由 Starlette 直接发送，带 ETag/Last-Modified，浏览器可协商缓存。生产大流量时通常让 Nginx/CDN serve 静态文件，FastAPI 只管 API；小项目一个进程全包足够。文件名带哈希 + 长缓存头是前端构建工具的默认产出，配合 47 节使用。

## 示例验证点

配套示例用临时目录造 static 目录，验证：文件按路径可访问且内容正确、子目录文件可访问、不存在文件 404、html=True 时根路径返回 index.html、url_for 生成的地址能真正访问。

## 大文件与下载场景

StaticFiles 支持 Range 请求，浏览器播视频、断点续传能用。但大文件下载会占着应用进程的连接与带宽，量大时应把文件放对象存储（S3/OSS）用预签名 URL 直链，FastAPI 只负责签发地址与鉴权。判断标准：文件只是偶尔下载的小附件，挂载足够；成为主要流量，就迁出去。下载时想强制保存而非预览，用独立接口返回 FileResponse 并设文件名，或在代理层加 Content-Disposition 头。

## 常见坑

- mount 放在 API 路由前且前缀过宽，接口路径被静态挂载吞掉 404。
- 把上传目录与项目根混放，`.env`、数据库文件被直链下载。
- 用户原名存上传文件，路径穿越与重名覆盖风险。
- 静态文件同名更新后浏览器仍用缓存，以为部署没生效。

## 落到 agent-starter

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

## 本章自检

1. mount 为什么要放在 API 路由之后？
2. html=True 适合什么？
3. 上传文件直链的风险举一例？

<details><summary>答案</summary>

1. 前缀匹配覆盖面大，先注册会抢走本该走路由的路径。
2. 挂纯静态站，目录路径返回 index.html。
3. HTML/SVG 存储型 XSS，或敏感文件被猜名下载。

</details>
