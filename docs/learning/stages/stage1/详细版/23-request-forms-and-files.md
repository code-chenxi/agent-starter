# 表单与文件

清单：[阶段1 23-request-forms-and-files](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/request-forms-and-files/

## 本节目标

- 会写普通字段与文件同传的接口，声明与发送都正确。
- 理解一个请求一种编码的约束，知道复杂元数据的替代方案。
- 知道凭证不该放表单字段，正式鉴权走请求头。

## 核心要点速览

- 只要请求里有文件，整个请求就是 multipart，普通字段也随之变成表单字段，声明必须写 `Form()`。
- 典型组合：标题 + token + 文件；或相册名 + 多张照片（`list[UploadFile]`）。
- **不能同时收 JSON 请求体**：一个请求只有一种编码，结构化元数据要么拆成表单字段，要么把 JSON 序列化成一个字符串字段再解析（下策）。
- 普通字段校验照常：`Form(min_length=1)`、类型转换、默认值都可用，失败 422。
- 客户端发送：TestClient/httpx 用 `data=` 放普通字段、`files=` 放文件，库自动拼 multipart 与边界符。
- 缺文件或缺必填字段都 422，哪部分缺就报哪部分，排查先看 detail 里的字段名。
- 字段顺序不重要，靠字段名匹配；同名多文件靠重复字段名。
- token 这类敏感字段放表单只是演示，正式鉴权应放请求头（34 节安全总览），别把凭证塞进请求体到处留痕。
- 依赖仍是 python-multipart，与纯表单、纯文件同一套解析。

## 1. 为什么普通字段也要写 Form

纯表单是 urlencoded 编码，纯文件是 multipart 编码。两者同传时只能选一种，答案是 multipart：它把请求体切成多个部分，普通字段是一部分、文件是一部分，各带字段名。
所以普通字段的声明仍是 `Form()`——它告诉框架「这个参数从请求体的表单部分取」，而不是查询串。漏写就会被当查询参数，传了也绑不上。
类比 Spring：`@RequestParam` 收普通字段、`MultipartFile` 收文件，同一请求里并存，机制完全对应。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&quot;/documents&quot;)<br>
async def create_document(<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">title: Annotated[str, Form()]</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">file: UploadFile</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;title&quot;: title, &quot;filename&quot;: file.filename}<br>
# 客户端: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">data={&quot;title&quot;: &quot;...&quot;}, files=</span>{&quot;file&quot;: (...)}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Form() 不能省</b>：官方：和文件一起传时，普通字段也必须写 Form()，否则当查询参数</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">UploadFile</b>：文件字段走 multipart/form-data 编码</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">data + files</b>：客户端表单字段放 data、文件放 files，不能混 JSON</span></div>
</div>
</div>

**问**：有文件时普通字段为什么必须写 `Form()`？

<details><summary>看答案</summary>
编码已是 multipart，普通字段是其中的表单部分，不写 Form 会被当查询参数绑不上。
</details>

## 2. 典型写法

```python
@app.post("/documents")
async def create_document(
    title: Annotated[str, Form(min_length=1)],
    token: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
):
    content = await file.read()
    return {"title": title, "token_len": len(token),
            "filename": file.filename, "size": len(content)}
```

- 普通字段校验与纯表单一致：长度、范围、默认值、类型转换都可用。
- 文件字段写 `Annotated[UploadFile, File()]` 或直接 `file: UploadFile` 都行；多文件用 `list[UploadFile]`（示例 `/albums`）。
- 字段顺序无关，靠名字匹配；缺必填字段或缺文件都 422，detail 里指明缺哪个。
- 解析依赖 python-multipart，与前两节相同。

**问**：能在一个请求里同时收 JSON 体和文件吗？替代方案是什么？

<details><summary>看答案</summary>
不能，一个请求一种编码；元数据拆表单字段，或先 JSON 建任务再传文件。
</details>

## 3. 客户端发送

```python
client.post("/documents",
            data={"title": "季度报告", "token": "demo-token"},
            files={"file": ("report.txt", b"hello agent", "text/plain")})
```

- `data=` 放普通字段、`files=` 放文件，httpx/TestClient 自动拼 multipart 并生成边界符，不要手写 Content-Type（手写会缺 boundary 导致解析失败）。
- curl 对应 `-F title=季度报告 -F file=@report.txt`，每个 `-F` 是一个部分。
- 浏览器原生表单要写 `enctype="multipart/form-data"`，漏写时文件只传文件名不传内容，是经典坑。

**问**：客户端用 httpx/TestClient 怎么同时发字段和文件？

<details><summary>看答案</summary>
`data=` 放普通字段、`files=` 放文件，库自动拼 multipart。
</details>

## 4. 不能混 JSON，以及替代方案

一个请求只有一种 Content-Type，所以「JSON 请求体 + 文件」同传做不到。元数据复杂时的选择：

- **拆扁平字段**：选项不多时拆成多个 `Form()` 字段，最简单，文档也清楚。
- **JSON 字符串字段**：把元数据序列化成一个表单字段再 `json.loads` + 模型校验。能用但文档里看不出结构，校验错误也不友好，属于下策。
- **两步走**：先 `POST` JSON 创建任务拿到 id，再 `POST /tasks/{id}/file` 传文件。结构最干净，大文件失败重传也不必重建任务，正式产品优先这个。

判断标准：元数据扁平且少 → 同传；嵌套或字段多 → 两步走。

## 5. 凭证放哪

示例里 `token` 作为表单字段只是演示同传机制。正式做法是凭证放请求头 `Authorization: Bearer ...`（34 节起的安全章节），原因：请求体更容易被日志、代理、错误报告记录，凭证混在里面留痕面更大；且请求头鉴权能用依赖统一处理（28 节），不必每个接口重复声明 token 字段。

## 6. 落到 agent-starter

- 「上传文档 + 提问」接口：`question: Form()` + `file: UploadFile` 同传，一次请求带齐，适合演示与小工具形态。
- 若之后加模型选项、温度、工具开关等一堆配置，改两步走：先 JSON 建会话/任务，再传文件，避免表单字段膨胀。
- 文件侧规则不变：限大小、验类型、落盘名自生成、内容进 prompt 前防注入。

## 7. 常见坑

- **普通字段漏写 Form()**：被当查询参数，绑不上还不报错到点子上。
- **手写 Content-Type: multipart/form-data**：缺 boundary 参数，服务端解析不出部分；让客户端库自动生成。
- **浏览器表单漏 enctype**：只传文件名，服务端收到空文件或 422。
- **想同传 JSON 体**：编码冲突，改拆字段或两步走。
- **凭证塞表单字段**：演示可以，正式走 Authorization 头。

## 8. 与纯表单、纯文件的对照

| 形态 | 编码 | 普通字段 | 文件字段 |
| --- | --- | --- | --- |
| 纯表单（20/21） | urlencoded | `Form()` | 无 |
| 纯文件（22） | multipart | 无 | `UploadFile` |
| 同传（本节） | multipart | `Form()` | `UploadFile` |

三者解析都靠 python-multipart；区别只在编码与声明。看到接口里有 `UploadFile`，就知道整个请求是 multipart，普通字段必然是 `Form()`。

## 总结

一句话：**表单+文件同请求走 multipart，普通字段必须写 Form()**。不能混 JSON 体，凭证别放表单字段。

## 本章自检

- [ ] 能写出字段 + 文件同传接口并用 data=/files= 正确发送。
- [ ] 能说清为什么不能混 JSON，以及两种替代方案的取舍。
- [ ] 知道 token 正式应放请求头而非表单。
- [ ] 运行示例，确认文档上传、相册多文件、缺文件 422 三处断言通过。
