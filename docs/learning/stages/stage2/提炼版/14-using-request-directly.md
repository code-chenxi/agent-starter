# 直接使用 Request 对象（清单 阶段2 14-using-request-directly）

> 官方：https://fastapi.tiangolo.com/advanced/using-request-directly/

## 一句话

声明式参数不够用时注入 Request：原始头、原始 body、客户端地址、url_for 反查路由，全在它身上。

## 核心要点

- **Request 是逃生舱**：能用参数声明就别直接摸 Request，文档与校验都靠声明
- **await request.json()/body()**：读原始请求体，适合签名校验、透传转发
- **request.headers/query_params**：动态头名、未知参数时用；已知参数仍走声明
- **request.client.host**：客户端 IP；代理后要看 X-Forwarded-For（18节）
- **request.url_for 反查**：按路由 name 生成 URL，改路径不用改引用处
- **body 只能读一次**：流式读取后缓存，重复读要靠框架缓存机制，别自己再读原始流

## 项目对照

对照 agent-starter：接第三方 webhook 回调时要拿原始 body 验签，必须用 Request；普通 /chat 参数继续声明式，别全改成摸 Request。

## 最小示例

```python
@app.post('/webhook')
async def webhook(request: Request):
    raw = await request.body()
    verify(request.headers['x-signature'], raw)
```

完整可运行示例：`examples/stage2/14_using_request_directly.py`

## 易错提醒

- 全接口摸 Request，丢掉校验与文档
- 验签时用解析后的 JSON 重新序列化，签名对不上

## 自测题

1. 验签为什么要原始 body？
   <details><summary>答案</summary>签名对原始字节算，重新序列化会变。</details>
2. url_for 的好处？
   <details><summary>答案</summary>改路径不改引用，自动带 root_path。</details>
3. Request 与参数声明能混用吗？
   <details><summary>答案</summary>能，各管一段。</details>
