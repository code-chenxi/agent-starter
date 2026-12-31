# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/19-response-status-code/main.py
"""阶段 1-19 响应状态码：在装饰器里声明这个接口成功时返回几号状态码。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/19-response-status-code/main.py
"""

from http import HTTPStatus

from fastapi import FastAPI, status

app = FastAPI()


# status_code 是装饰器的参数，不是函数参数。
# 写 201 表示"已创建"，适合新建资源的 POST；不写默认 200。
# 这个码也会写进 OpenAPI 文档，调用方一眼能看到。
@app.post("/items/", status_code=201)
async def create_item(name: str):
    return {"name": name}


# 同一件事的另一种写法：用 status 里的具名常量代替裸数字，
# 好处是编辑器能自动补全、读代码不用背状态码表。
@app.post("/items/named/", status_code=status.HTTP_201_CREATED)
async def create_item_named(name: str):
    return {"name": name}


# status_code 也能收 IntEnum，比如标准库的 http.HTTPStatus。
@app.post("/items/enum/", status_code=HTTPStatus.CREATED)
async def create_item_enum(name: str):
    return {"name": name}


# 204 表示"无内容"：删除成功这类没有响应体的场景用它，
# 函数就不要再 return 数据了。
@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id: str):
    return None
