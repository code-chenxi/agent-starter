# 文件上传（清单 阶段1 22-request-files）

详细版。提炼版见 `../提炼版/22-request-files.md`。
配套代码：`examples/stage1/22_request_files.py`（TestClient 自测，内存文件不落盘；需 python-multipart）。
官方链接：https://fastapi.tiangolo.com/tutorial/request-files/

## 学习目标

- 能区分 `UploadFile` 与 `bytes` 两种接收方式并正确选型。
- 会写单文件、多文件、可选文件三种接口，客户端发送方式正确。
- 知道文件名与 content_type 不可信，大小限制要自己做。

## 1. 编码：multipart/form-data

文件是二进制，塞不进 urlencoded 表单的键值串，所以上传用 `multipart/form-data`：请求体被边界符切成多个部分，每部分带自己的字段名、文件名、Content-Type。
浏览器 `<input type="file">`、httpx 的 `files=`、curl 的 `-F` 都是这种编码。解析依赖 **python-multipart**，没装接口直接报错。
类比 Spring：`MultipartFile` 就是同一机制，FastAPI 的对应物是 `UploadFile`。

## 2. UploadFile：默认选择

```python
@app.post("/upload")
async def upload(file: UploadFile):
    content = await file.read()
    return {"filename": file.filename, "content_type": file.content_type,
            "size": len(content)}
```

- `file.filename`、`file.content_type` 是客户端声明的元信息；`file.file` 是底层类文件对象。
- `await file.read()` 读全部；大文件分块 `await file.read(1024 * 1024)` 循环读，边读边写盘或边算哈希。
- 底层是 spooled 临时文件：小文件在内存、大文件落临时盘，不会整份压内存。
- 接口函数用 `async def` 才能 `await`；同步函数里可用 `file.file.read()`，但会阻塞事件循环，大文件别这么写。
- 读完想重读要 `await file.seek(0)`，文件指针不会自动回头。

## 3. bytes：只适合小文件

```python
@app.post("/upload-bytes")
def upload_bytes(file: Annotated[bytes, File()]):
    return {"size": len(file)}
```

整个文件直接进内存，拿不到文件名与类型。只适合确定很小的场景（小配置文件、头像缩略图）。**拿不准就用 UploadFile**，bytes 的唯一优势是少写一行 read。

## 4. 多文件与可选文件

```python
@app.post("/upload-many")
async def upload_many(files: list[UploadFile]):
    result = []
    for f in files:
        data = await f.read()
        result.append({"filename": f.filename, "size": len(data)})
    return result

@app.post("/upload-optional")
async def upload_optional(file: UploadFile | None = None):
    if file is None:
        return {"filename": None}
    return {"filename": file.filename}
```

- 多文件客户端同名字段重复发送：TestClient 用 `files=[("files", (...)), ("files", (...))]` 列表形式。
- 可选文件给默认值 None，**先判空再读**；注意浏览器没选文件时可能传一个空文件名部分，要一并判断。
- 文件字段名必须与参数名一致，对不上必填文件报 422。

## 5. 安全与限制（必须自己做）

框架只负责解析，不负责把关：

- **文件名不可信**：可含 `../../etc/...` 路径穿越，也可覆盖已有文件。落盘名自己生成（如 UUID + 白名单后缀），原名只存数据库作展示。
- **content_type 不可信**：客户端随便声明。校验真实类型看文件头魔数或用专门库，别按声明放行可执行内容。
- **大小要限**：分块读时累计字节，超限抛 413 并停止读取；等整份读完再判断已经晚了。
- **数量要限**：多文件接口限制个数，防一次传几千个小文件打爆处理。
- 上传目录不要放在可被 Web 直接访问并执行脚本的位置，下载走受控接口。

## 6. 落到 agent-starter

- Agent 支持「上传文档让它读」时：`UploadFile` 收文件 → 限大小/类型 → 解码文本 → 切分后喂模型；超限或类型不对回明确错误码，不要让模型去猜。
- 上传内容是不可信输入，拼进 prompt 前注意提示注入风险，至少把文档内容与系统指令分段隔离。
- 示例用内存字节自测不落盘；项目里真落盘按上面规则生成存储名。

## 7. 常见坑

- **忘装 python-multipart**：报错不直观，先查依赖。
- **同步函数里 await**：`def` 接口不能 await，要么改 `async def`，要么用 `file.file` 同步读（小文件）。
- **读两次第二次为空**：指针在末尾，先 `seek(0)`。
- **直接用原文件名落盘**：路径穿越与覆盖风险，见上。
- **不设大小限制**：一个超大文件就能打满磁盘或内存。

## 本章自检

- [ ] 能说清 UploadFile 与 bytes 的选型标准。
- [ ] 能写单文件、多文件、可选文件接口并用 files= 正确发送。
- [ ] 能列出文件名、content_type、大小三处不可信点及对策。
- [ ] 运行示例，确认四处断言通过。

官方链接：https://fastapi.tiangolo.com/tutorial/request-files/
