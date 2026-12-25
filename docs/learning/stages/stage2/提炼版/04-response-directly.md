# 直接返回响应

清单：[阶段2 04-response-directly](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/response-directly/（MIT 许可）

## 本节目标

- 能说清接管后框架不再做什么
- 会手动挑字段防泄露
- 知道何时该接管何时默认

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **接管即全责**：直接返回 JSONResponse 时，response_model 的字段过滤、类型校验全部跳过
- **适合非 JSON 与特殊格式**：纯文本、重定向、文件、已序列化好的字节串都走这条路
- **别把内部字段漏出去**：默认路径靠 response_model 挡 password 等字段，接管后自己把关
- **文档可能与实际脱节**：装饰器声明的 response_model 还在文档里，实际返回却绕过它
- **能默认就默认**：只有默认行为确实不够时才接管，这是进阶不是常态

</details>

## 最小示例

```python
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
return PlainTextResponse('hello')
return RedirectResponse('/docs')
```

完整可运行示例：`examples/stage2/04_response_directly.py`

## 项目对照（agent-starter）

对照 agent-starter：/chat 正常返回走 response_model 挡内部字段；导出对话记录为 .txt 下载、或跳转到文档页时才直接返回 Response。

## 一问一答（自测题）

**问**：直接返回 JSONResponse 还过 response_model 吗？

<details><summary>看答案</summary>
不过，完全绕过。
</details>

**问**：透传上游 JSON 字节用什么？

<details><summary>看答案</summary>
Response(content=raw, media_type='application/json')。
</details>

**问**：RedirectResponse 默认状态码？

<details><summary>看答案</summary>
307。
</details>

## 动手任务

1. 按官方示例把本节代码跑起来验证。
2. 改一处核心代码，先预测再验证。

## 总结

return 一个 Response 对象就是接管：框架不再做 response_model 过滤与序列化，内容、状态码、响应头全归你。

- 接管后漏出内部字段
- 文档声明与实际返回不一致，联调时吵架
