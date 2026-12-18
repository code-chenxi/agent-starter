# 静态文件：挂载图片、CSS 与上传目录（清单 阶段1 48-static-files）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/static-files/ 。配套示例：`examples/stage1/48_static_files.py`，详细版见 `../详细版/48-static-files.md`。

## 一句话理解

`StaticFiles` 把一个目录挂到某个 URL 前缀下，目录里的文件按相对路径直接访问。图片、CSS、JS、用户上传文件都走它。
和 47 节 frontend() 的区别：StaticFiles 是通用挂载，没有 SPA fallback 等前端框架约定。

## 核心要点

- **app.mount 挂载**：`app.mount("/static", StaticFiles(directory="static"), name="static")`，`/static/logo.png` 对应 `static/logo.png`。
- **name 给 url_for 用**：命名后模板/代码里 `request.url_for("static", path="logo.png")` 生成 URL，前缀改了不用全局替换。
- **html=True 找 index**：挂载时 `html=True`，访问目录路径返回其中的 `index.html`，适合挂纯静态小站。
- **目录必须存在**：默认启动时检查目录，缺失直接报错；`check_dir=False` 可推迟，但请求时缺失会 500，慎用。
- **挂载顺序有讲究**：mount 匹配前缀下全部路径，放在 API 路由之后注册，避免把本该走路由的路径吞掉。
- **别挂敏感目录**：挂载目录里的一切都可被直接访问，`.env`、数据库文件、源码绝不能放进去；上传目录也要防脚本文件被当静态资源下载。
- **缓存靠文件名哈希**：静态资源长缓存的前提是文件名带内容哈希（如 app.a1b2.js），改内容换文件名；同名文件更新会被浏览器缓存挡住。

## 最小例子

```python
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/logo-url")
async def logo_url(request: Request):
    return {"url": str(request.url_for("static", path="logo.png"))}
```

## 和 agent-starter 的关系

agent-starter 若支持用户上传附件或展示生成的图片，把上传目录挂到 `/files` 即可下载预览；
但上传文件要校验类型与大小、文件名随机化，挂载目录与代码目录隔离，别给路径穿越留机会。

## 自测题

1. StaticFiles 与 app.frontend() 怎么选？
2. name 参数的作用？
3. 为什么挂载目录不能放 .env？

<details><summary>答案</summary>

1. 构建产物用 frontend()，通用文件目录用 StaticFiles。
2. 给挂载命名，供 url_for 按名生成 URL。
3. 目录内文件可被直接访问，等于公开密钥。

</details>
