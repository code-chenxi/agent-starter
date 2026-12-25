# 响应头

清单：[阶段2 08-response-headers](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/response-headers/（MIT 许可）

## 本节目标

- 能给响应加请求 id 与限流头
- 知道下载头怎么写
- 区分声明与赋值

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **两种写法**：运行时 response.headers['X-...']=... 赋值；文档声明走 responses={200: {'headers': {...}}}
- **X- 前缀是惯例**：自定义头常用 X- 开头，如 X-Request-Id、X-RateLimit-Remaining
- **缓存头决定 CDN 行为**：Cache-Control 写错，接口数据会被缓存到怀疑人生
- **Content-Disposition 管下载**：attachment; filename=... 让浏览器弹下载而非打开
- **头名大小写不敏感**：HTTP/2 全小写，读的时候别按大小写较真

</details>

### 使用 `Response` 参数 { #use-a-response-parameter }

你可以在你的*路径操作函数*中声明一个 `Response` 类型的参数（就像你可以为 cookies 做的那样）。

然后你可以在这个*临时*响应对象中设置头部。

```python
from fastapi import FastAPI, Response

app = FastAPI()

@app.get("/headers-and-object/")
def get_headers(response: Response):
    response.headers["X-Cat-Dog"] = "alone in the world"
    return {"message": "Hello World"}
```

然后你可以像平常一样返回任何你需要的对象（例如一个 `dict` 或者一个数据库模型）。

如果你声明了一个 `response_model`，它仍然会被用来过滤和转换你返回的对象。

**FastAPI** 将使用这个*临时*响应来提取头部（也包括 cookies 和状态码），并将它们放入包含你返回的值的最终响应中，该响应由任何 `response_model` 过滤。

你也可以在依赖项中声明 `Response` 参数，并在其中设置头部（和 cookies）。

### 直接返回 `Response` { #return-a-response-directly }

你也可以在直接返回 `Response` 时添加头部。

按照[直接返回响应](https://fastapi.tiangolo.com/zh/response-directly/)中所述创建响应，并将头部作为附加参数传递：

```python
from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI()

@app.get("/headers/")
def get_headers():
    content = {"message": "Hello World"}
    headers = {"X-Cat-Dog": "alone in the world", "Content-Language": "en-US"}
    return JSONResponse(content=content, headers=headers)
```

> **注意：技术细节**
>
>
> 你也可以使用 `from starlette.responses import Response` 或 `from starlette.responses import JSONResponse`。
>
> **FastAPI** 提供了与 `fastapi.responses` 相同的 `starlette.responses`，只是为了方便你（开发者）。但是，大多数可用的响应都直接来自 Starlette。
>
> 由于 `Response` 经常用于设置头部和 cookies，**FastAPI** 还在 `fastapi.Response` 中提供了它。
>

### 自定义头部 { #custom-headers }

请注意，可以通过[使用 `X-` 前缀](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers)添加自定义专有头部。

但是，如果你有自定义头部，并希望浏览器中的客户端能够看到它们，你需要将它们添加到你的 CORS 配置中（在 [CORS（跨源资源共享）](https://fastapi.tiangolo.com/zh/.tutorial/cors/) 中阅读更多），使用在 [Starlette 的 CORS 文档](https://starlette.dev/middleware/#corsmiddleware)中记录的 `expose_headers` 参数。

## 一问一答

**问**：动态响应头怎么写？

<details><summary>看答案</summary>
注入 Response 改 headers。
</details>

**问**：下载文件名靠哪个头？

<details><summary>看答案</summary>
Content-Disposition。
</details>

**问**：响应头怎么声明进文档？

<details><summary>看答案</summary>
responses={200: {'headers': {...}}}。
</details>

## 项目对照（agent-starter）

对照 agent-starter：每个响应带 X-Request-Id 方便查日志；/chat 限流时回 X-RateLimit-Remaining；导出记录时用 Content-Disposition 指定文件名。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

响应头是给机器看的元信息：缓存策略、限流余量、请求 id、下载文件名，都通过 response.headers 或装饰器 headers 声明。

- 把敏感信息放响应头
- Cache-Control 乱设导致数据不刷新

## 本章自检

- [ ] 能给响应加请求 id 与限流头
- [ ] 知道下载头怎么写
- [ ] 区分声明与赋值
- [ ] 示例 `examples/stage2/08_response_headers.py` 能独立跑通并看懂每条断言
