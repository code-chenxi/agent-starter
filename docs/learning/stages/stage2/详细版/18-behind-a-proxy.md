# 反向代理之后（清单 阶段2 18-behind-a-proxy）

> 官方：https://fastapi.tiangolo.com/advanced/behind-a-proxy/
> 提炼版：`docs/learning/stages/stage2/提炼版/18-behind-a-proxy.md`，示例：`examples/stage2/18_behind_a_proxy.py`

## 这节解决什么问题

上线后应用躲在 Nginx 后面：路径前缀靠 root_path、真实 IP 与协议靠转发头，配错了文档和跳转全是错地址。

对照 agent-starter：将来部署到云服务器用 Nginx 把 /api/ 转到 uvicorn，就要设 root_path='/api' 并开 --proxy-headers；流式接口还要关 proxy_buffering（01节）。

## 核心要点展开

- **root_path 声明前缀**：代理把 /api 转给应用时，FastAPI(root_path='/api') 让 url_for 与文档地址正确。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **转发头要可信才读**：X-Forwarded-For/Proto 可伪造，只在自家代理后才信，并配 trusted hosts。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **uvicorn --proxy-headers**：服务器层解析转发头，应用层拿到正确的 scheme/host。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **文档打不开先查前缀**：/docs 里的 openapi.json 地址带没带前缀是最常见故障。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。
- **本地模拟 root_path**：TestClient(app, root_path='/api') 可在本地复现代理前缀行为。
  落到代码时，先想清楚这一条在本节示例的哪一行体现，再往项目里搬。

## 1. root_path 做什么

它告诉框架：对外路径比内部多一截前缀。路由匹配仍按内部路径，生成 URL（url_for、文档）时把前缀补上。

```python
app = FastAPI(root_path='/api')
# 内部路由 /chat，对外 /api/chat，url_for 自动带 /api
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 2. 真实 IP 与协议

代理后 request.client.host 是代理 IP，真实用户 IP 在 X-Forwarded-For；https 终止在代理时，应用看到的是 http，要靠 X-Forwarded-Proto 判断。uvicorn --proxy-headers --forwarded-allow-ips 负责解析。

```python
# uvicorn main:app --proxy-headers --forwarded-allow-ips='*'
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 3. Nginx 侧要点

proxy_pass 末尾斜杠决定是否剥前缀，与 root_path 必须配套；流式接口关 proxy_buffering；长连接调 proxy_read_timeout。

```python
# location /api/ { proxy_pass http://127.0.0.1:8000/; proxy_buffering off; }
```

动手验证：把上面这段与示例文件对应部分对照，改一个参数（如状态码、响应头或权限）再跑，观察断言如何变化，确认理解的是机制而不是背代码。

## 常见坑

- **root_path 与 proxy_pass 剥前缀方式不配套，404 或文档坏**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **无条件信 X-Forwarded-For，被伪造 IP 绕限流**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **https 终止后重定向生成 http 地址**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。
- **流式接口忘关 proxy_buffering**
  排查思路：先对照本节示例逐行比对，再看响应状态码、响应头与 OpenAPI 文档三处是否一致。

## 与项目结合

对照 agent-starter：将来部署到云服务器用 Nginx 把 /api/ 转到 uvicorn，就要设 root_path='/api' 并开 --proxy-headers；流式接口还要关 proxy_buffering（01节）。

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

- [ ] 能用 root_path 模拟代理前缀
- [ ] 知道转发头可信边界
- [ ] 说清 Nginx 三个要点
- [ ] 示例 `examples/stage2/18_behind_a_proxy.py` 能独立跑通并看懂每条断言
