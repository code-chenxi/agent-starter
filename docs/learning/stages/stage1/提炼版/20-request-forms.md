# 表单请求

清单：[阶段1 20-request-forms](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/request-forms/

## 本节目标

- 能说清表单编码与 JSON 编码的区别，以及各自适用场景。
- 会用 `Annotated[..., Form()]` 声明带校验的表单字段。
- 知道 python-multipart 的作用，客户端发送方式不会用错。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- JSON 接口字段靠模型或裸参数推断；表单字段必须显式写 `Annotated[str, Form()]`，否则会被当查询参数。
- 表单编码长得像查询串：`username=ada&password=s3cret`，放在请求体里，Content-Type 是 `application/x-www-form-urlencoded`。
- **必须装 `python-multipart`** 才能解析表单与文件，没装时接口直接报错，这是新手最常见的坑。
- `Form()` 与 `Query()/Path()` 用法一致：`min_length`、`ge/le`、默认值、可选字段都能写，校验失败同样 422。
- 表单值全是字符串，`score: int` 会自动把 `"5"` 转成 `5`，转不了 422。
- 客户端发送方式：浏览器原生 `<form>`、curl 用 `-d`、TestClient/httpx 用 `data=`；**用 `json=` 发表单接口必然 422**。
- 什么时候用表单：OAuth2 密码模式登录（规范要求）、对接只支持表单的第三方、简单 HTML 页面提交。
- 什么时候不用：自家前后端 API 优先 JSON，结构化、嵌套、类型都更清楚；表单只适合扁平键值。
- 密码字段照样只进不出：响应、日志里都不回显，示例用断言验证了这一点。

</details>

## 最小示例

```python
from typing import Annotated
from fastapi import Form

@app.post("/login")
def login(username: Annotated[str, Form()],
          password: Annotated[str, Form()]):
    return {"username": username, "token_type": "bearer"}
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&quot;/login&quot;)<br>
def login(username: Annotated[str, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Form()</span>],<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;password: Annotated[str, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Form()</span>]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;username&quot;: username}<br>
# 客户端: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">data={</span>&quot;username&quot;: &quot;ada&quot;, &quot;password&quot;: &quot;...&quot;}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Form()</b>：声明字段从表单编码取，约等于 Spring 的 @RequestParam 表单绑定</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">表单字段</b>：Content-Type 是 application/x-www-form-urlencoded，不是 JSON</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">data=</b>：客户端用 data= 发表单，json= 发 JSON，别混</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 现在 `/agent` 是 JSON 接口，保持不变；将来加登录时，`POST /login` 按 OAuth2 规范必须是表单，这节是前置。
- 若做一个无 JS 的极简调试页（原生 form 提交 prompt），后端就得收表单；正式前端仍走 JSON。
- 类比 Spring：`@ModelAttribute` 绑表单、`@RequestBody` 绑 JSON，FastAPI 的 `Form()` 对应前者。
- 表单字段多起来就该升级成表单模型（下一节 21），别在函数签名里堆十几个 `Form()`。

## 增补：一问一答（自测题）

1. 表单接口用 `json=` 发送会怎样，为什么？
   <details><summary>看答案</summary>
   422。Content-Type 对不上，框架按表单编码解析不到字段。
   </details>
2. 没装 python-multipart 时表单接口会怎样？
   <details><summary>看答案</summary>
   解析直接失败报错，表单与文件上传都依赖它。
   </details>
3. 自家 API 为什么优先 JSON 而不是表单？
   <details><summary>看答案</summary>
   JSON 支持嵌套结构与明确类型，表单只有扁平字符串键值。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**表单字段用 Form() 声明，编码是 urlencoded 不是 JSON**。OAuth2 登录就是表单，客户端 data= 与 json= 不能混。

## 延伸

下一节 21-request-form-models 把一堆 Form 字段收进一个模型。
