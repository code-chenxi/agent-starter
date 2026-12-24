# 第一步：创建应用与第一个接口 ⭐

清单：[阶段1 01-first-steps](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/first-steps/

## 本节目标

- 能在 Windows 上用 uv 装好 FastAPI 并用 `uv run fastapi dev` 跑起官方最小示例
- 能装 FastAPI 技能并验证
- 知道 `@app.get` 路径操作装饰器与函数的对应关系
- 能在浏览器查看 `/`、`/docs`、`/redoc` 并知道各自是什么
- 知道返回值自动转 JSON

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **`app = FastAPI()` 是应用实例**，所有路由都挂在它上面；uvicorn 启动时找的就是这个变量（`uvicorn app:app` 前一个是模块、后一个是变量名）。
- **`@app.get("/health")` 是路径操作装饰器**：get/post/put/delete 对应 HTTP 方法，括号里是路径；被装饰的函数叫路径操作函数。
- **返回 dict/list/str/int 都会自动转 JSON**，不用自己 json.dumps，也不用设 Content-Type。
- **装饰器在导入时就完成注册**：函数定义处执行 `@app.get(...)` 即把路由登记进 app，请求来了按路径+方法匹配。
- **同一路径不同方法可以各写一个函数**，如 GET /items 查、POST /items 建，互不干扰。
- **启动命令 `uvicorn app:app --reload`**：--reload 改代码自动重启，只适合开发；本仓库示例用 TestClient，不起真服务器。
- **和 Spring 对照**：`@app.get` ≈ `@GetMapping`，返回 dict ≈ 返回对象被 Jackson 序列化，uvicorn ≈ 内嵌 Tomcat。

</details>

## 前置准备（Windows）

官方用 uv 管理项目，PowerShell 依次运行：

```powershell
irm https://astral.sh/uv/install.ps1 | iex   # 装 uv，装完重开终端
uv --version                                 # 验证
uv init awesome-project --bare               # 建项目
cd awesome-project
uv add "fastapi[standard]"                   # 加 FastAPI（自动建 .venv 并锁版本）
uv run fastapi dev main.py                   # 写好 main.py 后启动
uvx library-skills --copy                    # 装 FastAPI 技能
Test-Path .agents\skills\fastapi            # 返回 True 即装好
```

浏览器验 http://127.0.0.1:8000 、/docs、/redoc 三个地址。uv 安装更新细节见站内参考：[uv 安装与更新（Windows）](../../../reference/windows-fastapi-setup/01-uv安装与更新-Windows.md)；技能排障见[参考文档](https://code-chenxi.github.io/agent-starter/docs/learning/reference/windows-fastapi-setup/02-fastapi-skills-install-troubleshoot-windows.html)。不用 uv 时手动建虚拟环境 `pip install "fastapi[standard]"` 也行，官方同样支持。

## 最小示例

```python
from fastapi import FastAPI

app = FastAPI(title="Mock Agent")

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

@app.post("/echo")
def echo() -> dict:
    return {"echo": True}
```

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

完整可运行示例：`examples/stage1/01_first_steps.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- app.py 里 `app = FastAPI(title="Mock Agent")` 加 `/health`、`/agent` 两个装饰器，就是这一节的全部骨架。
- 以后拆 APIRouter（阶段1 第42节）时，装饰器从 @app 变成 @router，原理不变。
- 函数名 health/agent 不影响路由，只影响 /docs 里的 operationId 和日志可读性，起名要有意义。

## 一问一答（自测题）

1. `uvicorn app:app` 两个 app 分别指什么？
   <details><summary>看答案</summary>
   第一个是模块名（app.py），第二个是模块里的 FastAPI 实例变量名。
   </details>
2. 路径操作函数返回 dict 后谁负责转 JSON？
   <details><summary>看答案</summary>
   FastAPI/Starlette 自动序列化并设置 application/json，不用手写。
   </details>
3. GET 和 POST 同一路径能共存吗？
   <details><summary>看答案</summary>
   能，各写一个函数分别用 @app.get / @app.post 装饰即可。
   </details>

## 动手任务

1. 在 Windows 上建 main.py 写官方最小示例，fastapi dev 跑起来，浏览器开 127.0.0.1:8000 和 /docs。
2. 把函数名改掉、再把路径改掉，分别看路径变不变。

## 总结

最小应用三件事：**建实例、装饰器绑路径、返回能转 JSON 的值**。路径只看装饰器字符串；404 匹配、422 校验、500 函数内部，按流水线定位。
