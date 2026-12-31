# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/47-frontend/main.py
"""阶段 1 第 47 节：前端集成。

app.frontend() 把前端构建产物目录（如 Vite 的 dist）挂进 FastAPI：
API 路由优先匹配，没匹配上的浏览器导航再交给前端文件/fallback。
它只发静态构建结果，不做服务端渲染。
为方便直接运行，这里在导入时把演示用的 dist 目录生成出来。
"""

from pathlib import Path

from fastapi import APIRouter, FastAPI, Request

BASE_DIR = Path(__file__).parent
DIST_DIR = BASE_DIR / "dist"


def _ensure_demo_dist() -> None:
    """生成一份最小构建产物：入口页、404 页和一个 JS 资源。"""
    (DIST_DIR / "assets").mkdir(parents=True, exist_ok=True)
    files = {
        "index.html": "<!doctype html><title>Demo</title><h1>SPA 入口</h1>",
        "404.html": "<!doctype html><title>404</title><h1>页面不存在</h1>",
        "assets/app.js": "console.log('demo frontend');\n",
    }
    for relative, content in files.items():
        target = DIST_DIR / relative
        if not target.exists():  # 已有真实构建产物时不覆盖
            target.write_text(content, encoding="utf-8")


_ensure_demo_dist()

app = FastAPI()


# 中间件对前端响应同样生效，这里给所有响应加个标记头验证。
@app.middleware("http")
async def add_frontend_marker(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Frontend-Demo"] = "yes"
    return response


@app.get("/api/health")
async def health():
    """API 路由优先于前端文件，不会被 fallback 吞掉。"""
    return {"status": "ok"}


# 备选 fallback 模式挂在不同子路径上并存对照（先挂子路径，最后挂根）：
# - index.html：SPA 客户端路由，刷新 /spa/dashboard 也回入口页；
# - 404.html：缺失路径回自定义 404 页，状态码仍是 404；
# - auto（默认）：有 404.html 用它，没有就用 index.html；
# - None：缺失路径就是普通 404，不做任何兜底。
app.frontend("/spa", directory=str(DIST_DIR), fallback="index.html")
app.frontend("/custom-404", directory=str(DIST_DIR), fallback="404.html")
app.frontend("/auto", directory=str(DIST_DIR))  # fallback 默认 auto
app.frontend("/no-fallback", directory=str(DIST_DIR), fallback=None)
# check_dir=False：目录稍后才生成时用，创建应用时不检查（请求时缺失会报错）。
app.frontend("/later", directory=str(BASE_DIR / "dist-later"), check_dir=False)
# check_dir=True：始终在创建时检查目录；"auto" 则只在开发环境警告、
# 其他环境直接报错，避免把缺了前端的应用部署上去。
app.frontend("/checked", directory=str(DIST_DIR), check_dir=True)

# 也可以把前端挂到 APIRouter 上，再带前缀包含进主应用。
router = APIRouter()
router.frontend("/", directory=str(DIST_DIR), fallback="index.html")
app.include_router(router, prefix="/app")

# 主挂载：根路径提供前端，fallback 用 index.html 处理客户端路由。
# fallback 只对接受 HTML 的 GET/HEAD 浏览器导航生效，
# 缺失的 JS/CSS/图片仍返回 404，非 GET/HEAD 请求也不兜底。
app.frontend("/", directory=str(DIST_DIR), fallback="index.html")
