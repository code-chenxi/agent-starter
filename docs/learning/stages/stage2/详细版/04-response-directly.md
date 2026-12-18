# 直接返回响应（清单 阶段2 04-response-directly）

> 官方：https://fastapi.tiangolo.com/advanced/response-directly/
> 提炼版：`docs/learning/stages/stage2/提炼版/04-response-directly.md`，示例：`examples/stage2/04_response_directly.py`

## 这节解决什么问题

return 一个 Response 对象就是接管：框架不再做 response_model 过滤与序列化，内容、状态码、响应头全归你。

对照 agent-starter：/chat 正常返回走 response_model 挡内部字段；导出对话记录为 .txt 下载、或跳转到文档页时才直接返回 Response。

## 核心要点展开

- **接管即全责**：直接返回 JSONResponse 时，response_model 的字段过滤、类型校验全部跳过。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **适合非 JSON 与特殊格式**：纯文本、重定向、文件、已序列化好的字节串都走这条路。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **别把内部字段漏出去**：默认路径靠 response_model 挡 password 等字段，接管后自己把关。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **文档可能与实际脱节**：装饰器声明的 response_model 还在文档里，实际返回却绕过它。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **能默认就默认**：只有默认行为确实不够时才接管，这是进阶不是常态。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. 三种直接返回

JSONResponse 自己组 JSON，PlainTextResponse 发文本，RedirectResponse 发 307/302 跳转。共同点：你给什么字节客户端收什么。

```python
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
return PlainTextResponse('hello')
return RedirectResponse('/docs')
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 绕过过滤的风险

声明了 response_model=UserOut 却 return JSONResponse(user.__dict__)，password 字段就直接出去了。接管时手动挑字段。

```python
# 危险: JSONResponse(user.__dict__)  # 含 password
# 安全: JSONResponse({'id': user.id, 'name': user.name})
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 已序列化字节直发

上游已返回 JSON 字节串时，用 Response(content=raw, media_type='application/json') 透传，省一次解析再序列化，代理转发常用。

```python
from fastapi import Response
return Response(content=raw_bytes, media_type='application/json')
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **接管后漏出内部字段**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **文档声明与实际返回不一致，联调时吵架**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **什么都接管，丢掉框架校验与文档生成**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **RedirectResponse 默认 307，POST 跳转语义别搞错**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：/chat 正常返回走 response_model 挡内部字段；导出对话记录为 .txt 下载、或跳转到文档页时才直接返回 Response。

动手顺序：先跑通示例，再把同样的写法搬到 agent-starter 的一个真实接口上，跑现有测试确认不回归，最后在清单打勾。

## 与前后节的关系

本节不是孤立技巧：往前它复用阶段1的路径操作、依赖注入与响应模型，往后它会被安全、中间件、子应用与代理部署反复用到。学的时候把接口分层想清楚——装饰器管契约、依赖管前置、函数管业务、响应管输出——后面每一节都是在某一层上做文章。

如果本节与项目当前进度暂时无关，先理解概念与坑，示例跑通即可；等真正用到时回看详细版对应小节，不要提前把复杂写法塞进主干代码。

## 验收标准

1. 不看示例，能口头讲清本节解决的问题与不用它的代价。
2. 示例独立跑通，且能解释每条断言在验证什么。
3. 能指出本节写法搬进 agent-starter 时改哪个接口、影响哪些现有测试。
4. 常见坑至少能复述两条，并知道各自的排查入口。

## 本章自检

- [ ] 能说清接管后框架不再做什么
- [ ] 会手动挑字段防泄露
- [ ] 知道何时该接管何时默认
- [ ] 示例 `examples/stage2/04_response_directly.py` 能独立跑通并看懂每条断言
