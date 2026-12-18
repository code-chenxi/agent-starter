# 前端集成：把构建产物挂进 FastAPI（清单 阶段1 47-frontend）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/frontend/ 。配套示例：`examples/stage1/47_frontend.py`，详细版见 `../详细版/47-frontend.md`。

## 一句话理解

前端框架（Vue/React + Vite 等）构建后产出一堆静态文件。`app.frontend()` 把这个目录挂到 FastAPI 上，**一个进程同时 serve 页面和 API**。
API 路由优先匹配，匹配不到才去找前端文件；SPA 的前端路由靠 fallback 回退到 `index.html`。

## 核心要点

- **app.frontend 挂目录**：`app.frontend("/", directory="dist")`，请求 `/assets/app.js` 就返回 `dist/assets/app.js`。
- **API 路由优先**：FastAPI 先匹配正常路由，匹配不到才查前端文件，所以 API 路径不会被静态文件抢走。
- **SPA fallback**：`fallback="index.html"`（默认 auto 多数情况自动处理）：访问 `/dashboard/settings` 这种前端路由时返回 index.html，由前端框架接管渲染。
- **fallback 只对页面导航**：仅 GET/HEAD 且 Accept 含 text/html 时回退；缺失的 JS/CSS/图片仍 404，POST 到前端路径也 404，不会把接口错误吞掉。
- **404.html 自动识别**：目录里有 `404.html` 时 auto 模式用它做未找到页面并保持 404 状态，适合静态站生成器。
- **check_dir 控制启动检查**：默认 auto：开发环境目录缺失只警告，生产直接报错。构建产物后到时可 `check_dir=False`，但请求时目录仍缺会报错。
- **同域免 CORS**：页面与 API 同域后，40 节的跨域配置在生产可去掉；开发期仍用 Vite dev server + 代理或 CORS 联调。

## 最小例子

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/api/health")
async def health():
    return {"status": "ok"}

# dist 是前端 npm run build 的产物目录
app.frontend("/", directory="dist", fallback="index.html")
```

## 和 agent-starter 的关系

agent-starter 将来做网页聊天界面：前端构建出 dist，FastAPI 一挂，部署只剩一个进程一个端口。
开发期前端用 Vite 热更新、API 单独跑，靠代理转发 `/api`；上线切到 frontend() 同域 serving，代码不用改。

## 自测题

1. 访问前端路由 /dashboard/settings 返回什么？
2. 缺失的 JS 文件会回退 index.html 吗？
3. API 与前端文件同名路径谁优先？

<details><summary>答案</summary>

1. fallback 的 index.html，由前端框架渲染对应页面。
2. 不会，只有接受 HTML 的 GET/HEAD 导航请求才回退，静态资源缺失仍 404。
3. API 路由优先匹配。

</details>
