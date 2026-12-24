# 教程总览

清单：[阶段1 00-tutorial](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/tutorial/

这一节没有新语法，是官方教程的地图：告诉你教程按什么顺序展开、每节默认你已会什么、以及怎么用自带文档页边学边试。

## 本节目标

- 能说出 /docs、/redoc、/openapi.json 的区别
- 知道教程顺序与本清单编号的对应关系
- 知道 ⭐ 与非 ⭐ 的学法差异
- 遇到写法对不上时先查官网而非旧博客

## 核心要点速览

- **官方教程（tutorial）是主线，进阶（advanced）在其后**：先把 tutorial 51 节按序过完，再碰 advanced。
- **教程默认你会 Python 类型注解**：`def f(x: int) -> str` 这种写法贯穿全程，不熟先补阶段 0 的 0.2。
- **每个应用自带三件套文档**：`/docs`（Swagger UI，可在线试调）、`/redoc`（ReDoc，只读排版）、`/openapi.json`（机器可读的接口描述）。
- **文档不是手写的**：FastAPI 从你的类型注解、参数默认值、Field 描述自动生成 OpenAPI，所以注解写对，文档自动对。
- **教程代码片段可直接复制运行**：官方每节的代码都是完整可跑的最小应用，边看边改参数看 422 报错是最快的学法。
- **⭐ 标记是本项目筛过的必学项**：非 ⭐ 先理解概念、用到再深挖，不必每节都落代码进仓库。
- **查证以官网为准**：仓库里的离线副本只是备份，版本差异时以 fastapi.tiangolo.com 当前页面为准。

## 1. 教程的组织方式

官方教程按「先请求、后响应、再依赖与安全、最后数据库与部署衔接」的顺序排：路径/查询/请求体在前，响应模型、错误处理居中，依赖注入和安全靠后。

这种顺序意味着后面的章节默认你会前面的写法，例如依赖注入一节直接用请求体模型，不再解释 BaseModel。

本清单阶段 1 的编号与官方教程顺序一一对应（00 是 async 与总览两个前置页），按编号学就不会跳步。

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

**问**：/docs、/redoc、/openapi.json 分别是什么？

<details><summary>看答案</summary>
/docs 是可交互试调的 Swagger UI；/redoc 是只读文档页；/openapi.json 是生成前两者的原始 OpenAPI 描述。
</details>

## 2. 自带文档三件套怎么用

`/docs` 里每个接口可展开点 Try it out，填参数直接发请求，返回状态码和 JSON 都能看，省去先写 curl。

参数校验失败时 /docs 会展示 422 的 detail 结构，正好用来理解 loc/msg/type 三个字段的含义。

`/openapi.json` 是给工具用的：生成客户端代码、导入 Postman/Apifox、给 LLM 当工具描述，都从它出发。

生产环境可关文档：`FastAPI(docs_url=None, redoc_url=None)`，但学习阶段务必开着。

```python
app = FastAPI(title='Mock Agent', version='0.1.0')
# title/version 会显示在 /docs 顶部
```

**问**：文档页里的参数类型是从哪来的？

<details><summary>看答案</summary>
从路径操作函数的类型注解和参数声明自动推导，不需要另外维护文档。
</details>

## 3. 学法建议（配合本仓库）

每节先跑 examples/stage1/ 对应示例，改一个参数看报错，再读详细版，最后做自测题。

⭐ 节学完要能指出 agent-starter 里哪行代码用了它；指不出说明还没落到项目，回去对照 app.py。

非 ⭐ 节（如 Cookie 模型）先知道「有这回事、长什么样」，真用到时再回来细看，不阻塞主线。

**问**：教程和进阶（advanced）的先后关系？

<details><summary>看答案</summary>
先 tutorial 主线，后 advanced；advanced 假设你已掌握 tutorial。
</details>

## 4. 版本与查证

FastAPI 迭代快，旧博客里的写法（如 `regex=` 参数）可能已被新版改名（`pattern=`），照抄报错时先查官网对应节。

本仓库学习环境 .venv-learning 里装的版本可用 `python -c "import fastapi; print(fastapi.__version__)"` 查看，示例都按该版本验证过。

## 5. 完整示例

运行 `examples/stage1/00_tutorial.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from fastapi import FastAPI

app = FastAPI(title="Mock Agent")

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
# 启动后浏览器开 /docs 就能看到并试调这个接口
```

## 6. 常见坑

- 跳过类型注解直接学，教程代码看不懂为什么这样写。
- 只看不跑：校验类章节不亲手触发 422，很难记住 detail 结构。
- 拿旧博客代码对照新版官网，参数名对不上还以为自己写错。
- 把 /docs 当摆设——它其实是最快的接口调试工具。

## 7. 项目对照（agent-starter）

- agent-starter 的 app.py 已经能开 /docs：AgentRequest 的字段、/agent 的请求体结构都是自动生成的。
- 学每一节时先在示例文件里试，再对照 app.py 看项目里对应写法在哪（如 Field 校验、HTTPException）。
- 以后给 /agent 加参数时，先想「/docs 里会长什么样」，注解和描述写清楚，前端/调用方就少猜。

## 总结

一句话：**教程按「参数从哪来」组织，文档三件套（/docs、/redoc、/openapi.json）是随身查证工具**。学每节先看官方页、再跑配套示例、最后对照 agent-starter。

## 本章自检

- [ ] 能说出 /docs、/redoc、/openapi.json 的区别
- [ ] 知道教程顺序与本清单编号的对应关系
- [ ] 知道 ⭐ 与非 ⭐ 的学法差异
- [ ] 遇到写法对不上时先查官网而非旧博客
