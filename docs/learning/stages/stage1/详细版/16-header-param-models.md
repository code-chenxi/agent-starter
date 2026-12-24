# 请求头参数模型

清单：[阶段1 16-header-param-models](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/header-param-models/

请求头成组出现时收进模型：`Annotated[Headers, Header()]`。与 Cookie 模型同构，注意头名下划线转换在模型字段上同样生效。

## 本节目标

- 能定义并注入 Header 模型
- 知道与单参数的取舍和 extra 策略

## 核心要点速览

- **Header 模型 = BaseModel + `Annotated[Model, Header()]`**，字段即头名（下划线转连字符）。
- **同样慎用 extra='forbid'**：浏览器/代理会带大量标准头，forbid 必误杀。
- **字段默认值处理缺失头**：追踪 ID 可选、User-Agent 可选，都给 None 默认。
- **约束照常**：Field(min_length=...) 校验 API Key 格式等。
- **复用价值**：追踪+鉴权+客户端信息一组头，多个接口共用同一模型，日志字段统一。

## 1. 定义与注入

字段名下划线转连字符匹配头名；特殊头名用 Field(alias=...) 精确指定。

全部字段给默认值时，模型在无任何自定义头时也能组装成功。

model_dump() 输出字段名版 dict，适合直接进日志结构。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class TraceHeaders(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">x_request_id: str | None = None</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;user_agent: str | None = None<br>
<br>
@app.get(&quot;/ping&quot;)<br>
def ping(headers: <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">Annotated[TraceHeaders, Header()]</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">headers.model_dump()</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">字段名转换</b>：模型字段下划线自动匹配连字符请求头</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">Header() 注入</b>：一组头打包注入，日志追踪字段集中管理</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">model_dump</b>：转回 dict 方便打日志或透传给下游</span></div>
</div>
</div>

![FastAPI 官方文档示意图](../assets/16-header-param-models-image01.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/header-param-models/)（MIT 许可）</small>

**问**：Header 模型字段 x_request_id 匹配哪个头？

<details><summary>看答案</summary>
X-Request-Id，转换规则与单参数一致。
</details>

## 2. 与单参数 Header 的取舍

只读一个头用单参数更直白；三个以上成组、要复用、要统一日志字段时用模型。

模型多一层间接，跳转看定义才知道有哪些头，命名要自解释（如 TraceHeaders）。

鉴权头建议从模型里拆出走安全依赖，职责分离。

```python
class TraceHeaders(BaseModel):
    x_request_id: str | None = None   # X-Request-Id
    user_agent: str | None = None     # User-Agent
```

**问**：为什么不能 extra='forbid'？

<details><summary>看答案</summary>
请求会带大量标准头，forbid 会误杀。
</details>

## 3. 日志与追踪实践

request_id 缺失时服务端生成一个并回写响应头，客户端报错时报这个 id 就能定位日志。

客户端版本头帮助判断问题是否集中在某个版本，灰度发布时尤其有用。

头模型是把「每个接口都要读的元数据」标准化的手段，和依赖注入（第28节）配合更佳。

**问**：与 Cookie 模型的区别？

<details><summary>看答案</summary>
来源标注 Header() vs Cookie()，其余同构。
</details>

## 4. 完整示例

运行 `examples/stage1/16_header_param_models.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from typing import Annotated
from fastapi import Header
from pydantic import BaseModel

class TraceHeaders(BaseModel):
    x_request_id: str | None = None
    user_agent: str | None = None
    x_client_version: str | None = None

@app.get("/ping")
def ping(headers: Annotated[TraceHeaders, Header()]):
    return headers.model_dump()
```

## 5. 常见坑

- extra='forbid' 误杀带标准头的请求。
- 字段必填导致裸调 422。
- 把鉴权逻辑塞进头模型校验，职责混乱。

## 6. 项目对照（agent-starter）

- 给所有接口统一注入 TraceHeaders，日志里固定带 request_id 和客户端版本，排查问题有据可查。
- X-API-Key 若做简单鉴权可放进头模型并校验格式，正式鉴权走安全章节依赖。
- 头模型字段全可选，保证 curl 裸调不带头也能通。

## 总结

一句话：**一组请求头打包成模型用 Header() 注入**。追踪 ID、客户端版本这类横切字段集中声明、多接口复用。

## 本章自检

- [ ] 能定义并注入 Header 模型
- [ ] 知道与单参数的取舍和 extra 策略
