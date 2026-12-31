# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/17-sub-applications/main.py
"""阶段 2 / 17-sub-applications：子应用挂载。

需要两个各自独立、带各自 OpenAPI 与文档 UI 的 FastAPI 应用时，
建一个主应用，再把子应用 mount 到某个路径前缀下，
该前缀下的所有请求都交给子应用处理。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/17-sub-applications/main.py`
"""

from fastapi import FastAPI

# ---------- 顶层（主）应用 ----------

app = FastAPI()


@app.get("/app")
def read_main():
    return {"message": "Hello World from main app"}


# ---------- 子应用 ----------

# 子应用就是另一个普通的 FastAPI 应用，路由照常声明；
# 它不知道自己被挂在哪个前缀下，路径只写自己内部的那截。
subapi = FastAPI()


@subapi.get("/sub")
def read_sub():
    return {"message": "Hello World from sub API"}


# 子应用还能再挂子应用，嵌套多少层都行，
# 路径前缀靠 ASGI 的 root_path 机制层层传递，框架自动处理。
nested = FastAPI()


@nested.get("/deep")
def read_deep():
    return {"message": "Hello World from nested app"}


subapi.mount("/nested", nested)


# ---------- 挂载 ----------

# 把子应用挂到 /subapi：访问 /subapi/sub 实际命中子应用的 /sub，
# /subapi/nested/deep 则一路穿到最里层。
app.mount("/subapi", subapi)

# 文档也是各看各的，互不混杂：
# - 主应用文档 http://127.0.0.1:8000/docs 只列主应用的路由；
# - 子应用文档 http://127.0.0.1:8000/subapi/docs 只列子应用的路由，
#   且路径都带 /subapi 前缀（靠 root_path 生成）。
# root_path 的显式用法见 18-behind-a-proxy。
