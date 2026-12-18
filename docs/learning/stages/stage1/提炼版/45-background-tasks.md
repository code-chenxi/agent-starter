# 后台任务：响应先走，杂活随后（清单 阶段1 45-background-tasks）

提炼版。官方教程：https://fastapi.tiangolo.com/tutorial/background-tasks/ 。配套示例：`examples/stage1/45_background_tasks.py`，详细版见 `../详细版/45-background-tasks.md`。

## 一句话理解

发通知、写日志、清理临时文件这类事不该让用户等。`BackgroundTasks` 让响应先返回，任务在**响应发出后**于同一进程内执行。
它适合轻量、丢了也不致命的活；关键业务和长任务要用真正的任务队列。

## 核心要点

- **注入 BackgroundTasks 参数**：路由参数声明 `background_tasks: BackgroundTasks`，FastAPI 自动注入收集器，不用自己构造。
- **add_task 登记任务**：`background_tasks.add_task(函数, 参数...)`，可登记多个，按登记顺序依次执行。
- **响应后才执行**：客户端先收到响应，任务随后跑。接口耗时只算主逻辑，通知类耗时不进用户等待。
- **同步异步函数都行**：普通函数放线程池执行，async 函数直接 await；别在里面写阻塞事件循环的同步重活。
- **依赖里也能登记**：依赖函数同样可声明 BackgroundTasks 参数登记任务，路由和依赖登记的任务合并执行。
- **进程重启任务就丢**：任务只存在内存里，服务重启/崩溃未执行的直接消失。发邮件这类可容忍，扣款对账绝不能放这里。
- **重活上任务队列**：耗时分钟级、需重试、需跨机器分发的，用 Celery/ARQ 等队列 + 独立 worker，BackgroundTasks 只是进程内小工具。

## 最小例子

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

## 和 agent-starter 的关系

agent-starter 里适合后台化的：调用日志落盘、用量统计汇总、会话标题自动生成（调一次小模型总结首句）。
这些都不该拖慢 `/agent` 响应；但回复本身的落库（41 节）是关键数据，要同步写或确保可靠，别随手后台化。

## 自测题

1. 后台任务何时执行？
2. 为什么扣款不能放 BackgroundTasks？
3. 多个任务执行顺序？

<details><summary>答案</summary>

1. 响应发出之后，在同一进程内。
2. 进程重启任务丢失且无重试，可靠性不够。
3. 按 add_task 登记顺序依次执行。

</details>
