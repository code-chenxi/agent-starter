# 教程总览

清单：[阶段1 00-tutorial](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/

这一节没有新语法，是官方教程的地图：告诉你教程按什么顺序展开、每节默认你已会什么、以及怎么用自带文档页边学边试。

## 本节目标

- 能说出 /docs、/redoc、/openapi.json 的区别
- 知道教程顺序与本清单编号的对应关系
- 知道 ⭐ 与非 ⭐ 的学法差异
- 遇到写法对不上时先查官网而非旧博客

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **官方教程（tutorial）是主线，进阶（advanced）在其后**：先把 tutorial 51 节按序过完，再碰 advanced。
- **教程默认你会 Python 类型注解**：`def f(x: int) -> str` 这种写法贯穿全程，不熟先补阶段 0 的 0.2。
- **每个应用自带三件套文档**：`/docs`（Swagger UI，可在线试调）、`/redoc`（ReDoc，只读排版）、`/openapi.json`（机器可读的接口描述）。
- **文档不是手写的**：FastAPI 从你的类型注解、参数默认值、Field 描述自动生成 OpenAPI，所以注解写对，文档自动对。
- **教程代码片段可直接复制运行**：官方每节的代码都是完整可跑的最小应用，边看边改参数看 422 报错是最快的学法。
- **⭐ 标记是本项目筛过的必学项**：非 ⭐ 先理解概念、用到再深挖，不必每节都落代码进仓库。
- **查证以官网为准**：仓库里的离线副本只是备份，版本差异时以 fastapi.tiangolo.com 当前页面为准。

</details>

## 最小示例

```python
from fastapi import FastAPI

app = FastAPI(title="Mock Agent")

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
# 启动后浏览器开 /docs 就能看到并试调这个接口
```

完整可运行示例：`examples/stage1/00_tutorial.py`（TestClient 自测，直接运行看输出）。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
app = FastAPI(<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">title=&quot;Mock Agent&quot;</span>)<br>
<br>
<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">@app.get(&quot;/health&quot;)</span><br>
def health() -&gt; dict:<br>
&nbsp;&nbsp;&nbsp;&nbsp;return <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">{&quot;status&quot;: &quot;ok&quot;}</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">title</b>：显示在 /docs 文档页顶部，纯文档元数据，不影响路由</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">@app.get</b>：装饰器注册路由，约等于 Spring 的 @GetMapping</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">return dict</b>：自动转 JSON，同时生成 OpenAPI 响应描述</span></div>
</div>
</div>

## 项目对照（agent-starter）

- agent-starter 的 app.py 已经能开 /docs：AgentRequest 的字段、/agent 的请求体结构都是自动生成的。
- 学每一节时先在示例文件里试，再对照 app.py 看项目里对应写法在哪（如 Field 校验、HTTPException）。
- 以后给 /agent 加参数时，先想「/docs 里会长什么样」，注解和描述写清楚，前端/调用方就少猜。

## 增补：一问一答（自测题）

1. /docs、/redoc、/openapi.json 分别是什么？
   <details><summary>看答案</summary>
   /docs 是可交互试调的 Swagger UI；/redoc 是只读文档页；/openapi.json 是生成前两者的原始 OpenAPI 描述。
   </details>
2. 文档页里的参数类型是从哪来的？
   <details><summary>看答案</summary>
   从路径操作函数的类型注解和参数声明自动推导，不需要另外维护文档。
   </details>
3. 教程和进阶（advanced）的先后关系？
   <details><summary>看答案</summary>
   先 tutorial 主线，后 advanced；advanced 假设你已掌握 tutorial。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**教程按「参数从哪来」组织，文档三件套（/docs、/redoc、/openapi.json）是随身查证工具**。学每节先看官方页、再跑配套示例、最后对照 agent-starter。
