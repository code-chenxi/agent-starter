# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/35-request-body-limits/main.py
"""阶段 2 / 35-request-body-limits：给请求体设大小上限。

限制可以分三层设：整个应用、某个路由器、单个路径操作，越具体的优先。
算的是整个请求体（多文件、表单字段、multipart 编码开销都算），
URL 和请求头不算；分块发送、没带 Content-Length 也照样逐字节统计，
超了就停读并返回 413（前提是响应还没开始发）。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/35-request-body-limits/main.py`
"""

from typing import Annotated

from fastapi import APIRouter, FastAPI, Form, Request, UploadFile

# 应用级上限 1 MiB：普通 JSON 接口够用了。
# form_limits 是另一套表单解析限制，这里把文本字段数压到 5 个
# （默认 1000）；每项独立继承，只覆盖想改的那项即可。
app = FastAPI(max_body_size=1 * 1024 * 1024, form_limits={"max_fields": 5})

# 上传专用路由器单独放宽到 100 MiB，不用为了上传把全站上限都抬高。
uploads = APIRouter(prefix="/uploads", max_body_size=100 * 1024 * 1024)


@app.post("/items")
def create_item(item: dict):
    # 没单独设限制，吃应用级的 1 MiB。
    return item


@uploads.post("/")
def upload(file: UploadFile):
    # 吃路由器的 100 MiB。文件大了会从内存转存磁盘，但大小照样计入上限。
    return {"filename": file.filename, "size": file.size}


@uploads.post("/small", max_body_size=10 * 1024 * 1024)
def small_upload(file: UploadFile):
    # 单个接口再收紧到 10 MiB，覆盖路由器和应用两层。
    return {"filename": file.filename, "size": file.size}


app.include_router(uploads)

# 也可以在 include_router 时给路由器一个默认上限：
# 路由器自己没声明时用这个值，接口自己的声明仍然最优先。
legacy = APIRouter(prefix="/legacy")


@legacy.post("/echo")
def legacy_echo(item: dict):
    return item


app.include_router(legacy, max_body_size=2 * 1024 * 1024)


@app.post("/empty-only", max_body_size=0)
def empty_only():
    # 0 是特殊值：只允许空请求体。完全不设（None）则是继承上层，
    # 一路继承到应用都没有的话，就不限制；挂载的子应用同样继承父应用。
    return {"ok": True}


# 下面是 form_limits 的例子：它管表单解析的结构上限，超了返回 400，
# 和管总体积的 max_body_size（413）是两回事，可以叠加使用。
# 三个键：max_fields 文本字段数（默认 1000）、max_files 文件数（默认 1000）、
# max_part_size 单个文本字段字节数（默认 1 MiB，URL 编码表单连字段名一起算）。
@app.post("/notes")
async def create_note(text: Annotated[str, Form()]):
    # 字段数吃应用级的 max_fields=5。
    return {"size": len(text)}


@app.post(
    "/documents",
    form_limits={"max_part_size": 2 * 1024 * 1024},
    max_body_size=10 * 1024 * 1024,
)
async def create_document(text: Annotated[str, Form()]):
    # 只覆盖单字段大小，字段数仍继承应用级的 5。
    # 请求体上限也要一并放宽，否则应用级的 1 MiB 会先于表单限制触发 413，
    # 这个 2 MiB 的单字段上限永远轮不到。
    return {"size": len(text)}


@app.post("/notes-manual")
async def create_note_manual(request: Request):
    # 自己解析表单时，限制要传给第一次 request.form() 调用，
    # 解析结果会被 Starlette 缓存在这个请求上，后面再取不用重传。
    form = await request.form(max_fields=5, max_files=0, max_part_size=1024 * 1024)
    text = form.get("text", "")
    return {"size": len(str(text))}


# 两个容易踩的点：
# 1. 中间件若在选定接口之前就读请求体（比如 await request.body()），
#    那次读取受应用级上限约束——大上传可能还没到放宽的路由器就被拒。
#    中间件确实要读上传内容时，把应用级上限设够大，再给小接口单独收紧。
# 2. 接口自己流式读请求体时，可能在框架知道总大小之前就已开始运行；
#    像流式写临时文件这种，先读完确认没超限，再把文件正式发布出去。
