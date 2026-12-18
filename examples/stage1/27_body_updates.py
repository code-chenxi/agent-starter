"""清单 阶段1 27-body-updates：请求体更新 PUT 全量替换 / PATCH 部分更新。
运行：.venv-learning/bin/python examples/stage1/27_body_updates.py
"""
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI(title="body-updates demo")


class Task(BaseModel):
    title: str
    done: bool = False
    note: str | None = None


# PATCH 的入参模型：所有字段可选，只传要改的
class TaskPatch(BaseModel):
    title: str | None = None
    done: bool | None = None
    note: str | None = None


tasks: dict[int, Task] = {1: Task(title="写周报", done=False, note="周五前")}


@app.get("/tasks/{task_id}", response_model=Task)
def get_task(task_id: int):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="task not found")
    return tasks[task_id]


# PUT：全量替换，请求体就是新对象的完整状态，缺字段按默认值/报错处理
@app.put("/tasks/{task_id}", response_model=Task)
def replace_task(task_id: int, task: Task):
    tasks[task_id] = task
    return task


# PATCH：部分更新，exclude_unset 只取客户端真正传了的字段
@app.patch("/tasks/{task_id}", response_model=Task)
def patch_task(task_id: int, patch: TaskPatch):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="task not found")
    stored = tasks[task_id]
    update = patch.model_dump(exclude_unset=True)
    updated = stored.model_copy(update=update)
    tasks[task_id] = updated
    return updated


if __name__ == "__main__":
    client = TestClient(app)
    print("初始 ->", client.get("/tasks/1").json())

    # PATCH 只改 done，title/note 保持不变
    r = client.patch("/tasks/1", json={"done": True})
    print("PATCH {done:true} ->", r.json())
    assert r.json() == {"title": "写周报", "done": True, "note": "周五前"}

    # PATCH 显式传 note=null：exclude_unset 能区分「没传」与「传了 null」
    r = client.patch("/tasks/1", json={"note": None})
    print("PATCH {note:null} ->", r.json())
    assert r.json()["note"] is None and r.json()["done"] is True

    # PUT 全量替换：没传 note/done 就回到默认值，旧值被冲掉
    r = client.put("/tasks/1", json={"title": "写月报"})
    print("PUT {title:写月报} ->", r.json())
    assert r.json() == {"title": "写月报", "done": False, "note": None}

    # PUT 缺必填 title -> 422
    r = client.put("/tasks/1", json={"done": True})
    print("PUT 缺 title ->", r.status_code)
    assert r.status_code == 422
    print("OK 27-body-updates")
