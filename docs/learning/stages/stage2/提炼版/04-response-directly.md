# 直接返回响应（清单 阶段2 04-response-directly）

> 官方：https://fastapi.tiangolo.com/advanced/response-directly/

## 一句话

return 一个 Response 对象就是接管：框架不再做 response_model 过滤与序列化，内容、状态码、响应头全归你。

## 核心要点

- **接管即全责**：直接返回 JSONResponse 时，response_model 的字段过滤、类型校验全部跳过
- **适合非 JSON 与特殊格式**：纯文本、重定向、文件、已序列化好的字节串都走这条路
- **别把内部字段漏出去**：默认路径靠 response_model 挡 password 等字段，接管后自己把关
- **文档可能与实际脱节**：装饰器声明的 response_model 还在文档里，实际返回却绕过它
- **能默认就默认**：只有默认行为确实不够时才接管，这是进阶不是常态

## 项目对照

对照 agent-starter：/chat 正常返回走 response_model 挡内部字段；导出对话记录为 .txt 下载、或跳转到文档页时才直接返回 Response。

## 最小示例

```python
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
return PlainTextResponse('hello')
return RedirectResponse('/docs')
```

完整可运行示例：`examples/stage2/04_response_directly.py`

## 易错提醒

- 接管后漏出内部字段
- 文档声明与实际返回不一致，联调时吵架

## 自测题

1. 直接返回 JSONResponse 还过 response_model 吗？
   <details><summary>答案</summary>不过，完全绕过。</details>
2. 透传上游 JSON 字节用什么？
   <details><summary>答案</summary>Response(content=raw, media_type='application/json')。</details>
3. RedirectResponse 默认状态码？
   <details><summary>答案</summary>307。</details>
