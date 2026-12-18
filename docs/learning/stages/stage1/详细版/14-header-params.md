# 请求头参数（清单 阶段1 14-header-params）

官方链接：https://fastapi.tiangolo.com/tutorial/header-params/

读请求头用 `Header()`：API Key、User-Agent、追踪 ID 都在头里。注意连字符与下划线的自动转换规则。

## 本节目标

- 能用 Header() 读头并说清命名转换
- 知道重复头的 list 接收方式
- 知道头的适用场景与边界

## 核心要点速览

- **`Header()` 标注来源是请求头**：`user_agent: Annotated[str | None, Header()] = None` 读 User-Agent 头。
- **下划线自动转连字符**：参数名 user_agent 对应头名 User-Agent（大小写不敏感），这是 HTTP 头命名习惯的适配。
- **不想转换用 `convert_underscores=False`**：Header(convert_underscores=False) 后按参数名原样匹配（少用）。
- **重复头用 list[str]**：同一头出现多次（如 X-Token 传两遍）时标 list 接收全部值。
- **校验同构**：Header(min_length=...) 等规则与 Query 一致；必填头缺失 422。
- **认证头别手读**：Authorization 的标准处理在安全章节（OAuth2/API Key 依赖），手读易漏校验。

## 命名转换规则

HTTP 头习惯用连字符（User-Agent），Python 变量不能有连字符只能用下划线，FastAPI 默认把参数名下划线转连字符去匹配。

头名大小写不敏感：x-request-id、X-Request-Id 都能匹配到 x_request_id 参数。

极少数头本身带下划线时才需要 convert_underscores=False，日常不用。

## 重复头与列表

HTTP 允许同名头出现多次；标 str 时只取一个（通常第一个），标 list[str] 取全部。

典型场景：代理链的 X-Forwarded-For、多个 X-Token；普通业务头很少重复，知道有这回事即可。

列表头在 /docs 里的展示与传参方式和普通头略有不同，试调时注意。

```python
x_token: Annotated[list[str] | None, Header()] = None
# 头 X-Token 出现两次 -> ['a', 'b']
```

## 头的典型用途

追踪：X-Request-Id 贯穿日志；鉴权：Authorization / X-API-Key；内容协商：Accept、Accept-Language。

头适合放元数据（谁在调、怎么调），业务数据放请求体，别把大 JSON 塞头里（有长度限制）。

自定义头惯例加 X- 前缀或用业务前缀，避免与标准头撞名。

## 完整示例

运行 `examples/stage1/14_header_params.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from typing import Annotated
from fastapi import Header

@app.get("/whoami")
def whoami(user_agent: Annotated[str | None, Header()] = None,
           x_request_id: Annotated[str | None, Header()] = None):
    return {"user_agent": user_agent, "x_request_id": x_request_id}
```

## 常见坑

- 参数名与头名对应关系搞错，读到 None 还以为没传。
- 手读 Authorization 自己解析令牌，漏校验。
- 把业务大数据塞请求头超限被拒。
- 重复头只标 str 丢值。

## 项目对照（agent-starter）

- 给 /agent 加 X-Request-Id 头做链路追踪，日志里带上它，排查问题能串起一次调用。
- 将来接 API Key 鉴权时，key 放 X-API-Key 头，用 Header 读或走安全依赖。
- 读 User-Agent 区分调用方是浏览器还是脚本，统计与限流策略可不同。

## 本章自检

1. 参数 x_request_id 对应哪个头？
   <details><summary>看答案</summary>
   X-Request-Id，下划线自动转连字符、大小写不敏感。
   </details>
2. 同一头传多次怎么接收？
   <details><summary>看答案</summary>
   参数标 list[str] 并用 Header()。
   </details>
3. Authorization 头该手读吗？
   <details><summary>看答案</summary>
   不推荐，用安全章节的标准依赖处理。
   </details>

- [ ] 能用 Header() 读头并说清命名转换
- [ ] 知道重复头的 list 接收方式
- [ ] 知道头的适用场景与边界
