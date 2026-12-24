# Cookie 参数模型

清单：[阶段1 15-cookie-param-models](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/cookie-param-models/

Cookie 一多同样收进模型：`Annotated[Cookies, Cookie()]`，和查询参数模型（第7节）完全同构，只是来源换成 Cookie。

## 本节目标

- 能定义并注入 Cookie 模型
- 知道 extra 策略与查询模型的差异原因

## 核心要点速览

- **Cookie 模型 = BaseModel + `Annotated[Model, Cookie()]`**，字段即 Cookie 名，默认值即缺失时的取值。
- **`extra='forbid'` 在 Cookie 模型上要慎用**：浏览器会带一堆无关 Cookie（统计、广告），forbid 会把正常请求全 422。
- **字段约束照常可用**：Field(pattern=...) 校验会话 id 格式等。
- **模型复用**：多个接口共用同一组 Cookie（会话+主题+语言），定义一次处处注入。
- **与查询模型的区别只有来源**：Query() 换 Cookie()，其余写法、校验、文档生成一致。

## 1. 定义与注入

字段名对应 Cookie 名，带连字符的 Cookie 名用 Field(alias='session-id') 映射。

默认值处理缺失：无 Cookie 时模型用默认值组装成功，不会 422（除非字段必填无默认值）。

函数里 cookies.字段 属性访问，model_dump() 转 dict。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">class SessionCookies(BaseModel):</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;session_id: str | None = None<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">theme: str = &quot;light&quot;</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;lang: str = &quot;zh&quot;<br>
<br>
@app.get(&quot;/me&quot;)<br>
def me(cookies: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Annotated[SessionCookies, Cookie()]</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return cookies.model_dump()
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Cookie 模型</b>：一组 Cookie 打包成模型，字段带默认值和校验</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">默认值</b>：没带这个 Cookie 就用默认值，偏好类 Cookie 常用</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Cookie() 注入</b>：和查询参数模型同一套路，换个来源标记</span></div>
</div>
</div>

![FastAPI 官方文档示意图](../assets/15-cookie-param-models-image01.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/cookie-param-models/)（MIT 许可）</small>

**问**：Cookie 模型怎么注入？

<details><summary>看答案</summary>
Annotated[模型类, Cookie()]。
</details>

## 2. extra 策略的差异

查询参数是调用方显式拼的，forbid 能抓拼写错误；Cookie 是浏览器自动带的集合，成分不可控，默认忽略多余才是对的。

同理 Header 模型（下一节）也不能 forbid，浏览器头一大堆。

记住原则：来源越不可控，extra 越要宽容。

```python
class SessionCookies(BaseModel):
    # 不要 extra='forbid': 浏览器会带无关 Cookie
    session_id: str | None = None
```

**问**：为什么 Cookie 模型慎用 extra='forbid'？

<details><summary>看答案</summary>
浏览器会带无关 Cookie，forbid 会误杀正常请求。
</details>

## 3. 复用场景

登录态相关接口共用会话 Cookie 模型；偏好相关接口共用偏好模型；也可合并成一个大模型。

模型即契约：前端种 Cookie 时对照模型字段名和格式，不会种错名。

**问**：和查询参数模型的区别？

<details><summary>看答案</summary>
只有来源标注不同（Cookie() vs Query()），其余同构。
</details>

## 4. 完整示例

运行 `examples/stage1/15_cookie_param_models.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from typing import Annotated
from fastapi import Cookie
from pydantic import BaseModel

class SessionCookies(BaseModel):
    session_id: str | None = None
    theme: str = "light"
    lang: str = "zh"

@app.get("/me")
def me(cookies: Annotated[SessionCookies, Cookie()]):
    return cookies.model_dump()
```

## 5. 常见坑

- Cookie 模型开 extra='forbid' 误杀请求。
- 字段必填无默认值，匿名请求 422。
- Cookie 名连字符没用 alias 映射。

## 6. 项目对照（agent-starter）

- 网页版 Agent 的会话、主题、语言三个 Cookie 收成 SessionCookies 模型，各接口统一注入。
- 切记别对 Cookie 模型开 extra='forbid'，浏览器杂 Cookie 会误伤。
- 模型字段给默认值，匿名访问（无 Cookie）也能正常走默认主题/语言。

## 总结

一句话：**一组 Cookie 打包成 BaseModel，用 Cookie() 注入**。和查询/表单模型统一思路，默认值处理偏好类 Cookie。

## 本章自检

- [ ] 能定义并注入 Cookie 模型
- [ ] 知道 extra 策略与查询模型的差异原因
