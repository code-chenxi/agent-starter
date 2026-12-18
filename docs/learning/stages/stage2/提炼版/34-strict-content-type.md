# 严格 Content-Type（清单 阶段2 34-strict-content-type）

官方：https://fastapi.tiangolo.com/advanced/strict-content-type/
示例：`examples/stage2/34_strict_content_type.py`

## 一句话
**新版 FastAPI 默认严格模式：请求体没带 Content-Type 就不按 JSON 解析，防跨站表单伪造（CSRF 式攻击）。**

## 要点
- 默认 `strict_content_type=True`：无 Content-Type 的请求体不解析为 JSON，模型校验失败返回 422（实测确认）。
- 带 `Content-Type: application/json` 正常解析；表单、文件等各自类型不受影响。
- 防的是：恶意网站用简单请求（不触发 CORS 预检）往你的本地/内网服务发伪造 JSON 体。
- 老客户端不带头时可 `FastAPI(strict_content_type=False)` 关掉，但要清楚是拿安全换兼容。
- 排查「请求体明明是 JSON 却 422」：先看客户端有没有带对 Content-Type。

## 和本项目对照
本项目 /agent 用 curl/httpx 调时都带 json 头，不受影响。将来若有老脚本不带头调接口，先修客户端带头，而不是关严格模式。示例对比了严格/宽松两种模式无头请求的 422 与 200。

## 最小骨架
```python
app = FastAPI()  # 默认严格
# 确需兼容老客户端才关：
app = FastAPI(strict_content_type=False)
```

## 易错提醒
- 这是新版默认行为，老教程没提；升级后接口突然 422 先查这里。
- 关严格模式前评估服务是否只在内网/本地、谁能访问。

## 自测
1. 严格模式下无 Content-Type 的 JSON 体会怎样？
2. 它防的是什么攻击？
3. 遇到老客户端不带头，优先修哪边？

<details><summary>答案</summary>

1. 不按 JSON 解析，模型校验失败 422。
2. 跨站简单请求伪造 JSON 体（CSRF 式），尤其打本地/内网服务。
3. 修客户端带对头；关严格模式是最后手段。

</details>
