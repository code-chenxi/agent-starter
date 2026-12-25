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

## 最小示例

```python
@app.get('/chat')
def chat(response: Response):
    response.headers['X-Request-Id'] = uuid4().hex
    return {...}
```

完整可运行示例：`examples/stage2/08_response_headers.py`

## 项目对照（agent-starter）

对照 agent-starter：每个响应带 X-Request-Id 方便查日志；/chat 限流时回 X-RateLimit-Remaining；导出记录时用 Content-Disposition 指定文件名。

## 一问一答（自测题）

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

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

响应头是给机器看的元信息：缓存策略、限流余量、请求 id、下载文件名，都通过 response.headers 或装饰器 headers 声明。

- 把敏感信息放响应头
- Cache-Control 乱设导致数据不刷新
