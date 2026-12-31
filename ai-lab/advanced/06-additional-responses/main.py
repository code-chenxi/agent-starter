# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/06-additional-responses/main.py
"""阶段 2 / 06-additional-responses：在 OpenAPI 里声明额外响应。

直接返回 JSONResponse 给出的额外状态码默认不进文档；
用装饰器的 responses 参数把它们声明出来，文档里才看得到。
但声明只是写文档，运行时仍要自己直接返回对应的 Response。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/06-additional-responses/main.py`
"""

import base64
import os
import tempfile

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

app = FastAPI()


# 主响应模型和额外响应模型：404 时回的不是 Item，而是 Message。
class Item(BaseModel):
    id: str
    value: str


class Message(BaseModel):
    message: str


# 文档里图片接口直接返回仓库里的 image.png，这里没有这个文件，
# 就在临时目录生成一张 1x1 的占位 PNG，让接口真的能跑通；
# 真实项目里把路径换成你自己的图片文件即可。
_image_fd, image_path = tempfile.mkstemp(suffix=".png", prefix="item-image-")
with os.fdopen(_image_fd, "wb") as _image_file:
    _image_file.write(
        base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8Xw8AAwMCAO+ip1sAAAAASUVORK5CYII="
        )
    )


# 声明带模型的额外响应：responses 是个 dict，键是状态码，
# 值里用 model 键挂 Pydantic 模型，框架会把它的 JSON Schema 放进 OpenAPI。
# 运行时找到就正常 return（走 response_model），找不到必须自己
# 直接返回 JSONResponse 并写明 404，声明本身不会替你发响应。
@app.get("/items/{item_id}", response_model=Item, responses={404: {"model": Message}})
async def read_item(item_id: str):
    if item_id == "foo":
        return {"id": "foo", "value": "there goes my hero"}
    return JSONResponse(status_code=404, content={"message": "Item not found"})


# 同一个主状态码也能声明额外媒体类型：这里 200 既可能回 JSON 的 Item，
# 也可能回一张 PNG。responses 里给 200 加 content 并写明 image/png，
# description 说明两种返回；真要发图片时仍得自己直接返回 FileResponse。
@app.get(
    "/items-with-image/{item_id}",
    response_model=Item,
    responses={
        200: {
            "content": {"image/png": {}},
            "description": "Return the JSON item or an image.",
        }
    },
)
async def read_item_with_image(item_id: str, img: bool | None = None):
    if img:
        return FileResponse(image_path, media_type="image/png")
    else:
        return {"id": "foo", "value": "there goes my hero"}


# 组合信息：response_model、默认状态码和 responses 可以叠着用，
# 框架会把 responses 里的附加信息和模型生成的 Schema 合并进文档。
# 这里 404 带模型加自定义描述，200 保留模型的同时补了一个 example 示例。
@app.get(
    "/items-combined/{item_id}",
    response_model=Item,
    responses={
        404: {"model": Message, "description": "The item was not found"},
        200: {
            "description": "Item requested by ID",
            "content": {
                "application/json": {
                    "example": {"id": "bar", "value": "The bar tenders"}
                }
            },
        },
    },
)
async def read_item_combined(item_id: str):
    if item_id == "foo":
        return {"id": "foo", "value": "there goes my hero"}
    else:
        return JSONResponse(status_code=404, content={"message": "Item not found"})


# 预备知识：dict 解包。{**old_dict, "new key": ...} 会生成一个新 dict，
# 先铺开旧 dict 的全部键值，再叠上新写的键（同名时后写的赢）。
old_dict = {
    "old key": "old value",
    "second old key": "second old value",
}
new_dict = {**old_dict, "new key": "new value"}


# 把解包用在 responses 上：先定义一份很多接口共用的预定义响应，
# 每个接口再用 {**predefined_responses, 200: {...}} 叠加自己的那份，
# 不用每个接口把 404/302/403 重抄一遍。
predefined_responses = {
    404: {"description": "Item not found"},
    302: {"description": "The item was moved"},
    403: {"description": "Not enough privileges"},
}


@app.get(
    "/items-predefined/{item_id}",
    response_model=Item,
    responses={**predefined_responses, 200: {"content": {"image/png": {}}}},
)
async def read_item_predefined(item_id: str, img: bool | None = None):
    if img:
        return FileResponse(image_path, media_type="image/png")
    else:
        return {"id": "foo", "value": "there goes my hero"}
