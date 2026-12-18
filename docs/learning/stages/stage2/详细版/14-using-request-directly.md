# 直接使用 Request 对象（清单 阶段2 14-using-request-directly）

> 官方：https://fastapi.tiangolo.com/advanced/using-request-directly/
> 提炼版：`docs/learning/stages/stage2/提炼版/14-using-request-directly.md`，示例：`examples/stage2/14_using_request_directly.py`

## 这节解决什么问题

声明式参数不够用时注入 Request：原始头、原始 body、客户端地址、url_for 反查路由，全在它身上。

对照 agent-starter：接第三方 webhook 回调时要拿原始 body 验签，必须用 Request；普通 /chat 参数继续声明式，别全改成摸 Request。

## 核心要点展开

- **Request 是逃生舱**：能用参数声明就别直接摸 Request，文档与校验都靠声明。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **await request.json()/body()**：读原始请求体，适合签名校验、透传转发。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **request.headers/query_params**：动态头名、未知参数时用；已知参数仍走声明。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **request.client.host**：客户端 IP；代理后要看 X-Forwarded-For（18节）。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **request.url_for 反查**：按路由 name 生成 URL，改路径不用改引用处。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **body 只能读一次**：流式读取后缓存，重复读要靠框架缓存机制，别自己再读原始流。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. 验签场景

签名是对原始字节算的，模型解析再序列化字节就变了。await request.body() 拿原文算 HMAC，再解析 JSON。

```python
@app.post('/webhook')
async def webhook(request: Request):
    raw = await request.body()
    verify(request.headers['x-signature'], raw)
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. url_for 反查路由

给路由起 name，url_for('name', 参数) 生成完整 URL。子应用/代理 root_path 下生成的地址自动带前缀，拼字符串做不到。

```python
@app.get('/items/{id}', name='item-detail')
def detail(id: int): ...
# request.url_for('item-detail', id=1)
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. 与声明式混用

同一接口可同时声明参数和注入 Request：声明管校验与文档，Request 管边角信息。

```python
@app.post('/chat')
async def chat(payload: ChatIn, request: Request):
    ip = request.client.host
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **全接口摸 Request，丢掉校验与文档**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **验签时用解析后的 JSON 重新序列化，签名对不上**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **代理后直接信 request.client.host，全是代理 IP**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **url_for 的 name 拼错，运行时才报错**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：接第三方 webhook 回调时要拿原始 body 验签，必须用 Request；普通 /chat 参数继续声明式，别全改成摸 Request。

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

- [ ] 能用 Request 读原始 body 验签
- [ ] 会 url_for 反查
- [ ] 知道何时不该用 Request
- [ ] 示例 `examples/stage2/14_using_request_directly.py` 能独立跑通并看懂每条断言
