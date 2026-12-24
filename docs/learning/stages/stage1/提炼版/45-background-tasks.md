# 后台任务：响应先走，杂活随后

清单：[阶段1 45-background-tasks](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/background-tasks/

## 本节目标

- 会用 BackgroundTasks 登记响应后任务
- 知道同步/异步任务函数的执行方式
- 能说清它的可靠性边界

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **注入 BackgroundTasks 参数**：路由参数声明 `background_tasks: BackgroundTasks`，FastAPI 自动注入收集器，不用自己构造。
- **add_task 登记任务**：`background_tasks.add_task(函数, 参数...)`，可登记多个，按登记顺序依次执行。
- **响应后才执行**：客户端先收到响应，任务随后跑。接口耗时只算主逻辑，通知类耗时不进用户等待。
- **同步异步函数都行**：普通函数放线程池执行，async 函数直接 await；别在里面写阻塞事件循环的同步重活。
- **依赖里也能登记**：依赖函数同样可声明 BackgroundTasks 参数登记任务，路由和依赖登记的任务合并执行。
- **进程重启任务就丢**：任务只存在内存里，服务重启/崩溃未执行的直接消失。发邮件这类可容忍，扣款对账绝不能放这里。
- **重活上任务队列**：耗时分钟级、需重试、需跨机器分发的，用 Celery/ARQ 等队列 + 独立 worker，BackgroundTasks 只是进程内小工具。

</details>

## 最小示例

```python
from fastapi import BackgroundTasks, FastAPI

app = FastAPI()
sent: list[str] = []

def write_notification(email: str, message: str) -> None:
    sent.append(f"{email}: {message}")   # 真实场景是发邮件/写文件

@app.post("/notify/{email}")
async def notify(email: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(write_notification, email, "任务完成")
    return {"message": "已受理，通知随后发送"}
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
def write_notification(email: str, message=&quot;&quot;):<br>
&nbsp;&nbsp;&nbsp;&nbsp;with open(&quot;log.txt&quot;, mode=&quot;w&quot;) as f:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;f.write(f&quot;notification for {email}: {message}&quot;)<br>
<br>
@app.post(&quot;/send-notification/{email}&quot;)<br>
async def send_notification(email: str,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">background_tasks: BackgroundTasks</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;background_tasks.<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">add_task(write_notification,</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;email, message=&quot;some notification&quot;)<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">return {&quot;message&quot;: &quot;Notification sent in the background&quot;}</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">注入 BackgroundTasks</b>：官方：参数声明即注入，不用 Depends</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">add_task 登记</b>：登记函数和参数，响应发完后才执行</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">先响应</b>：用户不等杂活，写日志/发邮件这类轻活适合</span></div>
</div>
</div>

## 增补：一问一答（自测题）

1. 后台任务何时执行？
   <details><summary>看答案</summary>
   响应发出之后，在同一进程内。
   </details>
2. 为什么扣款不能放 BackgroundTasks？
   <details><summary>看答案</summary>
   进程重启任务丢失且无重试，可靠性不够。
   </details>
3. 多个任务执行顺序？
   <details><summary>看答案</summary>
   按 add_task 登记顺序依次执行。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**BackgroundTasks 响应先走、杂活随后**。只适合轻量任务，进程重启就丢，可靠队列要用 Celery 类工具。
