# 表单与文件

清单：[阶段1 23-request-forms-and-files](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/request-forms-and-files/

## 本节目标

- 会写普通字段与文件同传的接口，声明与发送都正确。
- 理解一个请求一种编码的约束，知道复杂元数据的替代方案。
- 知道凭证不该放表单字段，正式鉴权走请求头。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 只要请求里有文件，整个请求就是 multipart，普通字段也随之变成表单字段，声明必须写 `Form()`。
- 典型组合：标题 + token + 文件；或相册名 + 多张照片（`list[UploadFile]`）。
- **不能同时收 JSON 请求体**：一个请求只有一种编码，结构化元数据要么拆成表单字段，要么把 JSON 序列化成一个字符串字段再解析（下策）。
- 普通字段校验照常：`Form(min_length=1)`、类型转换、默认值都可用，失败 422。
- 客户端发送：TestClient/httpx 用 `data=` 放普通字段、`files=` 放文件，库自动拼 multipart 与边界符。
- 缺文件或缺必填字段都 422，哪部分缺就报哪部分，排查先看 detail 里的字段名。
- 字段顺序不重要，靠字段名匹配；同名多文件靠重复字段名。
- token 这类敏感字段放表单只是演示，正式鉴权应放请求头（34 节安全总览），别把凭证塞进请求体到处留痕。
- 依赖仍是 python-multipart，与纯表单、纯文件同一套解析。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

FastAPI 支持同时使用 `File` 和 `Form` 定义文件和表单字段。

> **注意：注意**
>
>
> 接收上传的文件和/或表单数据，首先安装 [`python-multipart`](https://github.com/Kludex/python-multipart)。
>
> 将它添加到你的项目中：
>
> ```console
> $ uv add python-multipart
> ```
>

### 导入 `File` 与 `Form` { #import-file-and-form }

```python
from typing import Annotated

from fastapi import FastAPI, File, Form, UploadFile

app = FastAPI()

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
```

### 定义 `File` 与 `Form` 参数 { #define-file-and-form-parameters }

创建文件和表单参数的方式与 `Body` 和 `Query` 一样：

```python
from typing import Annotated

from fastapi import FastAPI, File, Form, UploadFile

app = FastAPI()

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
```

文件和表单字段作为表单数据上传与接收。

并且你可以将部分文件声明为 `bytes`，将部分文件声明为 `UploadFile`。

> **警告：警告**
>
>
> 可在一个*路径操作*中声明多个 `File` 与 `Form` 参数，但不能同时声明要接收 JSON 的 `Body` 字段。因为此时请求体的编码为 `multipart/form-data`，不是 `application/json`。
>
> 这不是 **FastAPI** 的问题，而是 HTTP 协议的规定。
>

### 小结 { #recap }

在同一个请求中接收数据和文件时，应同时使用 `File` 和 `Form`。

## 增补：标注图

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

## 增补：一问一答

**问**：有文件时普通字段为什么必须写 `Form()`？

<details><summary>看答案</summary>
编码已是 multipart，普通字段是其中的表单部分，不写 Form 会被当查询参数绑不上。
</details>

**问**：能在一个请求里同时收 JSON 体和文件吗？替代方案是什么？

<details><summary>看答案</summary>
不能，一个请求一种编码；元数据拆表单字段，或先 JSON 建任务再传文件。
</details>

**问**：客户端用 httpx/TestClient 怎么同时发字段和文件？

<details><summary>看答案</summary>
`data=` 放普通字段、`files=` 放文件，库自动拼 multipart。
</details>

## 增补：项目对照（agent-starter）

- 「上传文档 + 提问」接口：`question: Form()` + `file: UploadFile` 同传，一次请求带齐，适合演示与小工具形态。
- 若之后加模型选项、温度、工具开关等一堆配置，改两步走：先 JSON 建会话/任务，再传文件，避免表单字段膨胀。
- 文件侧规则不变：限大小、验类型、落盘名自生成、内容进 prompt 前防注入。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**表单+文件同请求走 multipart，普通字段必须写 Form()**。不能混 JSON 体，凭证别放表单字段。

## 本章自检

- [ ] 能写出字段 + 文件同传接口并用 data=/files= 正确发送。
- [ ] 能说清为什么不能混 JSON，以及两种替代方案的取舍。
- [ ] 知道 token 正式应放请求头而非表单。
- [ ] 运行示例，确认文档上传、相册多文件、缺文件 422 三处断言通过。
