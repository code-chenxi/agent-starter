# 第一步：创建应用与第一个接口 ⭐

清单：[阶段1 01-first-steps](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/first-steps/（MIT 许可）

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

## 安装与环境准备

这一节全部按官方文档来，先在自己电脑上把 FastAPI 装好、跑起来，再看后面的讲解。官方教程用 `uv` 管理项目和依赖（[官方安装说明](https://fastapi.tiangolo.com/zh/tutorial/#install-fastapi)），下面就按 uv 路线走。

<details class="fold-quote"><summary>改用 pip</summary>

如果你更喜欢手动管理虚拟环境和包，请创建并激活一个虚拟环境，然后使用 `pip install "fastapi[standard]"` 安装 FastAPI。

阅读[虚拟环境指南](https://fastapi.tiangolo.com/zh/virtual-environments/)了解详细步骤。

</details>

### 第 1 步：安装 uv

- 适用环境：Windows、PowerShell
- 内容：安装 uv、验证安装结果、更新 uv。
- 官方依据：[uv 安装文档](https://docs.astral.sh/uv/getting-started/installation/)

#### 一、选择安装方式

Windows 下可以使用官方安装脚本或 WinGet 安装，选择其中一种即可。

##### 使用官方安装脚本

打开 PowerShell，执行：

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

命令会下载并执行 uv 官方安装脚本。

安装完成后，关闭当前 PowerShell 窗口，再重新打开一个窗口，检查安装结果：

```powershell
uv --version
```

![uv --version 输出示例](../assets/01-first-steps-uv-version.png)

如果显示 `uv x.x.x` 形式的版本号，说明当前终端已能找到并运行 uv。这里的 `x.x.x` 是版本号占位符，以实际输出为准。

参考：[官方独立安装脚本说明](https://docs.astral.sh/uv/getting-started/installation/#standalone-installer)、[Windows PowerShell 安装脚本](https://astral.sh/uv/install.ps1)

##### 使用 WinGet

如果电脑已能使用 `winget`，也可以在 PowerShell 中执行：

```powershell
winget install --id=astral-sh.uv -e
```

安装完成后，重新打开 PowerShell，再执行 `uv --version` 检查。

参考：[官方 WinGet 安装说明](https://docs.astral.sh/uv/getting-started/installation/#winget)

#### 二、更新 uv

##### 使用官方脚本安装的 uv

```powershell
uv self update
```

##### 使用 WinGet 安装的 uv

```powershell
winget upgrade --id=astral-sh.uv -e
```

更新方式应与安装方式对应。官方独立安装器安装的 uv 支持自行更新；通过包管理器安装的 uv 应使用对应包管理器更新。

更新后可以再次执行 `uv --version` 查看版本。

参考：[官方更新说明](https://docs.astral.sh/uv/getting-started/installation/#upgrading-uv)

### 第 2 步：用 uv 创建项目

```powershell
uv init awesome-project --bare
cd awesome-project
uv add "fastapi[standard]"
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">uv init</span> <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">awesome-project</span> <span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">--bare</span><br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">cd</span> <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">awesome-project</span><br>
<span style="border:2.5px dashed #ec4899;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(236,72,153,.16);color:#ec4899">uv add "fastapi[standard]"</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">uv init</b>：创建一个新的 Python 项目。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">awesome-project</b>：在一个使用此名称的新目录中创建项目。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">--bare</b>：只创建最小的 <code>pyproject.toml</code> 文件，不生成示例 <code>main.py</code>、<code>README.md</code> 或其他文件。你将在本教程的后续步骤中自己创建应用程序文件。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">cd awesome-project</b>：会在添加 FastAPI 之前进入新的项目目录。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">uv</b>：会使用系统中已安装的兼容 Python 版本，或者在需要时下载一个。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #ec4899;border-radius:5px;margin-top:4px;background:rgba(236,72,153,.25)"></span><span><b style="color:#ec4899">uv add</b>：会选择 FastAPI 以及 FastAPI 依赖的所有包的兼容版本。它会把确切版本记录到 <code>uv.lock</code> 中，从而可以稍后在另一台计算机上或部署应用程序时安装相同的包版本。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #ec4899;border-radius:5px;margin-top:4px;background:rgba(236,72,153,.25)"></span><span><b style="color:#ec4899">锁定项目依赖项</b>：创建或更新此文件称为<a href="https://docs.astral.sh/uv/concepts/projects/sync/"><b>锁定</b>项目依赖项</a>。当你添加包时，<code>uv</code> 会自动执行此操作。</span></div>
</div>
</div>

### 第 3 步：添加 FastAPI

`uv add` 会在 `.venv` 中创建项目的虚拟环境，将 FastAPI 添加到 `pyproject.toml`，并创建 `uv.lock`，以便稍后可以安装相同的包版本。`[standard]` 是官方推荐的标准依赖，包含 `fastapi` 命令行工具，后面启动就靠它；引号不要省。

### 第 4 步：新建 `main.py`，写官方最小示例

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
async def root():
    return {"message": "Hello World"}
```

### 第 5 步：启动，浏览器验证

```powershell
uv run fastapi dev main.py
```

看到 `Uvicorn running on http://127.0.0.1:8000` 就说明服务起来了。依次打开三个地址：

- http://127.0.0.1:8000 —— 应看到 `{"message":"Hello World"}`
- http://127.0.0.1:8000/docs —— Swagger UI 交互式 API 文档（下文有官方图）
- http://127.0.0.1:8000/redoc —— ReDoc 备选 API 文档

`fastapi dev` 是开发模式，改代码会自动重启；停服务按 `Ctrl+C`。

三个地址都打开了，前置准备完成，接着往下学。

### 第 6 步：安装 FastAPI 技能（AI Agent 技能）

官方第一步还提到给 AI 编程助手装 FastAPI 技能，装完 FastAPI 后在项目目录运行：

```powershell
uvx library-skills --copy
Test-Path .agents\skills\fastapi
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">uvx</span> <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">library-skills</span> <span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">--copy</span><br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Test-Path .agents\skills\fastapi</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">uvx</b>：uv 临时运行工具的命令，不用先把工具装进项目。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">library-skills</b>：安装技能的工具，把 FastAPI 技能装到项目里给 AI 编程助手用。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">--copy</b>：Windows 关键：默认符号链接常因权限失败，--copy 直接复制文件绕开。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Test-Path .agents\skills\fastapi</b>：验证技能目录在不在，返回 True 说明装好了。</span></div>
</div>
</div>

详细排障见参考文档：[FastAPI 技能安装与排障（Windows）](https://code-chenxi.github.io/agent-starter/docs/learning/reference/windows-fastapi-setup/02-fastapi-skills-install-troubleshoot-windows.html)。

## 官方教程

最简单的 FastAPI 文件可能像下面这样：

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

将其复制到 `main.py` 文件中。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
from fastapi import <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">FastAPI</span><br>
<br>
<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">app = FastAPI()</span><br>
<br>
<br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">@app.get("/")</span><br>
<span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">async def root</span>():<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #ec4899;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(236,72,153,.16);color:#ec4899">return {"message": "Hello World"}</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">from fastapi import FastAPI</b>：从 fastapi 包导入 FastAPI 类，后面创建应用要用它。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">app = FastAPI()</b>：创建应用实例，所有路由都挂在它上面，启动命令找的也是这个变量。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">@app.get("/")</b>：路径操作装饰器：把下面的函数注册成 GET / 接口，约等于 Spring 的 @GetMapping。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">async def root</b>：路径操作函数，请求进来时执行它；函数名随便起，不决定路径。</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #ec4899;border-radius:5px;margin-top:4px;background:rgba(236,72,153,.25)"></span><span><b style="color:#ec4899">return dict</b>：返回的 dict 自动转成 JSON 响应，不用自己序列化。</span></div>
</div>
<div>图：新建 main.py，写官方最小示例</div>
</div>

<div class="project-tree" style="margin:0 0 8px;text-align:center">
<div style="display:inline-block;text-align:left;max-width:100%;width:560px;background:var(--surface);border:1px solid var(--border);border-radius:14px;overflow:hidden;box-shadow:0 8px 24px rgba(0,0,0,.08)">
<div style="display:flex;align-items:center;gap:8px;padding:10px 14px;background:var(--code-bg);border-bottom:1px solid var(--border)">
<span style="width:12px;height:12px;border-radius:50%;background:#ef4444"></span><span style="width:12px;height:12px;border-radius:50%;background:#f59e0b"></span><span style="width:12px;height:12px;border-radius:50%;background:#22c55e"></span>
<span style="margin-left:6px;font-family:var(--font-code);font-size:13.5px;font-weight:700;color:var(--text)">awesome-project/</span>
<span style="margin-left:auto;font-size:12px;color:var(--muted)">项目根目录</span>
</div>
<div style="padding:12px 16px;font-family:var(--font-code);font-size:13.5px;line-height:1.7;overflow-x:auto">
<div style="display:flex;align-items:center;gap:8px;padding:3px 0"><span style="color:var(--muted);white-space:pre">├─ </span><span style="flex:none;display:inline-flex;align-items:center;justify-content:center;min-width:26px;height:18px;padding:0 4px;border-radius:5px;background:rgba(59,130,246,.18);color:#3b82f6;font-size:10px;font-weight:700;letter-spacing:.02em">Py</span><span style="font-weight:500;color:var(--text)">main.py</span><span style="margin-left:auto;flex:none;font-size:12px;color:#22c55e;background:var(--code-bg);border:1px solid var(--border);border-radius:999px;padding:1px 9px">你写的</span></div>
<div style="display:flex;align-items:center;gap:8px;padding:3px 0"><span style="color:var(--muted);white-space:pre">├─ </span><span style="flex:none;display:inline-flex;align-items:center;justify-content:center;min-width:26px;height:18px;padding:0 4px;border-radius:5px;background:rgba(168,85,247,.18);color:#a855f7;font-size:10px;font-weight:700;letter-spacing:.02em">TOML</span><span style="font-weight:500;color:var(--text)">pyproject.toml</span><span style="margin-left:auto;flex:none;font-size:12px;color:#a855f7;background:var(--code-bg);border:1px solid var(--border);border-radius:999px;padding:1px 9px">你维护</span></div>
<div style="display:flex;align-items:center;gap:8px;padding:3px 0"><span style="color:var(--muted);white-space:pre">├─ </span><span style="flex:none;display:inline-flex;align-items:center;justify-content:center;min-width:26px;height:18px;padding:0 4px;border-radius:5px;background:rgba(249,115,22,.18);color:#f97316;font-size:10px;font-weight:700;letter-spacing:.02em">LOCK</span><span style="font-weight:500;color:var(--text)">uv.lock</span><span style="margin-left:auto;flex:none;font-size:12px;color:#f97316;background:var(--code-bg);border:1px solid var(--border);border-radius:999px;padding:1px 9px">uv 生成</span></div>
<div style="display:flex;align-items:center;gap:8px;padding:3px 0"><span style="color:var(--muted);white-space:pre">├─ </span><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2" style="flex:none"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" fill="rgba(245,158,11,.18)"/></svg><span style="font-weight:700;color:var(--text)">.venv/</span><span style="margin-left:auto;flex:none;font-size:12px;color:#f59e0b;background:var(--code-bg);border:1px solid var(--border);border-radius:999px;padding:1px 9px">虚拟环境</span></div>
<div style="display:flex;align-items:center;gap:8px;padding:3px 0"><span style="color:var(--muted);white-space:pre">│&nbsp;&nbsp;&nbsp;├─ </span><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2" style="flex:none"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" fill="rgba(245,158,11,.18)"/></svg><span style="font-weight:500;color:var(--text)">Lib/site-packages/</span><span style="margin-left:auto;flex:none;font-size:12px;color:var(--muted);background:var(--code-bg);border:1px solid var(--border);border-radius:999px;padding:1px 9px">依赖装这里</span></div>
<div style="display:flex;align-items:center;gap:8px;padding:3px 0"><span style="color:var(--muted);white-space:pre">│&nbsp;&nbsp;&nbsp;└─ </span><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2" style="flex:none"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" fill="rgba(245,158,11,.18)"/></svg><span style="font-weight:500;color:var(--text)">Scripts/</span><span style="margin-left:auto;flex:none;font-size:12px;color:var(--muted);background:var(--code-bg);border:1px solid var(--border);border-radius:999px;padding:1px 9px">可执行文件</span></div>
<div style="display:flex;align-items:center;gap:8px;padding:3px 0"><span style="color:var(--muted);white-space:pre">└─ </span><span style="flex:none;display:inline-flex;align-items:center;justify-content:center;min-width:26px;height:18px;padding:0 4px;border-radius:5px;background:rgba(236,72,153,.18);color:#ec4899;font-size:10px;font-weight:700;letter-spacing:.02em">VER</span><span style="font-weight:500;color:var(--text)">.python-version</span><span style="margin-left:auto;flex:none;font-size:12px;color:#f97316;background:var(--code-bg);border:1px solid var(--border);border-radius:999px;padding:1px 9px">uv 生成</span></div>
</div>
</div>
<div style="margin-top:8px;text-align:center;font-size:13px;color:var(--muted)">图：uv 项目目录结构</div>
</div>


> **提示：提示**
>
>
> FastAPI 有一个[官方 VS Code 扩展](https://marketplace.visualstudio.com/items?itemName=FastAPILabs.fastapi-vscode)（以及 Cursor），它提供了很多功能，包括路径操作浏览器、路径操作搜索、测试中的 CodeLens 导航（从测试跳转到定义），以及 FastAPI Cloud 部署和日志，全部都可以在你的编辑器中完成。
>

运行实时服务器：

```console
$ uv run fastapi dev

   FastAPI   Starting development server 🚀

             Searching for package file structure from directories
             with __init__.py files
             Importing from /home/user/code/awesomeapp

    module   🐍 main.py

      code   Importing the FastAPI app object from the module with
             the following code:

             from main import app

       app   Using import string: main:app

    server   Server started at http://127.0.0.1:8000
    server   Documentation at http://127.0.0.1:8000/docs

       tip   Running in development mode, for production use:
             fastapi run

             Logs:

      INFO   Will watch for changes in these directories:
             ['/home/user/code/awesomeapp']
      INFO   Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C
             to quit)
      INFO   Started reloader process [383138] using WatchFiles
      INFO   Started server process [383153]
      INFO   Waiting for application startup.
      INFO   Application startup complete.
```

在输出中，会有一行信息像下面这样：

```hl_lines="4"
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

该行显示了你的应用在本机所提供服务的 URL 地址。

### 查看 { #check-it }

打开浏览器访问 [http://127.0.0.1:8000](http://127.0.0.1:8000)。

你将看到如下的 JSON 响应：

```JSON
{"message": "Hello World"}
```

### 交互式 API 文档 { #interactive-api-docs }

跳转到 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)。

你将会看到自动生成的交互式 API 文档（由 [Swagger UI](https://github.com/swagger-api/swagger-ui) 提供）：

![官方示意图](../assets/01-first-steps-official-index-01-swagger-ui-simple.png)

### 可选的 API 文档 { #alternative-api-docs }

前往 [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)。

你将会看到可选的自动生成文档 （由 [ReDoc](https://github.com/Redocly/redoc) 提供）：

![官方示意图](../assets/01-first-steps-official-index-02-redoc-simple.png)

### OpenAPI { #openapi }

**FastAPI** 使用定义 API 的 **OpenAPI** 标准将你的所有 API 转换成「模式」。

##### 「模式」 { #schema }

「模式」是对事物的一种定义或描述。它并非具体的实现代码，而只是抽象的描述。

##### API「模式」 { #api-schema }

在这种场景下，[OpenAPI](https://github.com/OAI/OpenAPI-Specification) 是一种规定如何定义 API 模式的规范。

「模式」的定义包括你的 API 路径，以及它们可能使用的参数等等。

##### 数据「模式」 { #data-schema }

「模式」这个术语也可能指的是某些数据比如 JSON 的结构。

在这种情况下，它可以表示 JSON 的属性及其具有的数据类型，等等。

##### OpenAPI 和 JSON Schema { #openapi-and-json-schema }

OpenAPI 为你的 API 定义 API 模式。该模式中包含了你的 API 发送和接收的数据的定义（或称为「模式」），这些定义通过 JSON 数据模式标准 **JSON Schema** 所生成。

##### 查看 `openapi.json` { #check-the-openapi-json }

如果你对原始的 OpenAPI 模式长什么样子感到好奇，FastAPI 自动生成了包含所有 API 描述的 JSON（模式）。

你可以直接在：[http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json) 看到它。

它将显示以如下内容开头的 JSON：

```JSON
{
    "openapi": "3.1.0",
    "info": {
        "title": "FastAPI",
        "version": "0.1.0"
    },
    "paths": {
        "/items/": {
            "get": {
                "responses": {
                    "200": {
                        "description": "Successful Response",
                        "content": {
                            "application/json": {

...
```

##### OpenAPI 的用途 { #what-is-openapi-for }

驱动 FastAPI 内置的 2 个交互式文档系统的正是 OpenAPI 模式。

并且还有数十种替代方案，它们全部都基于 OpenAPI。你可以轻松地将这些替代方案中的任何一种添加到使用 **FastAPI** 构建的应用程序中。

你还可以使用它自动生成与你的 API 进行通信的客户端代码。例如 web 前端，移动端或物联网嵌入程序。

### 在 `pyproject.toml` 中配置应用 `entrypoint` { #configure-the-app-entrypoint-in-pyproject-toml }

你可以在 `pyproject.toml` 文件中配置应用的位置，例如：

```toml
[tool.fastapi]
entrypoint = "main:app"
```

该 `entrypoint` 会告诉 `fastapi` 命令按如下方式导入应用：

```python
from main import app
```

如果你的代码结构如下：

```
.
├── backend
│   ├── main.py
│   ├── __init__.py
```

那么你可以将 `entrypoint` 设置为：

```toml
[tool.fastapi]
entrypoint = "backend.main:app"
```

这等价于：

```python
from backend.main import app
```

### 带路径或使用 `--entrypoint` CLI 选项的 `fastapi dev` { #fastapi-dev-with-path-or-with-entrypoint-cli-option }

你也可以把文件路径传给 `fastapi dev` 命令，它会尝试推断要使用的 FastAPI 应用对象：

```console
$ uv run fastapi dev main.py
```

或者，你也可以给 `fastapi dev` 命令传入 `--entrypoint` 选项：

```console
$ uv run fastapi dev --entrypoint main:app
```

但这样每次调用 `fastapi` 命令时都需要记得传入正确的路径\entrypoint。

另外，其他工具可能无法找到它，例如 [VS Code 扩展](https://fastapi.tiangolo.com/zh/tutorial/.editor-support/) 或 [FastAPI Cloud](https://fastapicloud.com)，因此推荐在 `pyproject.toml` 中使用 `entrypoint`。

### 部署你的应用（可选） { #deploy-your-app-optional }

你可以选择用一条命令将 FastAPI 应用部署到 [FastAPI Cloud](https://fastapicloud.com)。🚀

```console
$ uv run fastapi deploy

Deploying to FastAPI Cloud...

✅ Deployment successful!

🐔 Ready the chicken! Your app is ready at https://myapp.fastapicloud.dev
```

CLI 会自动检测你的 FastAPI 应用并将其部署到云端。如果你尚未登录，浏览器会打开以完成认证流程。

就这些！现在你可以通过该 URL 访问你的应用了。✨

### 分步概括 { #recap-step-by-step }

#### 步骤 1：导入 `FastAPI` { #step-1-import-fastapi }

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

`FastAPI` 是一个为你的 API 提供了所有功能的 Python 类。

> **注意：技术细节**
>
>
> `FastAPI` 是直接从 `Starlette` 继承的类。
>
> 你也可以通过 `FastAPI` 使用所有的 [Starlette](https://starlette.dev/) 的功能。
>

#### 步骤 2：创建一个 `FastAPI`「实例」 { #step-2-create-a-fastapi-instance }

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

这里的变量 `app` 会是 `FastAPI` 类的一个「实例」。

这个实例将是创建你所有 API 的主要交互对象。

#### 步骤 3：创建一个*路径操作* { #step-3-create-a-path-operation }

##### 路径 { #path }

这里的「路径」指的是 URL 中从第一个 `/` 起的后半部分。

所以，在一个这样的 URL 中：

```
https://example.com/items/foo
```

...路径会是：

```
/items/foo
```

> **注意：注意**
>
>
> 「路径」也通常被称为「端点」或「路由」。
>

开发 API 时，「路径」是用来分离「关注点」和「资源」的主要手段。

##### 操作 { #operation }

这里的「操作」指的是一种 HTTP「方法」。

下列之一：

* `POST`
* `GET`
* `PUT`
* `DELETE`

...以及更少见的几种：

* `OPTIONS`
* `HEAD`
* `PATCH`
* `TRACE`

在 HTTP 协议中，你可以使用以上的其中一种（或多种）「方法」与每个路径进行通信。

---

在开发 API 时，你通常使用特定的 HTTP 方法去执行特定的行为。

通常使用：

* `POST`：创建数据。
* `GET`：读取数据。
* `PUT`：更新数据。
* `DELETE`：删除数据。

因此，在 OpenAPI 中，每一个 HTTP 方法都被称为「操作」。

我们也打算称呼它们为「操作」。

##### 定义一个*路径操作装饰器* { #define-a-path-operation-decorator }

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

`@app.get("/")` 告诉 **FastAPI** 在它下方的函数负责处理如下访问请求：

* 请求路径为 `/`
* 使用 <dfn title="一种 HTTP GET 方法"><code>get</code> 操作</dfn>

> **注意：`@decorator` 信息**
>
>
> `@something` 语法在 Python 中被称为「装饰器」。
>
> 像一顶漂亮的装饰帽一样，将它放在一个函数的上方（我猜测这个术语的命名就是这么来的）。
>
> 装饰器接收位于其下方的函数并且用它完成一些工作。
>
> 在我们的例子中，这个装饰器告诉 **FastAPI** 位于其下方的函数对应着**路径** `/` 加上 `get` **操作**。
>
> 它是一个「**路径操作装饰器**」。
>

你也可以使用其他的操作：

* `@app.post()`
* `@app.put()`
* `@app.delete()`

以及更少见的：

* `@app.options()`
* `@app.head()`
* `@app.patch()`
* `@app.trace()`

> **提示：提示**
>
>
> 你可以随意使用任何一个操作（HTTP方法）。
>
> **FastAPI** 没有强制要求操作有任何特定的含义。
>
> 此处提供的信息仅作为指导，而不是要求。
>
> 比如，当使用 GraphQL 时通常你所有的动作都通过 `POST` 一种方法执行。
>

#### 步骤 4：定义**路径操作函数** { #step-4-define-the-path-operation-function }

这是我们的「**路径操作函数**」：

* **路径**：是 `/`。
* **操作**：是 `get`。
* **函数**：是位于「装饰器」下方的函数（位于 `@app.get("/")` 下方）。

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

这是一个 Python 函数。

每当 **FastAPI** 接收一个使用 `GET` 方法访问 URL「`/`」的请求时这个函数会被调用。

在这个例子中，它是一个 `async` 函数。

---

你也可以将其定义为常规函数而不使用 `async def`:

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"message": "Hello World"}
```

> **注意：注意**
>
>
> 如果你不知道两者的区别，请查阅 [并发: *赶时间吗？*](https://fastapi.tiangolo.com/zh/tutorial/.async/#in-a-hurry)。
>

#### 步骤 5：返回内容 { #step-5-return-the-content }

```python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}
```

你可以返回一个 `dict`、`list`，像 `str`、`int` 一样的单个值，等等。

你还可以返回 Pydantic 模型（稍后你将了解更多）。

还有许多其他将会自动转换为 JSON 的对象和模型（包括 ORM 对象等）。尝试下使用你最喜欢的一种，它很有可能已经被支持。

#### 步骤 6：部署 { #step-6-deploy-it }

用一条命令将你的应用部署到 **[FastAPI Cloud](https://fastapicloud.com)**：`fastapi deploy`。🎉

##### 关于 FastAPI Cloud { #about-fastapi-cloud }

**[FastAPI Cloud](https://fastapicloud.com)** 由 **FastAPI** 的作者和团队打造。

它以最小的投入简化了 **构建**、**部署** 和 **访问** API 的流程。

它把使用 FastAPI 构建应用的相同**开发者体验**带到了将应用**部署**到云端的过程。🎉

FastAPI Cloud 是 *FastAPI 及其朋友们* 开源项目的主要赞助和资金提供方。✨

##### 部署到其他云服务商 { #deploy-to-other-cloud-providers }

FastAPI 是开源并基于标准的。你可以将 FastAPI 应用部署到你选择的任何云服务商。

按照你的云服务商的指南部署 FastAPI 应用即可。🤓

### 总结 { #recap }

* 导入 `FastAPI`。
* 创建一个 `app` 实例。
* 编写一个**路径操作装饰器**，如 `@app.get("/")`。
* 定义一个**路径操作函数**，如 `def root(): ...`。
* 使用命令 `fastapi dev` 运行开发服务器。
* 可选：使用 `fastapi deploy` 部署你的应用。

## 标注图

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

## 一问一答

**问**：把函数名 `health` 改成 `abc`，接口路径会变吗？

<details><summary>看答案</summary>
不会。路径只由装饰器字符串决定，函数名只影响 /docs 里的 operationId 和日志可读性。
</details>

**问**：路径操作函数返回 dict 后谁负责转 JSON？

<details><summary>看答案</summary>
FastAPI/Starlette 自动序列化并设置 application/json，不用手写。
</details>

**问**：`uvicorn app:app` 两个 app 分别指什么？

<details><summary>看答案</summary>
第一个是模块名（app.py），第二个是模块里的 FastAPI 实例变量名。
</details>

**问**：接口返回 404、422、500 分别是哪一环出的问题？

<details><summary>看答案</summary>
404 路由没匹配上，422 参数校验没过，500 函数内部抛了异常。
</details>

**问**：GET 和 POST 同一路径能共存吗？

<details><summary>看答案</summary>
能，各写一个函数分别用 @app.get / @app.post 装饰即可。
</details>

## 项目对照（agent-starter）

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

## 动手任务

1. 在 Windows 上建 main.py 写官方最小示例，fastapi dev 跑起来，浏览器开 127.0.0.1:8000 和 /docs。
2. 把函数名改掉、再把路径改掉，分别看路径变不变。

## 总结

最小应用三件事：**建实例、装饰器绑路径、返回能转 JSON 的值**。

- `app = FastAPI()` 是骨架，uvicorn 找的就是它。
- 路径只看装饰器字符串，函数名随便起（但要有意义）。
- 返回 dict 自动转 JSON；404/422/500 按流水线定位。

## 本章自检

- [ ] 能在 Windows 上用 uv 装好 FastAPI 并用 `uv run fastapi dev` 跑起官方最小示例
- [ ] 能装 FastAPI 技能并验证
- [ ] 知道 `@app.get` 路径操作装饰器与函数的对应关系
- [ ] 能在浏览器查看 `/`、`/docs`、`/redoc` 并知道各自是什么
- [ ] 知道返回值自动转 JSON
