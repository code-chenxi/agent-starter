# 阶段0 Python 学习 · 16：HTTP 协议（清单 0.11）

> 参考来源：MDN Web Docs 的 HTTP 概念讲解与 HTTP 规范（RFC 9110）的方法、状态码语义；配套代码：`python-lab/16-http/main.py`（本地演示，不联网）。本文为原创表述，仅借鉴概念框架，不复制原文。

## 本节目标

- 说清一次 HTTP 请求和响应各由哪几部分组成；
- 区分常用方法，并理解幂等性对重试的影响；
- 看到状态码能先按大类判断问题出在哪一侧；
- 知道 Content-Type、Authorization 等常用头的作用。

## 请求与响应

HTTP 是客户端与服务端之间的一问一答：

```text
POST /chat HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer <token>

{"text": "你好"}
```

```text
HTTP/1.1 200 OK
Content-Type: application/json

{"reply": "你好，有什么可以帮你"}
```

请求 = 方法 + 路径 + 头 + 体；响应 = 状态码 + 头 + 体。头是键值对元数据，体是真正数据。**无状态**指每次请求独立，服务端默认不记上次是谁，认人靠每次请求带的 Cookie 或 Authorization Token。

## 方法

GET 取数据，不应改状态，可缓存、可重试；POST 提交数据创建或处理，如发消息、调模型；PUT 整体替换资源；PATCH 部分更新；DELETE 删除。

**幂等**指同一个请求重复发多次，服务端最终状态和发一次一样：GET/PUT/DELETE 幂等，POST 不幂等，PATCH 不保证（取决于怎么实现）。注意幂等不等于每次响应相同——DELETE 第二次可能返回 404，但资源已被删这个结果不变。网络超时时客户端不知道请求到底到没到，幂等方法可以放心重试，POST 重试则可能重复创建订单、重复扣费；需要防重时常用「幂等键」：客户端给每次操作生成唯一 ID，服务端见过就不再重复执行。

## 状态码

- 2xx 成功：200 OK、201 Created（创建成功）、204 No Content；
- 3xx 重定向：301 永久搬家、302 临时、304 缓存未变；
- 4xx 客户端错：400 请求格式错、401 未认证（没登录/Token 无效）、403 已认证但无权限、404 资源不存在、409 冲突、422 语义校验失败（FastAPI 参数校验就是它）、429 请求太频繁被限流；
- 5xx 服务端错：500 内部错误、502 网关上游坏了、503 服务不可用/过载、504 网关超时。

排查口诀：4xx 先查自己请求，5xx 查服务端和上游；429 要退避重试，别硬刷。

## 头与格式

**Content-Type 告诉对方体是什么格式**，是解析体的说明书：`application/json` 最常见，表单是 `application/x-www-form-urlencoded`，上传文件是 `multipart/form-data`；文本类还可以带字符集，如 `application/json; charset=utf-8`。Content-Type 写错或漏写，服务端会按错的方式解析，轻则 422 校验失败，重则直接 415 Unsupported Media Type。响应同样要带 Content-Type，客户端靠它决定怎么读体。

Accept 说自己能接受什么；Authorization 带凭证。头名大小写不敏感。HTTPS 是 HTTP 外包 TLS 加密，防窃听篡改，生产必须，本地开发可用 HTTP。

## 动手练习

1. 跑 `python-lab/16-http/main.py`，把示例里的请求方法改成 GET、去掉 body，看打印出的请求长什么样；
2. 在示例的状态码表里加上 201、503，确认分类函数给出的大类判断正确；
3. 想一想：调模型接口超时了，能不能自动重试？如果这个接口会扣费呢？

## 常见坑

- POST 超时就无脑重试，重复创建数据；
- 401 和 403 混为一谈，一个查凭证、一个查权限；
- 发 JSON 却忘了把 Content-Type 设为 application/json；
- 只看状态码 200 就当成功，业务错误可能藏在响应体里；
- 把 Token 拼在 URL 查询参数里，会被日志和浏览器历史记录下来，应放 Authorization 头。

## 项目对照

FastAPI 的 `@app.post("/chat")` 对应方法+路径；请求模型校验失败自动 422；调哆啦小站模型 API 是 HTTPS POST 带 Authorization 头；以后加鉴权、限流、超时重试都在 HTTP 层。

## 小结

HTTP 就是方法+路径+头+体的一问一答，无状态、靠头带凭证和格式说明。方法选对、幂等想清、状态码按大类排查，接口问题先定位到侧再动手。

## 本章自检

1. 401 和 403 区别？
2. 为什么 POST 重试要小心？
3. 422 出现时先查什么？
4. GET 和 PUT 都幂等，区别在哪？
5. 发 JSON 时 Content-Type 写成 text/plain 会怎样？

<details><summary>答案</summary>

1. 401 没认证，403 认证了但没权限。
2. POST 不幂等，重复发可能重复创建。
3. 请求体字段类型/必填，和接口模型对一遍。
4. GET 只读不改状态，PUT 会改状态但重复执行结果一致。
5. 服务端按纯文本解析，不会当 JSON 处理，通常校验失败或报 415。

</details>
