# 表单与文件（清单 阶段1 23-request-forms-and-files）

详细版。提炼版见 `../提炼版/23-request-forms-and-files.md`。
配套代码：`examples/stage1/23_request_forms_and_files.py`（TestClient 自测，直接运行；需 python-multipart）。
官方链接：https://fastapi.tiangolo.com/tutorial/request-forms-and-files/

## 学习目标

- 会写普通字段与文件同传的接口，声明与发送都正确。
- 理解一个请求一种编码的约束，知道复杂元数据的替代方案。
- 知道凭证不该放表单字段，正式鉴权走请求头。

## 1. 为什么普通字段也要写 Form

纯表单是 urlencoded 编码，纯文件是 multipart 编码。两者同传时只能选一种，答案是 multipart：它把请求体切成多个部分，普通字段是一部分、文件是一部分，各带字段名。
所以普通字段的声明仍是 `Form()`——它告诉框架「这个参数从请求体的表单部分取」，而不是查询串。漏写就会被当查询参数，传了也绑不上。
类比 Spring：`@RequestParam` 收普通字段、`MultipartFile` 收文件，同一请求里并存，机制完全对应。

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

## 3. 客户端发送

```python
client.post("/documents",
            data={"title": "季度报告", "token": "demo-token"},
            files={"file": ("report.txt", b"hello agent", "text/plain")})
```

- `data=` 放普通字段、`files=` 放文件，httpx/TestClient 自动拼 multipart 并生成边界符，不要手写 Content-Type（手写会缺 boundary 导致解析失败）。
- curl 对应 `-F title=季度报告 -F file=@report.txt`，每个 `-F` 是一个部分。
- 浏览器原生表单要写 `enctype="multipart/form-data"`，漏写时文件只传文件名不传内容，是经典坑。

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

## 本章自检

- [ ] 能写出字段 + 文件同传接口并用 data=/files= 正确发送。
- [ ] 能说清为什么不能混 JSON，以及两种替代方案的取舍。
- [ ] 知道 token 正式应放请求头而非表单。
- [ ] 运行示例，确认文档上传、相册多文件、缺文件 422 三处断言通过。

官方链接：https://fastapi.tiangolo.com/tutorial/request-forms-and-files/
