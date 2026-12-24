# 调试：断点、日志与定位问题的方法

清单：[阶段1 50-debugging](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/debugging/

接口不对时别靠猜。调试三件套：**看状态码与 detail、打日志、下断点**。FastAPI 的校验错误和异常信息本身就写得很清楚，先读它。
本节讲本地调试流程：uvicorn 热重载、breakpoint()、IDE 断点、TestClient 复现，以及哪些调试手段不能带上生产。

## 本节目标

- 能按状态码分诊问题在哪一环
- 会用 breakpoint/IDE 断点调试
- 会写分级结构化日志定位线上问题

## 核心要点速览

- **先读错误响应**：422 的 detail 精确指出哪个字段什么问题；500 看服务端 traceback 最后一行。多数问题读完就定位了。
- **uvicorn --reload 开发**：`uvicorn app:app --reload` 改代码自动重启；生产环境绝不用 reload（性能与稳定性）。
- **breakpoint() 下断点**：代码里写 `breakpoint()`，运行到此处进 pdb：`n` 下一行、`s` 步入、`p 变量` 查看、`c` 继续、`l` 看上下文。
- **IDE 断点更顺手**：VS Code/PyCharm 配调试启动 uvicorn，图形化看变量与调用栈；openidea 里给 app 配一个 Debug 运行配置即可。
- **日志代替 print**：用 `logging` 分级输出（DEBUG/INFO/WARNING/ERROR），带时间与模块名；print 调试完容易忘删且无分级。
- **TestClient 复现最小化**：把出问题请求写成一条测试用例复现，修完它就变成回归测试（49 节），一举两得。
- **raise_server_exceptions=False**：想看 500 响应长什么样时关掉异常直抛；平时保持默认让 traceback 直接暴露。
- **文档页在线试调**：`/docs` 里直接发请求看真实响应与校验提示，排查参数形状问题最快。

## 1. 代码骨架（与配套示例对应）

先看骨架再逐节拆解；完整可运行版在配套示例里，含断言验证。

```python
import logging
from fastapi import FastAPI

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
app = FastAPI()

@app.post("/agent")
async def agent(payload: dict):
    logger.info("收到请求: %s", payload)
    # breakpoint()  # 取消注释：运行到此处进 pdb，p payload 查看，c 继续
    text = payload.get("text", "")
    return {"echo": text}
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
import logging<br>
logger = logging.getLogger(__name__)<br>
<br>
@app.post(&quot;/agent&quot;)<br>
def agent(req: AgentRequest):<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">logger.info(&quot;agent 调用开始 text=%s&quot;, req.text)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">breakpoint()</span>  # 断在这里看变量<br>
&nbsp;&nbsp;&nbsp;&nbsp;return run(req)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">结构化日志</b>：官方：日志带上下文，线上不用断点靠它定位</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">breakpoint()</b>：代码里埋断点，IDE 里也能打，停下看变量和调用栈</span></div>
</div>
</div>

![FastAPI 官方文档示意图](../assets/50-debugging-image01.png)

![FastAPI 官方文档示意图](../assets/50-debugging-image02.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/debugging/)（MIT 许可）</small>

**问**：500 先看什么？

<details><summary>看答案</summary>
服务端 traceback 最后一行与自己代码的帧。
</details>

## 2. 按状态码分诊

- **422**：请求形状不对，读 detail 的 loc（字段位置）与 msg，多半是字段名、类型、必填问题。
- **401/403**：认证/权限，查请求头带没带、token 过期没、依赖逻辑。
- **404**：路径拼错或路由没注册；42 节拆分后把 prefix 叠加算全。
- **500**：服务端异常，看 uvicorn 终端的 traceback，从最后一行往上找自己代码的那一帧。
- **200 但结果不对**：逻辑问题，下断点或加日志看中间值。

先分诊再动手，能省一半时间。

**问**：复现 bug 的最佳载体？

<details><summary>看答案</summary>
一条 TestClient 测试用例，修完作回归。
</details>

## 3. 断点调试：breakpoint 与 IDE

`breakpoint()` 是 Python 内置的，零配置进 pdb。常用命令：`l` 看源码上下文、`p 表达式` 求值、`n` 执行下一行、`s` 步入函数、`r` 运行到函数返回、`c` 继续、`q` 退出。IDE 调试则配一个启动配置直接以 Debug 模式跑 uvicorn，断点点在行号旁，变量面板实时看。注意异步代码断点会暂停整个事件循环，调试期间其他请求都会等——本地无所谓，别在生产这么干。

**问**：日志里绝不能打什么？

<details><summary>看答案</summary>
密码、token、API Key 等凭据。
</details>

## 4. 日志：分级与结构化

```python
import logging
logger = logging.getLogger(__name__)
logger.info("agent 调用开始 user=%s", username)
logger.warning("工具执行失败 tool=%s err=%s", tool, err)
logger.exception("未捕获异常")   # 在 except 里用，自动带 traceback
```

INFO 记关键节点，WARNING 记可恢复异常，ERROR 记失败，DEBUG 记细节（生产关掉）。日志里别打密码、token、完整 API Key。39 节的中间件日志（路径/状态/耗时）加业务日志，基本能还原一次请求的完整轨迹。

## 5. 最小复现：从请求到测试

拿到出问题请求的输入后，先在 TestClient 里写一条最小用例复现，再下断点定位，修完保留用例作回归。这比在浏览器里反复点靠谱：输入固定、结果可断言、以后重构自动把关。模型输出相关 bug 把当时的原始输出存进用例做 fixture，离线可复现。

## 6. 常见假 bug

- 改了代码没重启：没开 --reload 或 reload 没监听到（改的是被 import 的模块通常能监听，改配置/环境变量不能）。
- 端口上跑的是旧进程：新 uvicorn 因端口占用启动失败，你测的还是旧的。
- 前端缓存旧 JS：接口没问题，页面逻辑是旧的，强刷或看 Network 面板。
- 环境变量没生效：.env 改了但进程没重启，或读的是系统环境里的旧值。

排查顺序：确认进程、确认代码版本、确认输入、再怀疑逻辑。

## 7. 示例验证点

配套示例演示：正常接口日志输出；故意抛异常的接口在 `raise_server_exceptions=False` 时返回 500 可断言；默认模式下异常直抛可捕获。breakpoint 用法写在注释里，本地取消注释即可体验 pdb，本示例自动运行不交互。

## 8. 线上问题怎么查（不用断点）

生产环境不能下断点停服务，靠三样东西：结构化日志（带请求 ID 串联一次请求）、错误监控（Sentry 类工具收集 traceback 与上下文）、健康与指标接口。查线上 bug 的顺序：先从日志/监控拿到 traceback 与触发输入，再在本地用 TestClient 写用例复现，修完随回归测试一起发版。需要临时加日志时用 DEBUG 级别开关控制，发版后能关，别把临时 print 留在代码里。

## 9. 常见坑

- 靠 print 猜逻辑，调完忘删，生产日志被刷屏。
- 500 只看前端报错不看服务端 traceback，绕圈子。
- 生产开 --reload 或留 breakpoint()，请求被挂起。
- 日志里打印 token/密钥，日志泄露等于凭据泄露。
- 没确认测的是哪个进程/哪版代码，改了半天没生效。

## 10. 落到 agent-starter

agent-starter 调试落地方案：openidea 里配两个运行配置——uvicorn --reload 日常开发、Debug 模式断点调试；
logging 统一格式（时间+级别+模块），/agent 记录工具名与耗时不记录敏感原文；每个 bug 修复附带回归用例。接真实模型后，模型原始输出在 DEBUG 级别记录，排查结构化输出解析失败时打开。

## 总结

一句话：**先按状态码分诊（404 匹配/422 校验/500 函数），再断点或日志定位**。最小复现转成测试防回归。

## 本章自检

- [ ] 能按状态码分诊问题在哪一环
- [ ] 会用 breakpoint/IDE 断点调试
- [ ] 会写分级结构化日志定位线上问题
