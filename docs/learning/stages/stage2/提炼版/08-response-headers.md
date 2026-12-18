# 响应头（清单 阶段2 08-response-headers）

> 官方：https://fastapi.tiangolo.com/advanced/response-headers/

## 一句话

响应头是给机器看的元信息：缓存策略、限流余量、请求 id、下载文件名，都通过 response.headers 或装饰器 headers 声明。

## 核心要点

- **两种写法**：运行时 response.headers['X-...']=... 赋值；文档声明走 responses={200: {'headers': {...}}}
- **X- 前缀是惯例**：自定义头常用 X- 开头，如 X-Request-Id、X-RateLimit-Remaining
- **缓存头决定 CDN 行为**：Cache-Control 写错，接口数据会被缓存到怀疑人生
- **Content-Disposition 管下载**：attachment; filename=... 让浏览器弹下载而非打开
- **头名大小写不敏感**：HTTP/2 全小写，读的时候别按大小写较真

## 项目对照

对照 agent-starter：每个响应带 X-Request-Id 方便查日志；/chat 限流时回 X-RateLimit-Remaining；导出记录时用 Content-Disposition 指定文件名。

## 最小示例

```python
@app.get('/chat')
def chat(response: Response):
    response.headers['X-Request-Id'] = uuid4().hex
    return {...}
```

完整可运行示例：`examples/stage2/08_response_headers.py`

## 易错提醒

- 把敏感信息放响应头
- Cache-Control 乱设导致数据不刷新

## 自测题

1. 动态响应头怎么写？
   <details><summary>答案</summary>注入 Response 改 headers。</details>
2. 下载文件名靠哪个头？
   <details><summary>答案</summary>Content-Disposition。</details>
3. 响应头怎么声明进文档？
   <details><summary>答案</summary>responses={200: {'headers': {...}}}。</details>
