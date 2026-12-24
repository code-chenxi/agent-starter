# 第一步：创建应用与第一个接口 ⭐

清单：[阶段1 01-first-steps](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/first-steps/

最小 FastAPI 应用就三件事：建 `FastAPI()` 实例、用装饰器把函数绑到路径+方法、返回能转 JSON 的值。剩下全是往这骨架上加参数与校验。

## 前置准备（Windows）

这一节全部按官方文档来，先在自己电脑上把 FastAPI 装好、跑起来，再看后面的讲解。官方教程的安装方式以 `uv` 为主，下面用的是官方同样支持的 pip + 虚拟环境路线（[官方安装说明](https://fastapi.tiangolo.com/tutorial/#install-fastapi)）。

**第 1 步：确认 Python 版本。** 打开 PowerShell，运行：

```powershell
python --version
```

当前版 FastAPI 要求 Python 3.11 以上。版本不够就先去 python.org 装新版，安装时勾选「Add python.exe to PATH」。

**第 2 步：建项目文件夹和虚拟环境。**

```powershell
mkdir fastapi-hello
cd fastapi-hello
python -m venv .venv
.venv\Scripts\Activate.ps1
```

激活成功后，命令行前面会出现 `(.venv)`。如果 PowerShell 报「无法加载文件，因为在此系统上禁止运行脚本」，先运行 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` 再激活。

**第 3 步：安装 FastAPI。**

```powershell
pip install "fastapi[standard]"
```

`[standard]` 是官方推荐的标准依赖，里面包含 Uvicorn 服务器和 `fastapi` 命令行工具，后面启动就靠它。引号不要省，官方特别提醒加引号才能在所有终端里正常工作。

**第 4 步：新建 `main.py`，写官方最小示例。**

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
async def root():
    return {"message": "Hello World"}
```

**第 5 步：启动，浏览器验证。**

```powershell
fastapi dev main.py
```

看到 `Uvicorn running on http://127.0.0.1:8000` 就说明服务起来了。依次打开三个地址：

- http://127.0.0.1:8000 —— 应看到 `{"message":"Hello World"}`
- http://127.0.0.1:8000/docs —— Swagger UI 交互式 API 文档（下文有官方图）
- http://127.0.0.1:8000/redoc —— ReDoc 备选 API 文档

`fastapi dev` 是开发模式，改代码会自动重启；停服务按 `Ctrl+C`。三个地址都打开了，前置准备完成，接着往下学。

## 本节目标

- 能在 Windows 上装好 FastAPI 并用 fastapi dev 跑起官方最小示例
- 能独立写出最小应用并用 TestClient 调通
- 能解释 uvicorn app:app 的含义
- 知道返回值自动转 JSON 的规则
- 能按状态码判断问题出在匹配/校验/函数哪一环

## 核心要点速览

- **`app = FastAPI()` 是应用实例**，所有路由都挂在它上面；uvicorn 启动时找的就是这个变量（`uvicorn app:app` 前一个是模块、后一个是变量名）。
- **`@app.get("/health")` 是路径操作装饰器**：get/post/put/delete 对应 HTTP 方法，括号里是路径；被装饰的函数叫路径操作函数。
- **返回 dict/list/str/int 都会自动转 JSON**，不用自己 json.dumps，也不用设 Content-Type。
- **装饰器在导入时就完成注册**：函数定义处执行 `@app.get(...)` 即把路由登记进 app，请求来了按路径+方法匹配。
- **同一路径不同方法可以各写一个函数**，如 GET /items 查、POST /items 建，互不干扰。
- **启动命令 `uvicorn app:app --reload`**：--reload 改代码自动重启，只适合开发；本仓库示例用 TestClient，不起真服务器。
- **和 Spring 对照**：`@app.get` ≈ `@GetMapping`，返回 dict ≈ 返回对象被 Jackson 序列化，uvicorn ≈ 内嵌 Tomcat。

## 1. 应用实例与路由注册

`FastAPI()` 构造时可传 title、version、description，这些只影响文档展示，不影响路由行为。

装饰器执行顺序就是注册顺序：请求匹配时按注册顺序找第一个路径+方法都对上的（这点在路径参数一节会咬人，固定路径要写在参数路径前面）。

函数本身还是普通函数，可以直接调用做单元测试；装饰器返回的仍是原函数，不像某些框架会包一层。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
from fastapi import FastAPI<br>
<br>
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">app = FastAPI(title="Mock Agent")</span><br>
<br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">@app.get("/health")</span><br>
def <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">health</span>() -&gt; dict:<br>
&nbsp;&nbsp;&nbsp;&nbsp;return <span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">{{"status": "ok"}}</span><br>
<br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">@app.post("/echo")</span><br>
def echo() -&gt; dict:<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {"echo": True}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">app = FastAPI(...)</b>：应用实例，所有路由挂它上面。uvicorn 启动找的就是这个变量。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">@app.get / @app.post</b>：路径操作装饰器，约等于 @GetMapping / @PostMapping。导入时就完成注册。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">health</b>：函数名随便起，不决定路径。路径只看装饰器里的字符串。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">return dict</b>：自动转 JSON，不用自己 dumps，约等于 Spring 返回对象被 Jackson 序列化。</span></div>
</div>
</div>

![交互式 API 文档（Swagger UI，/docs）](../assets/01-first-steps-image01.png)

![备选 API 文档（ReDoc，/redoc）](../assets/01-first-steps-image02.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/first-steps/)（MIT 许可）</small>

**问**：把函数名 `health` 改成 `abc`，接口路径会变吗？

<details><summary>看答案</summary>
不会。路径只由装饰器字符串决定，函数名只影响 /docs 里的 operationId 和日志可读性。
</details>

## 2. 返回值如何变成响应

返回 dict/list → JSON 对象/数组；返回 str → JSON 字符串（带引号）；返回 Pydantic 模型 → 按字段转 JSON。

<div class="code-annot" style="margin:0 0 18px"><div style="display:flex;align-items:center;gap:8px;margin:5px 0"><div style="width:92px;flex:none;font-size:13.5px;color:var(--muted);text-align:right">return dict</div><div style="flex:1;display:flex;gap:3px"><div style="flex:3;background:#f97316;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">{"status": "ok"}</div><div style="flex:1;background:#71717a;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">自动序列化</div><div style="flex:3;background:#16a34a;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">JSON 响应 {"status": "ok"}</div></div></div>
<div style="display:flex;align-items:center;gap:8px;margin:5px 0"><div style="width:92px;flex:none;font-size:13.5px;color:var(--muted);text-align:right">return str</div><div style="flex:1;display:flex;gap:3px"><div style="flex:3;background:#f97316;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">"ok"</div><div style="flex:1;background:#71717a;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">自动序列化</div><div style="flex:3;background:#16a34a;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">JSON 字符串 "ok"（带引号）</div></div></div></div>

默认状态码 200；POST 建资源想返回 201 要在装饰器写 `status_code=201`（第19节）。

返回 None 会得到 `null`；想返回纯文本/HTML 要用专门的 Response 类（进阶主题），默认一律 JSON。

**问**：路径操作函数返回 dict 后谁负责转 JSON？

<details><summary>看答案</summary>
FastAPI/Starlette 自动序列化并设置 application/json，不用手写。
</details>

## 3. 运行方式：uvicorn 与 TestClient

开发运行：`uvicorn app:app --reload`，默认 127.0.0.1:8000；加 `--port 8080` 换端口。

学习与测试用 TestClient：进程内直接调应用，不占端口、不起服务器，示例文件全用它自测。

TestClient 基于 httpx，`client.get('/health')` 返回的响应对象有 status_code、json()、headers，和真请求一致。

**问**：`uvicorn app:app` 两个 app 分别指什么？

<details><summary>看答案</summary>
第一个是模块名（app.py），第二个是模块里的 FastAPI 实例变量名。
</details>

## 4. 第一个接口的完整心智模型

请求进来 → Starlette 按路径+方法匹配路由 → FastAPI 解析参数并校验 → 调用你的函数 → 返回值序列化为 JSON 响应。

<div class="code-annot" style="margin:0 0 18px"><div style="display:flex;align-items:center;gap:8px;margin:5px 0"><div style="width:92px;flex:none;font-size:13.5px;color:var(--muted);text-align:right">请求流水线</div><div style="flex:1;display:flex;gap:3px"><div style="flex:2;background:#2563eb;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">匹配路由</div><div style="flex:2;background:#a855f7;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">解析+校验参数</div><div style="flex:2;background:#16a34a;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">调用你的函数</div><div style="flex:2;background:#f97316;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">返回值转 JSON</div></div></div>
<div style="display:flex;align-items:center;gap:8px;margin:5px 0"><div style="width:92px;flex:none;font-size:13.5px;color:var(--muted);text-align:right">出错定位</div><div style="flex:1;display:flex;gap:3px"><div style="flex:2;background:#dc2626;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">404 匹配环节</div><div style="flex:2;background:#dc2626;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">422 校验环节</div><div style="flex:2;background:#dc2626;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">500 函数内部</div><div style="flex:2;background:#71717a;color:#fff;border-radius:6px;padding:6px 4px;font-size:13.5px;text-align:center;white-space:nowrap;overflow:hidden">200 正常</div></div></div></div>

这一节函数没参数，所以跳过解析校验；后面每一节都是在「解析参数」或「序列化响应」环节加规则。

记住这条流水线，后面遇到 422（校验环节）、404（匹配环节）、500（函数内部）就能定位是哪一环出的问题。

**问**：接口返回 404、422、500 分别是哪一环出的问题？

<details><summary>看答案</summary>
404 路由没匹配上，422 参数校验没过，500 函数内部抛了异常。
</details>

## 5. 完整示例与项目对照

运行 `examples/stage1/01_first_steps.py`，它用 TestClient 自测并打印结果，核心片段就是上面第 1 段的图。

项目对照：

- app.py 里 `app = FastAPI(title="Mock Agent")` 加 `/health`、`/agent` 两个装饰器，就是这一节的全部骨架。
- 以后拆 APIRouter（阶段1 第42节）时，装饰器从 @app 变成 @router，原理不变。
- 函数名 health/agent 不影响路由，只影响 /docs 里的 operationId 和日志可读性，起名要有意义。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

**问**：GET 和 POST 同一路径能共存吗？

<details><summary>看答案</summary>
能，各写一个函数分别用 @app.get / @app.post 装饰即可。
</details>

## 6. 常见坑

- uvicorn 命令里模块名/变量名写错，报 Could not import module。
- 以为函数名决定路径——路径只由装饰器字符串决定。
- 返回了不可 JSON 化的对象（如 set、自定义类实例）导致 500。
- --reload 用在生产或以为改了代码没重启是框架问题。

## 总结

最小应用三件事：**建实例、装饰器绑路径、返回能转 JSON 的值**。

- `app = FastAPI()` 是骨架，uvicorn 找的就是它。
- 路径只看装饰器字符串，函数名随便起（但要有意义）。
- 返回 dict 自动转 JSON；404/422/500 按流水线定位。

## 本章自检

- [ ] 能独立写出最小应用并用 TestClient 调通
- [ ] 能解释 uvicorn app:app 的含义
- [ ] 知道返回值自动转 JSON 的规则
- [ ] 能按状态码判断问题出在匹配/校验/函数哪一环
