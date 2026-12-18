# 请求体大小限制（清单 阶段2 35-request-body-limits）

官方：https://fastapi.tiangolo.com/advanced/request-body-limits/
示例：`examples/stage2/35_request_body_limits.py`

## 一句话
**给请求体封顶：超过 max_body_size 直接 413，不让超大包把内存和带宽打满。**

## 要点
- 应用级：`FastAPI(max_body_size=字节数)` 全局上限；**路由级 `max_body_size=` 可覆盖全局**（上传接口单独放宽）。
- 超限返回 **413 Content Too Large**（实测确认），在解析请求体之前就拦，不浪费解析成本。
- 上限算的是**整个请求体字节数**，含 multipart 开销与 base64 膨胀（33 节），设值要留余量。
- 不设上限等于允许任意大包：内存、带宽、解析时间全被攻击者控制，是 DoS 入口。
- 字段级限制（Field max_length）与体大小限制互补：前者管业务语义，后者管资源底线。

## 和本项目对照
/agent 的 text 已有 max_length=500，但请求体本身无上限，塞几百 MB 垃圾照样进解析。加全局 max_body_size（如 64KB）兜底；将来图片接口（base64）单独放宽到几 MB。示例演示全局 64 字节拦截、单路由放宽后同请求通过。

## 最小骨架
```python
app = FastAPI(max_body_size=64 * 1024)

@app.post("/upload-note", max_body_size=4 * 1024 * 1024)
def upload_note(body: In):
    ...
```

## 易错提醒
- 上限设太小误伤正常请求（base64 图片、长文本），按业务最大值加余量设。
- 反向代理（Nginx client_max_body_size）也有上限，两边要对齐，否则先被代理拦。

## 自测
1. 超限返回什么状态码、在解析前还是后拦？
2. 路由级与应用级上限谁优先？
3. 字段 max_length 能替代体大小限制吗？

<details><summary>答案</summary>

1. 413，在完整解析前拦截。
2. 路由级覆盖应用级。
3. 不能：字段限制在解析后才生效，超大包已消耗资源。

</details>
