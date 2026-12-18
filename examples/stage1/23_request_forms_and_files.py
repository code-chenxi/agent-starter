"""清单 阶段1 23-request-forms-and-files：表单与文件同传（multipart/form-data）。
运行：.venv-learning/bin/python examples/stage1/23_request_forms_and_files.py
依赖：python-multipart。
"""
from typing import Annotated

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.testclient import TestClient

app = FastAPI(title="forms-and-files demo")


# 只要有文件，编码就必须是 multipart/form-data，普通字段用 Form()、文件用 File()
@app.post("/documents")
async def create_document(
    title: Annotated[str, Form(min_length=1)],
    token: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
):
    content = await file.read()
    return {"title": title, "token_len": len(token),
            "filename": file.filename, "size": len(content)}


# 多个普通字段 + 多个文件同样成立
@app.post("/albums")
async def create_album(
    name: Annotated[str, Form()],
    photos: Annotated[list[UploadFile], File()],
):
    return {"name": name,
            "photos": [p.filename for p in photos]}


if __name__ == "__main__":
    client = TestClient(app)
    # data= 放普通字段，files= 放文件，TestClient 自动拼 multipart
    r = client.post(
        "/documents",
        data={"title": "季度报告", "token": "demo-token"},
        files={"file": ("report.txt", b"hello agent", "text/plain")})
    print("POST /documents ->", r.status_code, r.json())
    assert r.json() == {"title": "季度报告", "token_len": 10,
                        "filename": "report.txt", "size": 11}

    r = client.post(
        "/albums", data={"name": "旅行"},
        files=[("photos", ("1.jpg", b"x", "image/jpeg")),
               ("photos", ("2.jpg", b"yy", "image/jpeg"))])
    print("POST /albums ->", r.status_code, r.json())
    assert r.json() == {"name": "旅行", "photos": ["1.jpg", "2.jpg"]}

    # 缺文件字段 -> 422，普通字段传对了也没用
    r = client.post("/documents", data={"title": "x", "token": "t"})
    print("POST /documents 缺文件 ->", r.status_code)
    assert r.status_code == 422
    print("OK 23-request-forms-and-files")
