# 文件上传（清单 阶段1 22-request-files）

提炼版。详细版见 `../详细版/22-request-files.md`。
配套代码：`examples/stage1/22_request_files.py`（TestClient 自测，内存文件不落盘；需 python-multipart）。
官方链接：https://fastapi.tiangolo.com/tutorial/request-files/

## 一句话

**文件上传走 `multipart/form-data` 编码，字段声明为 `UploadFile`（推荐）或 `bytes`（小文件）**，多文件用列表。

## 要点

- `UploadFile` 带 `filename`、`content_type` 和类文件对象，`await file.read()` 读内容；大文件可分块读，不必整份进内存。
- `Annotated[bytes, File()]` 把整个文件读进内存，只适合小文件，拿不到文件名和类型。
- **优先 `UploadFile`**：有元信息、能分块、底层是 spooled 临时文件，大文件不爆内存。
- 多文件：`files: list[UploadFile]`，客户端同名字段重复发送。
- 可选文件：`file: UploadFile | None = None`，不传时为 None，要先判空再读。
- 客户端发送：TestClient/httpx 用 `files={"file": ("notes.txt", b"...", "text/plain")}`，三元组是文件名、内容、MIME。
- **必须装 python-multipart**，和表单同一依赖，没装直接报错。
- `content_type` 与文件名都来自客户端，**不可信**：校验类型要看文件头魔数，落盘文件名要自己生成，防路径穿越。
- 大小限制框架不默认管：读的时候累计字节数，超限抛 413，别等整份读完才发现。

## 最小代码

```python
@app.post("/upload")
async def upload(file: UploadFile):
    content = await file.read()
    return {"filename": file.filename, "size": len(content)}

@app.post("/upload-many")
async def upload_many(files: list[UploadFile]):
    return [{"filename": f.filename} for f in files]
```

## 项目对照（agent-starter）

- Agent 将来支持「上传文档让它读」时，入口就是 `UploadFile`：读内容、切分、喂模型，文件名只作展示不作路径。
- 上传内容进模型前要限大小与类型，防超大文件把上下文和内存一起撑爆。
- 类比 Spring：`MultipartFile` 对应 `UploadFile`，`getOriginalFilename()` 同样不可信，处理原则一致。
- 示例用内存字节自测，不落盘；真实落盘要写到受控目录并生成随机文件名。

## 自测题

1. `UploadFile` 和 `bytes` 怎么选？
2. 为什么不能直接用客户端传的 filename 拼落盘路径？
3. 多文件上传客户端怎么发？

<details><summary>答案</summary>

1. 默认 UploadFile（有元信息、可分块）；bytes 只适合确定很小的文件。
2. 文件名可含 `../` 等路径穿越片段，且可与已有文件冲突，必须自己生成存储名。
3. 同名字段重复发送，TestClient 用列表 of 三元组，字段名与参数名一致。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/request-files/
下一节 23 讲文件与普通表单字段同传。
