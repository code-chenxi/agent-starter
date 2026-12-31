# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/48-static-files/main.py
"""阶段 1 第 48 节：静态文件。

app.mount() 把 StaticFiles 子应用挂到某个路径下，
该路径下的所有子路径都由它按文件直出，不进主应用的 OpenAPI 文档。
托管前端构建产物请用上一节的 app.frontend()，它底层也是 StaticFiles。
这里在导入时把演示用的 static 目录生成出来，保证开箱可跑。
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"


def _ensure_demo_static() -> None:
    """生成几个演示文件：文本、样式、脚本和一个入口页。"""
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "hello.txt": "hello static files\n",
        "style.css": "body { font-family: sans-serif; }\n",
        "app.js": "console.log('static demo');\n",
        "index.html": "<!doctype html><title>Static</title><h1>静态入口页</h1>",
    }
    for name, content in files.items():
        target = STATIC_DIR / name
        if not target.exists():  # 不覆盖用户后来放进去的真实文件
            target.write_text(content, encoding="utf-8")


_ensure_demo_static()

app = FastAPI()

# 主挂载：/static/hello.txt 对应 static/hello.txt。
# name 给这个挂载起个内部名字，方便 url_for 反查。
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# 同一个目录可再挂一份到别的路径，参数按需调整即可。
app.mount("/assets", StaticFiles(directory=str(STATIC_DIR)), name="assets")

# html=True 时访问目录会返回其中的 index.html，适合简单静态站。
app.mount(
    "/site", StaticFiles(directory=str(STATIC_DIR), html=True), name="site"
)


@app.get("/")
async def root():
    """主应用自己的接口，和挂载的子应用互不影响。"""
    return {
        "message": "try /static/hello.txt, /assets/style.css, /site/",
    }
