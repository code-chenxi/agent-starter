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

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

你可以使用 `StaticFiles` 从目录中自动提供静态文件。

> **提示：提示**
>
>
> 如果你需要托管前端，请改用 `app.frontend()`，可在[前端](https://fastapi.tiangolo.com/zh/tutorial/frontend/)中阅读相关内容。
>
> `app.frontend()` 底层使用 `StaticFiles`，并为前端提供了几个额外优势，例如处理客户端路由。
>

### 使用 `StaticFiles` { #use-staticfiles }

* 导入 `StaticFiles`。
* 将一个 `StaticFiles()` 实例“挂载”（Mount）到指定路径。

```python
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
```

> **注意：技术细节**
>
>
> 你也可以用 `from starlette.staticfiles import StaticFiles`。
>
> **FastAPI** 提供了和 `starlette.staticfiles` 相同的 `fastapi.staticfiles`，只是为了方便你这个开发者。但它确实直接来自 Starlette。
>

#### 什么是“挂载”（Mounting） { #what-is-mounting }

“挂载”表示在特定路径添加一个完全“独立”的应用，然后负责处理所有子路径。

这与使用 `APIRouter` 不同，因为挂载的应用是完全独立的。主应用的 OpenAPI 和文档不会包含已挂载应用的任何内容，等等。

你可以在[高级用户指南](https://fastapi.tiangolo.com/zh/tutorial/.advanced/index/)中了解更多。

### 细节 { #details }

第一个 `"/static"` 指的是这个“子应用”将被“挂载”到的子路径。因此，任何以 `"/static"` 开头的路径都会由它处理。

`directory="static"` 指的是包含你的静态文件的目录名称。

`name="static"` 为它提供了一个可被 **FastAPI** 内部使用的名称。

这些参数都可以不是“`static`”，请根据你的应用需求和具体细节进行调整。

### 更多信息 { #more-info }

更多细节和选项请查阅 [Starlette 的静态文件文档](https://starlette.dev/staticfiles/)。

## 增补：标注图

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

## 增补：一问一答

**问**：mount 为什么要放在 API 路由之后？

<details><summary>看答案</summary>
前缀匹配覆盖面大，先注册会抢走本该走路由的路径。
</details>

**问**：html=True 适合什么？

<details><summary>看答案</summary>
挂纯静态站，目录路径返回 index.html。
</details>

**问**：上传文件直链的风险举一例？

<details><summary>看答案</summary>
HTML/SVG 存储型 XSS，或敏感文件被猜名下载。
</details>

## 增补：项目对照（agent-starter）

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

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**StaticFiles 挂目录直出文件，mount 是子应用挂载**。上传目录对外前想清安全边界，别挂敏感文件。

## 本章自检

- [ ] 会用 StaticFiles 挂载静态目录
- [ ] 知道 html 模式与 url_for 生成地址
- [ ] 能说清静态文件的安全边界
