# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/23-request-forms-and-files/main.py
"""阶段 1-23 表单与文件：同一个请求里既有普通表单字段又有文件。

运行（在 ai-lab 目录下）：uv run fastapi dev tutorial/23-request-forms-and-files/main.py
"""

from typing import Annotated

from fastapi import FastAPI, File, Form, UploadFile

app = FastAPI()


# 带文件时请求编码是 multipart/form-data，普通字段和文件都在里面：
# 文件字段用 File() 标、普通字段用 Form() 标，框架按标注分别取。
# bytes 写法把文件内容整个读进内存；UploadFile 写法拿到的是文件对象，
# 还能读 filename、content_type 等元数据。
@app.post("/files/")
async def create_file(
    file: Annotated[bytes, File()],
    fileb: Annotated[UploadFile, File()],
    token: Annotated[str, Form()],
):
    return {
        "file_size": len(file),
        "token": token,
        "fileb_content_type": fileb.content_type,
    }
