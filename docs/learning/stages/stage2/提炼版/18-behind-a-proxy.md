# 反向代理之后（清单 阶段2 18-behind-a-proxy）

> 官方：https://fastapi.tiangolo.com/advanced/behind-a-proxy/

## 一句话

上线后应用躲在 Nginx 后面：路径前缀靠 root_path、真实 IP 与协议靠转发头，配错了文档和跳转全是错地址。

## 核心要点

- **root_path 声明前缀**：代理把 /api 转给应用时，FastAPI(root_path='/api') 让 url_for 与文档地址正确
- **转发头要可信才读**：X-Forwarded-For/Proto 可伪造，只在自家代理后才信，并配 trusted hosts
- **uvicorn --proxy-headers**：服务器层解析转发头，应用层拿到正确的 scheme/host
- **文档打不开先查前缀**：/docs 里的 openapi.json 地址带没带前缀是最常见故障
- **本地模拟 root_path**：TestClient(app, root_path='/api') 可在本地复现代理前缀行为

## 项目对照

对照 agent-starter：将来部署到云服务器用 Nginx 把 /api/ 转到 uvicorn，就要设 root_path='/api' 并开 --proxy-headers；流式接口还要关 proxy_buffering（01节）。

## 最小示例

```python
app = FastAPI(root_path='/api')
# 内部路由 /chat，对外 /api/chat，url_for 自动带 /api
```

完整可运行示例：`examples/stage2/18_behind_a_proxy.py`

## 易错提醒

- root_path 与 proxy_pass 剥前缀方式不配套，404 或文档坏
- 无条件信 X-Forwarded-For，被伪造 IP 绕限流

## 自测题

1. root_path 解决什么？
   <details><summary>答案</summary>对外前缀与内部路由的地址生成。</details>
2. 真实 IP 在哪？
   <details><summary>答案</summary>X-Forwarded-For，且只信自家代理。</details>
3. 流式过 Nginx 要关什么？
   <details><summary>答案</summary>proxy_buffering。</details>
