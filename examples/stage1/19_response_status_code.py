"""清单 阶段1 19-response-status-code：响应状态码。
运行：.venv-learning/bin/python examples/stage1/19_response_status_code.py
"""
from fastapi import FastAPI, Response, status
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI(title="status-code demo")


class TaskIn(BaseModel):
    title: str


class TaskOut(TaskIn):
    id: int


_tasks: dict[int, TaskOut] = {}
_next_id = 1


# 创建成功用 201 Created，而不是默认的 200；用 status 常量比裸数字可读
@app.post("/tasks/", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(task: TaskIn) -> TaskOut:
    global _next_id
    created = TaskOut(id=_next_id, **task.model_dump())
    _tasks[_next_id] = created
    _next_id += 1
    return created


# 异步受理（已排队、还没做完）用 202 Accepted，Agent 长任务常用
@app.post("/tasks/{task_id}/run", status_code=status.HTTP_202_ACCEPTED)
def run_task(task_id: int):
    return {"task_id": task_id, "state": "queued"}


# 删除成功且无返回体用 204 No Content：函数不要 return 内容
@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int):
    _tasks.pop(task_id, None)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# 需要按情况改状态码时，注入 Response 参数后改 status_code（仍可 return 数据）
@app.get("/tasks/{task_id}/peek")
def peek_task(task_id: int, response: Response):
    if task_id not in _tasks:
        response.status_code = status.HTTP_404_NOT_FOUND
        return {"detail": "task not found"}
    return _tasks[task_id].model_dump()


if __name__ == "__main__":
    client = TestClient(app)
    r = client.post("/tasks/", json={"title": "写周报"})
    print("POST /tasks/ ->", r.status_code, r.json())
    assert r.status_code == 201 and r.json()["id"] == 1

    r = client.post("/tasks/1/run")
    print("POST /tasks/1/run ->", r.status_code, r.json())
    assert r.status_code == 202

    r = client.get("/tasks/99/peek")
    print("GET /tasks/99/peek ->", r.status_code, r.json())
    assert r.status_code == 404

    r = client.delete("/tasks/1")
    print("DELETE /tasks/1 ->", r.status_code, repr(r.text))
    assert r.status_code == 204 and r.text == ""
    print("OK 19-response-status-code")
