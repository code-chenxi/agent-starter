# 调试：断点、日志与定位问题的方法

清单：[阶段1 50-debugging](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/debugging/

## 本节目标

- 能按状态码分诊问题在哪一环
- 会用 breakpoint/IDE 断点调试
- 会写分级结构化日志定位线上问题

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **先读错误响应**：422 的 detail 精确指出哪个字段什么问题；500 看服务端 traceback 最后一行。多数问题读完就定位了。
- **uvicorn --reload 开发**：`uvicorn app:app --reload` 改代码自动重启；生产环境绝不用 reload（性能与稳定性）。
- **breakpoint() 下断点**：代码里写 `breakpoint()`，运行到此处进 pdb：`n` 下一行、`s` 步入、`p 变量` 查看、`c` 继续、`l` 看上下文。
- **IDE 断点更顺手**：VS Code/PyCharm 配调试启动 uvicorn，图形化看变量与调用栈；openidea 里给 app 配一个 Debug 运行配置即可。
- **日志代替 print**：用 `logging` 分级输出（DEBUG/INFO/WARNING/ERROR），带时间与模块名；print 调试完容易忘删且无分级。
- **TestClient 复现最小化**：把出问题请求写成一条测试用例复现，修完它就变成回归测试（49 节），一举两得。
- **raise_server_exceptions=False**：想看 500 响应长什么样时关掉异常直抛；平时保持默认让 traceback 直接暴露。
- **文档页在线试调**：`/docs` 里直接发请求看真实响应与校验提示，排查参数形状问题最快。

</details>

## 最小示例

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

## 增补：一问一答（自测题）

1. 422 响应先看哪里？
   <details><summary>看答案</summary>
   detail 数组，指出字段位置与错误原因。
   </details>
2. breakpoint() 进 pdb 后常用命令？
   <details><summary>看答案</summary>
   n 下一行、s 步入、p 变量、c 继续。
   </details>
3. 为什么生产不用 --reload？
   <details><summary>看答案</summary>
   文件监听开销与自动重启风险，生产用多 worker 稳定运行。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**先按状态码分诊（404 匹配/422 校验/500 函数），再断点或日志定位**。最小复现转成测试防回归。
