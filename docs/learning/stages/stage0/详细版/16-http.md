# 阶段 0-16 01-学习版：HTTP 协议（清单 0.11）

02-复习版见 `../提炼版/16-http.md`。配套代码：`examples/stage0/16_http.py`（本地演示，不联网）。讲解均为自写。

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

GET 取数据，不应改状态，可缓存、可重试；POST 提交数据创建或处理，如发消息、调模型；PUT 整体替换资源；PATCH 部分更新；DELETE 删除。幂等指重复发结果一样：GET/PUT/DELETE 幂等，POST 不幂等，网络重试时要注意别重复创建。

## 状态码

- 2xx 成功：200 OK、201 Created（创建成功）、204 No Content；
- 3xx 重定向：301 永久搬家、302 临时、304 缓存未变；
- 4xx 客户端错：400 请求格式错、401 未认证（没登录/Token 无效）、403 已认证但无权限、404 资源不存在、409 冲突、422 语义校验失败（FastAPI 参数校验就是它）、429 请求太频繁被限流；
- 5xx 服务端错：500 内部错误、502 网关上游坏了、503 服务不可用/过载、504 网关超时。

排查口诀：4xx 先查自己请求，5xx 查服务端和上游；429 要退避重试，别硬刷。

## 头与格式

Content-Type 告诉对方体是什么格式（application/json 最常见）；Accept 说自己能接受什么；Authorization 带凭证。头名大小写不敏感。HTTPS 是 HTTP 外包 TLS 加密，防窃听篡改，生产必须，本地开发可用 HTTP。

## 项目对照

FastAPI 的 `@app.post("/chat")` 对应方法+路径；请求模型校验失败自动 422；调哆啦小站模型 API 是 HTTPS POST 带 Authorization 头；以后加鉴权、限流、超时重试都在 HTTP 层。

## 本章自检

1. 401 和 403 区别？
2. 为什么 POST 重试要小心？
3. 422 出现时先查什么？

<details><summary>答案</summary>

1. 401 没认证，403 认证了但没权限。
2. POST 不幂等，重复发可能重复创建。
3. 请求体字段类型/必填，和接口模型对一遍。

</details>
