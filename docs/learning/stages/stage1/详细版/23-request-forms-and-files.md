# 表单与文件

清单：[阶段1 23-request-forms-and-files](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/request-forms-and-files/（MIT 许可）

## 本节目标

- 会写普通字段与文件同传的接口，声明与发送都正确。
- 理解一个请求一种编码的约束，知道复杂元数据的替代方案。
- 知道凭证不该放表单字段，正式鉴权走请求头。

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

## 总结

一句话：**表单+文件同请求走 multipart，普通字段必须写 Form()**。不能混 JSON 体，凭证别放表单字段。
