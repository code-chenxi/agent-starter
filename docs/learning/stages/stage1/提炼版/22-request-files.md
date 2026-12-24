# 文件上传

清单：[阶段1 22-request-files](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/request-files/

## 本节目标

- 能区分 `UploadFile` 与 `bytes` 两种接收方式并正确选型。
- 会写单文件、多文件、可选文件三种接口，客户端发送方式正确。
- 知道文件名与 content_type 不可信，大小限制要自己做。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- `UploadFile` 带 `filename`、`content_type` 和类文件对象，`await file.read()` 读内容；大文件可分块读，不必整份进内存。
- `Annotated[bytes, File()]` 把整个文件读进内存，只适合小文件，拿不到文件名和类型。
- **优先 `UploadFile`**：有元信息、能分块、底层是 spooled 临时文件，大文件不爆内存。
- 多文件：`files: list[UploadFile]`，客户端同名字段重复发送。
- 可选文件：`file: UploadFile | None = None`，不传时为 None，要先判空再读。
- 客户端发送：TestClient/httpx 用 `files={"file": ("notes.txt", b"...", "text/plain")}`，三元组是文件名、内容、MIME。
- **必须装 python-multipart**，和表单同一依赖，没装直接报错。
- `content_type` 与文件名都来自客户端，**不可信**：校验类型要看文件头魔数，落盘文件名要自己生成，防路径穿越。
- 大小限制框架不默认管：读的时候累计字节数，超限抛 413，别等整份读完才发现。

</details>

## 最小示例

```python
@app.post("/upload")
async def upload(file: UploadFile):
    content = await file.read()
    return {"filename": file.filename, "size": len(content)}

@app.post("/upload-many")
async def upload_many(files: list[UploadFile]):
    return [{"filename": f.filename} for f in files]
```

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

## 项目对照（agent-starter）

- Agent 将来支持「上传文档让它读」时，入口就是 `UploadFile`：读内容、切分、喂模型，文件名只作展示不作路径。
- 上传内容进模型前要限大小与类型，防超大文件把上下文和内存一起撑爆。
- 类比 Spring：`MultipartFile` 对应 `UploadFile`，`getOriginalFilename()` 同样不可信，处理原则一致。
- 示例用内存字节自测，不落盘；真实落盘要写到受控目录并生成随机文件名。

## 增补：一问一答（自测题）

1. `UploadFile` 和 `bytes` 怎么选？
   <details><summary>看答案</summary>
   默认 UploadFile（有元信息、可分块）；bytes 只适合确定很小的文件。
   </details>
2. 为什么不能直接用客户端传的 filename 拼落盘路径？
   <details><summary>看答案</summary>
   文件名可含 `../` 等路径穿越片段，且可与已有文件冲突，必须自己生成存储名。
   </details>
3. 多文件上传客户端怎么发？
   <details><summary>看答案</summary>
   同名字段重复发送，TestClient 用列表 of 三元组，字段名与参数名一致。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**文件上传默认用 UploadFile，bytes 只适合小文件**。大小、类型限制框架不做，必须自己校验。

## 延伸

下一节 23 讲文件与普通表单字段同传。
