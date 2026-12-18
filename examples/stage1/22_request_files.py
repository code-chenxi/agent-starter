"""清单 阶段1 22-request-files：文件上传（UploadFile / bytes / 多文件）。
运行：.venv-learning/bin/python examples/stage1/22_request_files.py
依赖：python-multipart。示例用内存文件，不落盘。
"""
from typing import Annotated

from fastapi import FastAPI, File, UploadFile
from fastapi.testclient import TestClient

app = FastAPI(title="files demo")


# UploadFile：带 filename/content_type，内容是类文件对象，可分块读，适合大文件
@app.post("/upload")
async def upload(file: UploadFile):
    content = await file.read()  # 小文件可整读；大文件应分块 await file.read(1024)
    return {"filename": file.filename, "content_type": file.content_type,
            "size": len(content), "text": content.decode("utf-8", "replace")}


# bytes：整个文件直接读进内存，只适合小文件（如小图片、配置文件）
@app.post("/upload-bytes")
def upload_bytes(file: Annotated[bytes, File()]):
    return {"size": len(file)}


# 多文件：list[UploadFile]，客户端用同名字段重复发送
@app.post("/upload-many")
async def upload_many(files: list[UploadFile]):
    result = []
    for f in files:
        data = await f.read()
        result.append({"filename": f.filename, "size": len(data)})
    return result


# 可选文件：不传也能调
@app.post("/upload-optional")
async def upload_optional(file: UploadFile | None = None):
    if file is None:
        return {"filename": None}
    return {"filename": file.filename}


if __name__ == "__main__":
    client = TestClient(app)
    # files= 的值是 (文件名, 内容字节, MIME 类型) 三元组
    r = client.post("/upload", files={
        "file": ("notes.txt", "你好 Agent".encode(), "text/plain")})
    print("POST /upload ->", r.status_code, r.json())
    assert r.json()["filename"] == "notes.txt" and r.json()["text"] == "你好 Agent"

    r = client.post("/upload-bytes", files={"file": ("a.bin", b"12345")})
    print("POST /upload-bytes ->", r.status_code, r.json())
    assert r.json() == {"size": 5}

    r = client.post("/upload-many", files=[
        ("files", ("a.txt", b"aa", "text/plain")),
        ("files", ("b.txt", b"bbb", "text/plain"))])
    print("POST /upload-many ->", r.status_code, r.json())
    assert r.json() == [{"filename": "a.txt", "size": 2},
                        {"filename": "b.txt", "size": 3}]

    r = client.post("/upload-optional")
    print("POST /upload-optional (不传) ->", r.status_code, r.json())
    assert r.json() == {"filename": None}
    print("OK 22-request-files")
