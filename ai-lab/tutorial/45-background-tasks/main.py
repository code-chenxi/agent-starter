# 运行（在 ai-lab 目录下执行）：uv run fastapi dev tutorial/45-background-tasks/main.py
"""阶段 1 第 45 节：后台任务。

响应先发给客户端，登记好的任务随后在同一进程里跑。
适合发通知、写日志这类轻活；重活或要跨进程可靠执行请用 Celery 等队列。
"""

import asyncio
from pathlib import Path
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI

app = FastAPI()

# 日志写到本文件同目录，免得散落到启动命令所在的工作目录。
LOG_FILE = Path(__file__).with_name("log.txt")


def write_notification(email: str, message: str = "") -> None:
    """模拟发邮件：把通知内容写进文件（覆盖写）。普通 def 即可。"""
    content = f"notification for {email}: {message}"
    LOG_FILE.write_text(content, encoding="utf-8")


@app.post("/send-notification/{email}")
async def send_notification(email: str, background_tasks: BackgroundTasks):
    """登记任务后立刻返回，客户端不用等写文件完成。"""
    # add_task(函数, 位置参数..., 关键字参数...)，响应发出后才真正执行。
    background_tasks.add_task(write_notification, email, message="some notification")
    return {"message": "Notification sent in the background"}


async def write_notification_async(email: str, message: str = "") -> None:
    """任务函数也可以是 async def，框架会正确 await 它。"""
    await asyncio.sleep(0)  # 模拟一次异步 IO 的让出点
    write_notification(email, message)


@app.post("/send-notification-async/{email}")
async def send_notification_async(email: str, background_tasks: BackgroundTasks):
    """异步版任务的登记方式和同步版完全一样。"""
    background_tasks.add_task(
        write_notification_async, email, message="async notification"
    )
    return {"message": "Async notification sent in the background"}


def write_log(message: str) -> None:
    """追加写日志，供依赖注入版演示多任务合并。"""
    with LOG_FILE.open(mode="a", encoding="utf-8") as log:
        log.write(message)


def get_query(background_tasks: BackgroundTasks, q: str | None = None):
    """依赖里也能声明 BackgroundTasks，和接口拿到的是同一个对象。"""
    if q:
        # 有查询参数时，依赖先登记一条日志任务。
        background_tasks.add_task(write_log, f"found query: {q}\n")
    return q


@app.post("/send-notification-with-query/{email}")
async def send_notification_with_query(
    email: str,
    background_tasks: BackgroundTasks,
    q: Annotated[str | None, Depends(get_query)],
):
    """接口再登记一条；两处任务会合并，响应后按登记顺序一起跑。"""
    background_tasks.add_task(write_log, f"message to {email}\n")
    return {"message": "Message sent", "q": q}
