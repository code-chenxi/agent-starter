# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/02-path-params/main.py
"""阶段 1 / 02-path-params：路径参数。

覆盖文档的几组例子：无类型声明、带 int 类型（自动转换+校验）、
固定路径与参数路径的先后顺序、重复注册同一路径、Enum 预设值、
以及包含斜杠的路径参数（:path 转换器）。互相冲突的写法用不同路由共存。
"""

from enum import StrEnum

from fastapi import FastAPI

app = FastAPI()


# --- 无类型版：参数原样以字符串进来，不做转换也不校验 ---
# 文档原路径是 /items/{item_id}，与下面的 int 版冲突，故加前缀区分。
@app.get("/items-untyped/{item_id}")
async def read_item_untyped(item_id):
    # 没写类型注解时，item_id 永远是 str，哪怕传的是数字。
    return {"item_id": item_id}


# --- 带类型版：标注 int 后，框架负责把路径片段转成整数 ---
@app.get("/items/{item_id}")
async def read_item(item_id: int):
    # 传 /items/3 得到整数 3；传 /items/foo 转不了 int，
    # 框架直接返回 422 校验错误，函数根本不会被调用。
    # 类型信息同时会写进 OpenAPI 文档，/docs 里能看到参数类型。
    return {"item_id": item_id}


# --- 顺序很重要：固定路径必须写在参数路径前面 ---
@app.get("/users/me")
async def read_user_me():
    # 路由按注册顺序匹配，先声明 /users/me，
    # 它才不会被下面的 /users/{user_id} 当成 user_id="me" 吞掉。
    return {"user_id": "the current user"}


@app.get("/users/{user_id}")
async def read_user(user_id: str):
    return {"user_id": user_id}


# --- 重复注册同一路径：只有先注册的那个会生效 ---
@app.get("/users")
async def read_users():
    # 文档用这个例子说明：同路径同方法注册两次，第二个永远匹配不到。
    return ["Rick", "Morty"]


# 文档里第二个 read_users2 同样挂在 /users 上、实际不会被调用；
# 这里改挂到 /users-alt，让它也能被单独验证，逻辑保持原样。
@app.get("/users-alt")
async def read_users2():
    return ["Bean", "Elfo"]


# --- 预设值：用 StrEnum 把可选值限定死 ---
class ModelName(StrEnum):
    # 继承 StrEnum 后，成员本身就是字符串，序列化时直接输出其值。
    alexnet = "alexnet"
    resnet = "resnet"
    lenet = "lenet"


@app.get("/models/{model_name}")
async def get_model(model_name: ModelName):
    # 参数标注为枚举类后，只有三个预设值能通过校验，
    # 传别的值直接 422；文档里也会列出全部可选值。
    if model_name is ModelName.alexnet:
        # 比较枚举成员用 is，因为成员是单例对象。
        return {"model_name": model_name, "message": "Deep Learning FTW!"}

    if model_name.value == "lenet":
        # 需要原始字符串时取 .value。
        return {"model_name": model_name, "message": "LeCNN all the images"}

    # 返回枚举成员也没问题，框架会把它转成对应的字符串值。
    return {"model_name": model_name, "message": "Have some residuals"}


# --- 包含路径的路径参数：用 :path 转换器吃掉斜杠 ---
@app.get("/files/{file_path:path}")
async def read_file(file_path: str):
    # 普通参数只匹配一段（不含 /）；加上 :path 后，
    # /files/home/user/a.txt 里的 home/user/a.txt 会整体成为 file_path。
    # 注意这类参数在 OpenAPI 里没有标准表示法，文档生成可能不完整。
    return {"file_path": file_path}
