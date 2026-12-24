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

## 最小示例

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

## 增补：一问一答（自测题）

1. 访问前端路由 /dashboard/settings 返回什么？
   <details><summary>看答案</summary>
   fallback 的 index.html，由前端框架渲染对应页面。
   </details>
2. 缺失的 JS 文件会回退 index.html 吗？
   <details><summary>看答案</summary>
   不会，只有接受 HTML 的 GET/HEAD 导航请求才回退，静态资源缺失仍 404。
   </details>
3. API 与前端文件同名路径谁优先？
   <details><summary>看答案</summary>
   API 路由优先匹配。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**app.frontend 把构建产物挂进 FastAPI**。fallback 处理 SPA 路由，index 不缓存、带哈希资源长缓存。
