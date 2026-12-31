# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/22-request-files/main.py
"""阶段 1-22 文件上传：bytes 读进内存，UploadFile 拿到文件对象。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/22-request-files/main.py
打开根路径 / 有现成的上传表单可以点着试。
"""

from typing import Annotated

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse

app = FastAPI()


# 写法一：类型 bytes + File()，文件内容整个读进内存。
# 简单，但大文件会吃内存，只适合小文件。
@app.post("/files/")
async def create_file(file: Annotated[bytes, File()]):
    return {"file_size": len(file)}


# 写法二：类型 UploadFile，不用写 File()。
# 它用临时文件承接内容（小文件在内存、大了落磁盘），
# 还能拿到 filename、content_type 等元数据。
@app.post("/uploadfile/")
async def create_upload_file(file: UploadFile):
    return {"filename": file.filename, "content_type": file.content_type}


# UploadFile 的 async 方法演示：read 读内容、seek 回到开头再读、
# write 往临时文件里追加、close 关闭。用完记得关。
@app.post("/uploadfile/read/")
async def read_upload_file(file: UploadFile):
    contents = await file.read()
    # 读完指针在末尾，想再读一遍先 seek(0) 回到开头。
    await file.seek(0)
    first_bytes = await file.read(10)
    await file.close()
    return {"size": len(contents), "first_10_bytes": first_bytes.decode(errors="replace")}


# 普通 def 接口里没有 await，就直接用 file.file 这个同步文件对象读。
@app.post("/uploadfile/read-sync/")
def read_upload_file_sync(file: UploadFile):
    contents = file.file.read()
    return {"filename": file.filename, "size": len(contents)}


# 可选文件：类型加 | None、默认值 None，没传文件也不报错。
# 注意浏览器表单没选文件时会发一个空文件字段，这里用真值判断兜住。
@app.post("/files/optional/")
async def create_file_optional(file: Annotated[bytes | None, File()] = None):
    if not file:
        return {"message": "No file sent"}
    return {"file_size": len(file)}


@app.post("/uploadfile/optional/")
async def create_upload_file_optional(file: UploadFile | None = None):
    if not file:
        return {"message": "No upload file sent"}
    return {"filename": file.filename}


# 给文件参数加说明文字，会出现在 /docs 里。
@app.post("/files/described/")
async def create_file_described(
    file: Annotated[bytes, File(description="A file read as bytes")],
):
    return {"file_size": len(file)}


@app.post("/uploadfile/described/")
async def create_upload_file_described(
    file: Annotated[UploadFile, File(description="A file read as UploadFile")],
):
    return {"filename": file.filename}


# 多文件：类型写 list，同名字段的多个文件会被收成列表。
@app.post("/files/multiple/")
async def create_files(files: Annotated[list[bytes], File()]):
    return {"file_sizes": [len(file) for file in files]}


@app.post("/uploadfiles/multiple/")
async def create_upload_files(files: list[UploadFile]):
    return {"filenames": [file.filename for file in files]}


# 多文件 + 说明文字的版本。
@app.post("/files/multiple-described/")
async def create_files_described(
    files: Annotated[list[bytes], File(description="Multiple files as bytes")],
):
    return {"file_sizes": [len(file) for file in files]}


@app.post("/uploadfiles/multiple-described/")
async def create_upload_files_described(
    files: Annotated[
        list[UploadFile], File(description="Multiple files as UploadFile")
    ],
):
    return {"filenames": [file.filename for file in files]}


# 一个最简上传页面：两个表单分别打到多文件接口，
# enctype 必须是 multipart/form-data，input 加 multiple 才能多选。
@app.get("/")
async def main():
    content = """
<form action="/files/multiple/" enctype="multipart/form-data" method="post">
<input name="files" type="file" multiple>
<input type="submit">
</form>
<form action="/uploadfiles/multiple/" enctype="multipart/form-data" method="post">
<input name="files" type="file" multiple>
<input type="submit">
</form>
    """
    return HTMLResponse(content=content)
