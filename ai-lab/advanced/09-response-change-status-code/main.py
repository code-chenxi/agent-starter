# 运行（在 ai-lab 目录下执行）：uv run fastapi dev advanced/09-response-change-status-code/main.py
"""阶段 2 / 09-response-change-status-code：运行时修改响应状态码。

装饰器里写的是默认状态码；想按情况改（比如已存在回 200、新建回 201），
又不想放弃 response_model 的过滤，就声明一个 Response 参数改它的 status_code。
启动方式：在 ai-lab 目录执行 `uv run fastapi dev advanced/09-response-change-status-code/main.py`
"""

from fastapi import Depends, FastAPI, Response, status
from pydantic import BaseModel

app = FastAPI()

# 内存里假装存了几个任务，key 是任务 id，值是任务内容。
tasks = {"foo": "Listen to the Bar Fighters"}


# 装饰器上的 status_code=200 是默认码；函数里拿到临时响应 response，
# 发现任务不存在、需要新建时，把 response.status_code 改成 201。
# 返回值照常 return，框架把临时响应里的状态码合并进最终响应。
@app.put("/get-or-create-task/{task_id}", status_code=200)
def get_or_create_task(task_id: str, response: Response):
    if task_id not in tasks:
        tasks[task_id] = "This didn't exist before"
        response.status_code = status.HTTP_201_CREATED
    return tasks[task_id]


# 改状态码和 response_model 可以同时用：状态码照改，
# 返回数据仍会被模型过滤，internal 字段不会发给客户端。
class Task(BaseModel):
    title: str


tasks_with_model: dict[str, dict] = {"foo": {"title": "Listen to the Bar Fighters", "internal": "secret"}}


@app.put("/get-or-create-task-model/{task_id}", status_code=200, response_model=Task)
def get_or_create_task_with_model(task_id: str, response: Response):
    if task_id not in tasks_with_model:
        tasks_with_model[task_id] = {"title": "This didn't exist before", "internal": "secret"}
        response.status_code = status.HTTP_201_CREATED
    return tasks_with_model[task_id]


# Response 参数也能声明在依赖项里，由依赖来决定状态码。
# 注意依赖和函数改的是同一份临时响应，谁最后写谁生效：
# 依赖先跑、函数后跑，所以函数里再改一次的话以函数里写的为准。
def mark_created_if_missing(task_id: str, response: Response):
    if task_id not in tasks:
        response.status_code = status.HTTP_201_CREATED


@app.put(
    "/get-or-create-task-dependency/{task_id}",
    status_code=200,
    dependencies=[Depends(mark_created_if_missing)],
)
def get_or_create_task_via_dependency(task_id: str):
    if task_id not in tasks:
        tasks[task_id] = "This didn't exist before"
    return tasks[task_id]
