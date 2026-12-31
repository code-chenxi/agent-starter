# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/37-editor-support/main.py
"""阶段 2 / 37-editor-support：编辑器里的 FastAPI 扩展。

这一节纯讲工具、没有代码，所以这里只放一个最小演示应用，
方便装上扩展后拿它试路径操作浏览器和路由搜索。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/37-editor-support/main.py`
"""

from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

# 官方扩展由 FastAPI Labs 发布，在 VS Code 或 Cursor 的扩展面板里
# 搜 "FastAPI" 即可安装，浏览器版编辑器 vscode.dev / github.dev 也能用。
#
# 它怎么找到你的应用：默认扫描工作区里实例化了 FastAPI() 的文件，
# 像本文件这样写就能被自动发现。结构特殊发现不了时，
# 在 pyproject.toml 的 [tool.fastapi] 里配 entryPoint，
# 或在 VS Code 设置里填 fastapi.entryPoint，值用模块表示法，
# 例如 "myapp.main:app"。（本练习不动 ai-lab 的 pyproject.toml。）
#
# 装好后能用的功能：
# - 路径操作资源管理器：侧边栏树状列出所有路由和 router，点一下跳定义。
# - 路由搜索：Ctrl+Shift+E（macOS 是 Cmd+Shift+E），按路径/方法/名字搜。
# - CodeLens：测试里 client.get('/items') 这类调用上方有可点链接，
#   直达对应的路径操作，在测试和实现之间来回跳（见文件末尾的测试）。
# - 一键部署到 FastAPI Cloud，并实时看云端应用日志（可按级别过滤、搜文本）。
# 想先逛一圈：命令面板（Ctrl+Shift+P）选 "Welcome: Open walkthrough..."，
# 再选 "Get started with FastAPI" 演练。
# 给 AI 编程智能体装官方技能是下一节（38-ai-development）的事。


class Item(BaseModel):
    name: str
    price: float


app = FastAPI()

# 故意用一个 router 分组，这样在资源管理器里能看到
# app 下挂着 items 分组、分组下再挂两个路径操作的树形结构。
items_router = APIRouter(prefix="/items", tags=["items"])


@items_router.get("/")
def list_items():
    return [{"name": "Plumbus", "price": 3}]


@items_router.post("/")
def create_item(item: Item):
    return item


app.include_router(items_router)


@app.get("/users/")
def list_users():
    # 再留一个 router 之外的接口，对照它在树里的位置。
    return [{"username": "johndoe"}]


# 下面这段是给 CodeLens 演示的：client.get('/items/') 上方会出现链接，
# 点它就能跳到上面 list_items 的定义。函数名以 test_ 开头，可被 pytest 收集。
client = TestClient(app)


def test_list_items():
    response = client.get("/items/")
    assert response.status_code == 200
    assert response.json() == [{"name": "Plumbus", "price": 3}]
