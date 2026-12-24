# 文件上传

清单：[阶段1 22-request-files](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/request-files/

## 本节目标

- 能区分 `UploadFile` 与 `bytes` 两种接收方式并正确选型。
- 会写单文件、多文件、可选文件三种接口，客户端发送方式正确。
- 知道文件名与 content_type 不可信，大小限制要自己做。

## 核心要点速览

- `UploadFile` 带 `filename`、`content_type` 和类文件对象，`await file.read()` 读内容；大文件可分块读，不必整份进内存。
- `Annotated[bytes, File()]` 把整个文件读进内存，只适合小文件，拿不到文件名和类型。
- **优先 `UploadFile`**：有元信息、能分块、底层是 spooled 临时文件，大文件不爆内存。
- 多文件：`files: list[UploadFile]`，客户端同名字段重复发送。
- 可选文件：`file: UploadFile | None = None`，不传时为 None，要先判空再读。
- 客户端发送：TestClient/httpx 用 `files={"file": ("notes.txt", b"...", "text/plain")}`，三元组是文件名、内容、MIME。
- **必须装 python-multipart**，和表单同一依赖，没装直接报错。
- `content_type` 与文件名都来自客户端，**不可信**：校验类型要看文件头魔数，落盘文件名要自己生成，防路径穿越。
- 大小限制框架不默认管：读的时候累计字节数，超限抛 413，别等整份读完才发现。

## 1. 编码：multipart/form-data

文件是二进制，塞不进 urlencoded 表单的键值串，所以上传用 `multipart/form-data`：请求体被边界符切成多个部分，每部分带自己的字段名、文件名、Content-Type。
浏览器 `<input type="file">`、httpx 的 `files=`、curl 的 `-F` 都是这种编码。解析依赖 **python-multipart**，没装接口直接报错。
类比 Spring：`MultipartFile` 就是同一机制，FastAPI 的对应物是 `UploadFile`。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&quot;/files/&quot;)<br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">async def</span> create_file(file: <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Annotated[bytes, File()]</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;file_size&quot;: len(file)}<br>
<br>
@app.post(&quot;/uploadfile/&quot;)<br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">async def</span> create_upload_file(<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">file: UploadFile</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;filename&quot;: file.filename}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">bytes + File()</b>：官方：小文件直接读进内存，文件大了会爆内存</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">UploadFile</b>：官方默认选择：流式存临时文件，有 filename/content_type/file 属性</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">async def</b>：读文件用 await file.read()，不阻塞事件循环</span></div>
</div>
</div>

**问**：`UploadFile` 和 `bytes` 怎么选？

<details><summary>看答案</summary>
默认 UploadFile（有元信息、可分块）；bytes 只适合确定很小的文件。
</details>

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

**问**：为什么不能直接用客户端传的 filename 拼落盘路径？

<details><summary>看答案</summary>
文件名可含 `../` 等路径穿越片段，且可与已有文件冲突，必须自己生成存储名。
</details>

## 3. bytes：只适合小文件

```python
@app.post("/upload-bytes")
def upload_bytes(file: Annotated[bytes, File()]):
    return {"size": len(file)}
```

整个文件直接进内存，拿不到文件名与类型。只适合确定很小的场景（小配置文件、头像缩略图）。**拿不准就用 UploadFile**，bytes 的唯一优势是少写一行 read。

**问**：多文件上传客户端怎么发？

<details><summary>看答案</summary>
同名字段重复发送，TestClient 用列表 of 三元组，字段名与参数名一致。
</details>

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

## 总结

一句话：**文件上传默认用 UploadFile，bytes 只适合小文件**。大小、类型限制框架不做，必须自己校验。

## 本章自检

- [ ] 能说清 UploadFile 与 bytes 的选型标准。
- [ ] 能写单文件、多文件、可选文件接口并用 files= 正确发送。
- [ ] 能列出文件名、content_type、大小三处不可信点及对策。
- [ ] 运行示例，确认四处断言通过。
