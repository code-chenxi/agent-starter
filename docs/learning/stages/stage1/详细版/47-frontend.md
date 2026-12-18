# 前端集成：把构建产物挂进 FastAPI（清单 阶段1 47-frontend）

详细版。官方教程：https://fastapi.tiangolo.com/tutorial/frontend/ 。配套示例：`examples/stage1/47_frontend.py`，提炼版见 `../提炼版/47-frontend.md`。讲解与代码均为自写，示例里的用户、密钥、数据都是本地假数据。

前端框架（Vue/React + Vite 等）构建后产出一堆静态文件。`app.frontend()` 把这个目录挂到 FastAPI 上，**一个进程同时 serve 页面和 API**。
API 路由优先匹配，匹配不到才去找前端文件；SPA 的前端路由靠 fallback 回退到 `index.html`。

## 代码骨架（与配套示例对应）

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

## 开发与生产两种形态

开发期：前端 dev server（Vite，5173）提供热更新，API 在 8000，浏览器跨域——用 Vite 的 proxy 把 `/api` 转发到后端，或按 40 节配 CORS。生产期：`npm run build` 产出 dist，`app.frontend()` 挂上，同域同端口，部署和证书都只管一处。理解这两种形态，就不会在开发期纠结为什么不用 frontend()（没有热更新）。

## fallback 三种模式

- `fallback="auto"`（默认）：有 `404.html` 用它（状态 404），否则有 `index.html` 就回退它。多数项目不用改。
- `fallback="index.html"`：明确 SPA 模式，前端路由全回退首页。
- `fallback=None`：不回退，未找到就正常 404，适合纯静态文件或 API-only 挂载。

回退有严格条件：GET/HEAD 且 Accept 明确含 HTML。这一设计避免把 API 的 404 伪装成页面，也避免缺失的脚本被返回 HTML 导致浏览器报 MIME 错误难排查。

## check_dir 与构建顺序

默认 `check_dir="auto"`：`FASTAPI_ENV=development`（`fastapi dev` 会设置）时目录缺失只警告，方便先起后端；其他环境启动即报错，防止带着空前端上线。CI 里先构建前端再打包后端时用默认即可；构建产物运行时才注入的场景用 `check_dir=False`，但要明白错误会推迟到请求时才暴露。

## 挂到 router 与加依赖

`router.frontend("/", directory="dist")` 后再 `app.include_router(router, prefix="/app")`，前端就挂在 `/app` 下。前端响应同样经过中间件，app/router/include 三层依赖也生效——可以用 Cookie 认证依赖保护整个前端（呼应 44 节 EventSource 的认证方式）。依赖还能改响应头、登记后台任务。

## 与 StaticFiles 的区别

下一节的 `StaticFiles` 是通用静态文件挂载：按路径找文件、找不到 404（html=True 时找 index.html）。`app.frontend()` 是为前端框架约定优化的：API 优先、SPA fallback 语义、404.html 识别、check_dir。挂构建产物用 frontend()，挂上传文件/图片目录用 StaticFiles，别混用。

## 示例验证点

配套示例在临时目录造一个最小 dist（index.html + assets/app.js），验证：`/` 返回首页、`/assets/app.js` 返回脚本、`/api/health` 走 API 不被前端抢、带 HTML Accept 访问前端路由回退 index.html、缺失的 JS 返回 404。

## 缓存策略：index 与带哈希资源分开

前端构建产物分两类，缓存策略相反：

- `index.html`：不缓存或短缓存，每次拿最新版，它引用当前版本的资源文件名。
- `assets/app.[hash].js`：文件名带内容哈希，可长缓存，内容变文件名就变。

若 index 被长缓存，用户一直加载旧资源引用，表现为「发版了没变化」。反向代理或 CDN 层配置时把两类分开；排查发版不生效，先查 index 的缓存头，再怀疑构建没更新。

## 常见坑

- 开发期也用 frontend() 挂未构建目录，没有热更新还报目录缺失。
- fallback 设成 index.html 后 API 404 被吞——实际上回退只对 HTML 导航请求，API 客户端 Accept 不同不受影响，先查 Accept 再下结论。
- 构建产物路径写相对路径且启动目录不同，找不到 dist；用基于项目根的绝对路径更稳。
- 把含密钥的 .env 等文件放进 dist 被一并 serve——构建目录只放前端产物。

## 落到 agent-starter

agent-starter 前端落地方案：聊天界面独立仓库或子目录构建，产物 dist 随部署包走；FastAPI 组装层最后 `app.frontend("/", directory=dist)`，
API 统一 `/api` 前缀避免与前端路由撞名。开发联调走 Vite proxy，生产同域免 CORS。流式聊天接口（43 节）在同域下 fetch 读取无跨域障碍。
部署检查清单：dist 已构建且 index.html 存在、API 前缀与前端路由不冲突、
index.html 缓存头为短缓存、assets 长缓存、刷新任意前端路由不 404。
这五项在发版后逐项点一遍，比用户报障后再查省事得多。
检查结果记进发版记录，下次照单复用。

## 本章自检

1. fallback auto 的判断顺序？
2. 为什么回退要看 Accept 头？
3. 生产同域后 CORS 还需要吗？

<details><summary>答案</summary>

1. 有 404.html 用它，否则回退 index.html。
2. 区分页面导航与 API/资源请求，避免吞掉真 404。
3. 不需要，可去掉或收紧。

</details>
