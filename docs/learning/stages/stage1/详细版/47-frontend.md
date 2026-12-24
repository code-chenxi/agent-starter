# 前端集成：把构建产物挂进 FastAPI

清单：[阶段1 47-frontend](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/frontend/

前端框架（Vue/React + Vite 等）构建后产出一堆静态文件。`app.frontend()` 把这个目录挂到 FastAPI 上，**一个进程同时 serve 页面和 API**。
API 路由优先匹配，匹配不到才去找前端文件；SPA 的前端路由靠 fallback 回退到 `index.html`。

## 本节目标

- 能区分开发与生产两种前端形态
- 会用 app.frontend 挂构建产物并选 fallback 模式
- 知道缓存策略为什么 index 与带哈希资源分开

## 核心要点速览

- **app.frontend 挂目录**：`app.frontend("/", directory="dist")`，请求 `/assets/app.js` 就返回 `dist/assets/app.js`。
- **API 路由优先**：FastAPI 先匹配正常路由，匹配不到才查前端文件，所以 API 路径不会被静态文件抢走。
- **SPA fallback**：`fallback="index.html"`（默认 auto 多数情况自动处理）：访问 `/dashboard/settings` 这种前端路由时返回 index.html，由前端框架接管渲染。
- **fallback 只对页面导航**：仅 GET/HEAD 且 Accept 含 text/html 时回退；缺失的 JS/CSS/图片仍 404，POST 到前端路径也 404，不会把接口错误吞掉。
- **404.html 自动识别**：目录里有 `404.html` 时 auto 模式用它做未找到页面并保持 404 状态，适合静态站生成器。
- **check_dir 控制启动检查**：默认 auto：开发环境目录缺失只警告，生产直接报错。构建产物后到时可 `check_dir=False`，但请求时目录仍缺会报错。
- **同域免 CORS**：页面与 API 同域后，40 节的跨域配置在生产可去掉；开发期仍用 Vite dev server + 代理或 CORS 联调。

## 1. 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/api/health")
async def health():
    return {"status": "ok"}

# dist 是前端 npm run build 的产物目录
app.frontend("/", directory="dist", fallback="index.html")
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
app = FastAPI()<br>
<br>
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">@app.get(&quot;/api/health&quot;)</span><br>
async def health():<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;status&quot;: &quot;ok&quot;}<br>
<br>
<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">app.frontend(&quot;/&quot;, directory=&quot;dist&quot;,</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">fallback=&quot;index.html&quot;</span>)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">API 路由先注册</b>：接口路径和前端页面路径分开，/api 前缀防冲突</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">app.frontend</b>：官方：把前端构建产物挂进 FastAPI，一个进程发全站</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">fallback</b>：SPA 路由刷新不 404，未匹配路径回 index.html</span></div>
</div>
</div>

**问**：fallback auto 的判断顺序？

<details><summary>看答案</summary>
有 404.html 用它，否则回退 index.html。
</details>

## 2. 开发与生产两种形态

开发期：前端 dev server（Vite，5173）提供热更新，API 在 8000，浏览器跨域——用 Vite 的 proxy 把 `/api` 转发到后端，或按 40 节配 CORS。生产期：`npm run build` 产出 dist，`app.frontend()` 挂上，同域同端口，部署和证书都只管一处。理解这两种形态，就不会在开发期纠结为什么不用 frontend()（没有热更新）。

**问**：为什么回退要看 Accept 头？

<details><summary>看答案</summary>
区分页面导航与 API/资源请求，避免吞掉真 404。
</details>

## 3. fallback 三种模式

- `fallback="auto"`（默认）：有 `404.html` 用它（状态 404），否则有 `index.html` 就回退它。多数项目不用改。
- `fallback="index.html"`：明确 SPA 模式，前端路由全回退首页。
- `fallback=None`：不回退，未找到就正常 404，适合纯静态文件或 API-only 挂载。

回退有严格条件：GET/HEAD 且 Accept 明确含 HTML。这一设计避免把 API 的 404 伪装成页面，也避免缺失的脚本被返回 HTML 导致浏览器报 MIME 错误难排查。

**问**：生产同域后 CORS 还需要吗？

<details><summary>看答案</summary>
不需要，可去掉或收紧。
</details>

## 4. check_dir 与构建顺序

默认 `check_dir="auto"`：`FASTAPI_ENV=development`（`fastapi dev` 会设置）时目录缺失只警告，方便先起后端；其他环境启动即报错，防止带着空前端上线。CI 里先构建前端再打包后端时用默认即可；构建产物运行时才注入的场景用 `check_dir=False`，但要明白错误会推迟到请求时才暴露。

## 5. 挂到 router 与加依赖

`router.frontend("/", directory="dist")` 后再 `app.include_router(router, prefix="/app")`，前端就挂在 `/app` 下。前端响应同样经过中间件，app/router/include 三层依赖也生效——可以用 Cookie 认证依赖保护整个前端（呼应 44 节 EventSource 的认证方式）。依赖还能改响应头、登记后台任务。

## 6. 与 StaticFiles 的区别

下一节的 `StaticFiles` 是通用静态文件挂载：按路径找文件、找不到 404（html=True 时找 index.html）。`app.frontend()` 是为前端框架约定优化的：API 优先、SPA fallback 语义、404.html 识别、check_dir。挂构建产物用 frontend()，挂上传文件/图片目录用 StaticFiles，别混用。

## 7. 示例验证点

配套示例在临时目录造一个最小 dist（index.html + assets/app.js），验证：`/` 返回首页、`/assets/app.js` 返回脚本、`/api/health` 走 API 不被前端抢、带 HTML Accept 访问前端路由回退 index.html、缺失的 JS 返回 404。

## 8. 缓存策略：index 与带哈希资源分开

前端构建产物分两类，缓存策略相反：

- `index.html`：不缓存或短缓存，每次拿最新版，它引用当前版本的资源文件名。
- `assets/app.[hash].js`：文件名带内容哈希，可长缓存，内容变文件名就变。

若 index 被长缓存，用户一直加载旧资源引用，表现为「发版了没变化」。反向代理或 CDN 层配置时把两类分开；排查发版不生效，先查 index 的缓存头，再怀疑构建没更新。

## 9. 常见坑

- 开发期也用 frontend() 挂未构建目录，没有热更新还报目录缺失。
- fallback 设成 index.html 后 API 404 被吞——实际上回退只对 HTML 导航请求，API 客户端 Accept 不同不受影响，先查 Accept 再下结论。
- 构建产物路径写相对路径且启动目录不同，找不到 dist；用基于项目根的绝对路径更稳。
- 把含密钥的 .env 等文件放进 dist 被一并 serve——构建目录只放前端产物。

## 10. 落到 agent-starter

agent-starter 前端落地方案：聊天界面独立仓库或子目录构建，产物 dist 随部署包走；FastAPI 组装层最后 `app.frontend("/", directory=dist)`，
API 统一 `/api` 前缀避免与前端路由撞名。开发联调走 Vite proxy，生产同域免 CORS。流式聊天接口（43 节）在同域下 fetch 读取无跨域障碍。
部署检查清单：dist 已构建且 index.html 存在、API 前缀与前端路由不冲突、
index.html 缓存头为短缓存、assets 长缓存、刷新任意前端路由不 404。
这五项在发版后逐项点一遍，比用户报障后再查省事得多。
检查结果记进发版记录，下次照单复用。

## 总结

一句话：**app.frontend 把构建产物挂进 FastAPI**。fallback 处理 SPA 路由，index 不缓存、带哈希资源长缓存。

## 本章自检

- [ ] 能区分开发与生产两种前端形态
- [ ] 会用 app.frontend 挂构建产物并选 fallback 模式
- [ ] 知道缓存策略为什么 index 与带哈希资源分开
