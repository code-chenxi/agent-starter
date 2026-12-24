# 前端集成：把构建产物挂进 FastAPI

清单：[阶段1 47-frontend](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/frontend/

## 本节目标

- 能区分开发与生产两种前端形态
- 会用 app.frontend 挂构建产物并选 fallback 模式
- 知道缓存策略为什么 index 与带哈希资源分开

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **app.frontend 挂目录**：`app.frontend("/", directory="dist")`，请求 `/assets/app.js` 就返回 `dist/assets/app.js`。
- **API 路由优先**：FastAPI 先匹配正常路由，匹配不到才查前端文件，所以 API 路径不会被静态文件抢走。
- **SPA fallback**：`fallback="index.html"`（默认 auto 多数情况自动处理）：访问 `/dashboard/settings` 这种前端路由时返回 index.html，由前端框架接管渲染。
- **fallback 只对页面导航**：仅 GET/HEAD 且 Accept 含 text/html 时回退；缺失的 JS/CSS/图片仍 404，POST 到前端路径也 404，不会把接口错误吞掉。
- **404.html 自动识别**：目录里有 `404.html` 时 auto 模式用它做未找到页面并保持 404 状态，适合静态站生成器。
- **check_dir 控制启动检查**：默认 auto：开发环境目录缺失只警告，生产直接报错。构建产物后到时可 `check_dir=False`，但请求时目录仍缺会报错。
- **同域免 CORS**：页面与 API 同域后，40 节的跨域配置在生产可去掉；开发期仍用 Vite dev server + 代理或 CORS 联调。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

你可以使用 `app.frontend()`（或 `router.frontend()`）来提供静态前端应用。

这对会生成静态文件的前端工具很有用，例如使用 Vite 的 React、TanStack Router、Astro、Vue、Svelte、Angular、Solid 等。

使用这些工具时，通常会有一个构建前端的步骤，命令类似：

```bash
npm run build
```

它会生成一个类似 `./dist/` 的目录，里面包含你的前端文件。

你可以使用 `app.frontend()` 按照这些前端框架所需的约定来提供该目录。

**FastAPI** 会先检查*路径操作*。只有在没有普通路由匹配时，才会检查前端文件，因此你的 API 不会受到影响。

### 提供前端服务 { #serve-a-frontend }

构建前端之后，例如使用 `npm run build`，将生成的文件放入一个目录，例如 `dist`。

你的项目结构可能如下所示：

```text
.
├── pyproject.toml
├── app
│   ├── __init__.py
│   └── main.py
└── dist
    ├── index.html
    └── assets
        └── app.js
```

然后使用 `app.frontend()` 提供服务：

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist")
```

这样，对 `/assets/app.js` 的请求可以提供 `dist/assets/app.js`。

如果你还有一个 **FastAPI** *路径操作*，则*路径操作*优先。

### 客户端路由 { #client-side-routing }

许多前端应用，包括**单页应用**（SPA），都会使用客户端路由。像 `/dashboard/settings` 这样的路径可能并不是一个真实文件，而是由框架负责处理。

因此，如果直接访问该 URL（而不是通过应用内导航访问），后端应该从 `index.html` 提供前端应用，这样前端框架就可以处理客户端路由。

为此，使用 `fallback="index.html"`：

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist", fallback="index.html")
```

**FastAPI** 只会对明确使用 `Accept: text/html` 或 `Accept: application/xhtml+xml` 接受 HTML 的 `GET` 和 `HEAD` 请求使用此 fallback，就像浏览器导航请求通常会做的那样。缺失的 JavaScript、CSS 和图片等文件仍会返回 `404`。

对于其他方法的请求，例如 `POST` 或 `PUT`，如果路径只匹配前端 fallback，也会返回 `404`。常规 **FastAPI** *路径操作*仍然比前端路由具有更高优先级。

> **提示：提示**
>
>
> 默认情况下，`fallback` 的值为 `fallback="auto"`。在大多数情况下，你不需要指定 `fallback`。详情见下文。
>

这正是许多使用客户端路由的前端应用所需的行为，例如使用 TanStack Router 的 React、Vue、Angular、SvelteKit 或 Solid。

### 自定义 404 页面 { #custom-404-page }

你也可以为缺失的前端路径提供一个静态 `404.html` 页面：

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist", fallback="404.html")
```

该响应会保持 `404` 状态码。

在这种情况下，**FastAPI** 不会为缺失的前端路径提供 `index.html`，而是返回 `404.html` 文件。

> **提示：提示**
>
>
> 默认情况下，`fallback` 的值为 `fallback="auto"`。这样，如果找到 `404.html` 文件，它会自动用作 fallback。
>
> 因此，通常你可以省略 `fallback` 参数。
>

这对会为每个页面生成静态 HTML 文件的前端工具很有用，例如 Astro。

### 自动 Fallback { #fallback-auto }

默认情况下，`app.frontend()` 使用 `fallback="auto"`。

如果前端目录中存在 `404.html` 文件，缺失的前端路径会以状态码 `404` 提供该文件。

否则，如果存在 `index.html` 文件，缺失的浏览器导航路径会提供 `index.html`，这正是许多使用客户端路由的前端应用所期望的行为。

因此，在大多数情况下，你可以使用 `app.frontend("/", directory="dist")`，而无需指定 `fallback` 参数。

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist")
```

### 禁用 Fallback { #disable-fallback }

如果你不想为缺失的前端路径提供 fallback 文件，请使用 `fallback=None`：

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist", fallback=None)
```

这样，缺失的前端路径会返回普通的 `404`。

### 检查目录 { #check-directory }

默认情况下，`app.frontend()` 使用 `check_dir="auto"`。

当 `FASTAPI_ENV` 环境变量设置为 `development` 时，如果前端构建输出目录缺失，**FastAPI** 只会显示警告。如果尚未设置，[`fastapi dev` 命令](https://github.com/fastapi/fastapi-cli#fastapi-dev)会为你设置这个环境变量。这样你就可以在开发期间，在构建或启动前端之前先启动后端。

在其他任何环境中，**FastAPI** 会在创建应用时抛出错误。这有助于在部署缺少前端文件的应用之前，尽早发现配置错误。

你也可以设置 `check_dir=True`，以便始终在创建应用时检查目录。

如果你的前端文件会稍后创建，例如在应用对象创建之后由单独的构建步骤创建，请设置 `check_dir=False`：

```python
from fastapi import FastAPI

app = FastAPI()

app.frontend("/", directory="dist", check_dir=False)
```

使用 `check_dir=False` 时，**FastAPI** 不会在应用创建时检查目录。如果在处理请求时配置的目录仍然缺失，**FastAPI** 会在那时抛出错误。

### 与 `APIRouter` 一起使用 { #use-it-with-apirouter }

你也可以将前端文件添加到一个 `APIRouter`，并使用前缀包含它：

```python
from fastapi import APIRouter, FastAPI

app = FastAPI()
router = APIRouter()

router.frontend("/", directory="dist", fallback="index.html")
app.include_router(router, prefix="/app")
```

在这个示例中，前端路径会在 `/app` 下提供服务。

应用中的任何常规*路径操作*仍会优先，包括其他 router 中的路径操作。

### 依赖项和中间件 { #dependencies-and-middleware }

前端响应在普通 **FastAPI** 应用内部运行，因此 HTTP 中间件会应用于它们。

来自 app、`APIRouter` 和 `include_router()` 的依赖项也会应用于前端响应。这可用于通过 cookie 身份验证或类似方式保护前端。

依赖项也可以像普通*路径操作*一样修改响应标头并添加后台任务。

### 仅限静态构建输出 { #static-build-output-only }

`app.frontend()` 提供的是你的前端构建已经生成的文件。

它不会运行服务端渲染。它适用于生成静态文件的前端框架，而不适用于需要在服务器上为每个请求进行动态渲染的框架。

## 增补：标注图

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

## 增补：一问一答

**问**：fallback auto 的判断顺序？

<details><summary>看答案</summary>
有 404.html 用它，否则回退 index.html。
</details>

**问**：为什么回退要看 Accept 头？

<details><summary>看答案</summary>
区分页面导航与 API/资源请求，避免吞掉真 404。
</details>

**问**：生产同域后 CORS 还需要吗？

<details><summary>看答案</summary>
不需要，可去掉或收紧。
</details>

## 增补：项目对照（agent-starter）

agent-starter 前端落地方案：聊天界面独立仓库或子目录构建，产物 dist 随部署包走；FastAPI 组装层最后 `app.frontend("/", directory=dist)`，
API 统一 `/api` 前缀避免与前端路由撞名。开发联调走 Vite proxy，生产同域免 CORS。流式聊天接口（43 节）在同域下 fetch 读取无跨域障碍。
部署检查清单：dist 已构建且 index.html 存在、API 前缀与前端路由不冲突、
index.html 缓存头为短缓存、assets 长缓存、刷新任意前端路由不 404。
这五项在发版后逐项点一遍，比用户报障后再查省事得多。
检查结果记进发版记录，下次照单复用。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**app.frontend 把构建产物挂进 FastAPI**。fallback 处理 SPA 路由，index 不缓存、带哈希资源长缓存。

## 本章自检

- [ ] 能区分开发与生产两种前端形态
- [ ] 会用 app.frontend 挂构建产物并选 fallback 模式
- [ ] 知道缓存策略为什么 index 与带哈希资源分开
