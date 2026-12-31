# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/19-templates/main.py
"""阶段 2 / 19-templates：模板引擎。

用 Jinja2Templates + TemplateResponse 在服务端渲染 HTML：
路径操作声明 Request 参数，把模板名、请求对象和 context 字典传进去，
模板里 {{ id }} 取 context 的值，url_for() 按路由名生成链接。
jinja2 已包含在 fastapi[standard] 里，本仓库不用再装；
裸项目则需先 `uv add jinja2`。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/19-templates/main.py`
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# Jinja2Templates / StaticFiles / Request 本体都来自 Starlette，
# fastapi 只是转手提供，写 from starlette.xxx import ... 等价。

# 文档里写的是相对路径 "templates" / "static"，前提是从项目根目录启动；
# 这里锚定到本文件所在目录，从 ai-lab 启动也能找到。
BASE_DIR = Path(__file__).parent

app = FastAPI()

# 把 static 目录挂到 /static 下，里面的文件按路径直出；
# name="static" 是给 url_for 反查用的名字，模板里靠它拼 CSS 链接。
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# templates 对象可复用，创建一次、所有路由共用。
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


# response_class=HTMLResponse 是告诉文档 UI：这个接口返回的是 HTML。
# 函数名 read_item 就是模板里 url_for('read_item', id=id) 要引用的路由名。
@app.get("/items/{id}", response_class=HTMLResponse)
async def read_item(request: Request, id: str):
    # 新版写法：request、name、context 三个参数分开传
    #（旧版本把 request 塞在 context 里、name 放第一位，已过时）。
    return templates.TemplateResponse(
        request=request, name="item.html", context={"id": id}
    )


# 同一个物品，换 item_path.html 渲染：区别只在模板里链接的写法——
# url_for(...).path 只取路径部分（/items/42），不带协议和主机，
# 站内链接用它更稳妥；完整 URL 则适合指向其它主机。
@app.get("/items-path/{id}", response_class=HTMLResponse)
async def read_item_path(request: Request, id: str):
    return templates.TemplateResponse(
        request=request, name="item_path.html", context={"id": id}
    )

# 若应用在代理之后，url_for 生成的绝对链接要靠转发头和 root_path
# 才能拼对，配置见 18-behind-a-proxy。
