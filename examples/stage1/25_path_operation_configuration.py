"""清单 阶段1 25-path-operation-configuration：路径操作配置（tags/summary/描述/弃用等）。
运行：.venv-learning/bin/python examples/stage1/25_path_operation_configuration.py
"""
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI(title="path-op-config demo")


class TaskOut(BaseModel):
    id: int
    title: str


# tags 分组、summary 短标题、description 长说明、response_description 响应说明
@app.get(
    "/tasks/{task_id}",
    response_model=TaskOut,
    tags=["tasks"],
    summary="按 id 查任务",
    description="返回单个任务的详情。任务不存在时返回 404，"
                "调用方应先用列表接口确认 id。",
    response_description="查到的任务对象",
)
def get_task(task_id: int):
    """函数 docstring 也会成为 description（与显式参数二选一，显式优先）。"""
    return {"id": task_id, "title": "写周报"}


# deprecated=True：文档里标灰提示弃用，但接口仍可调用，迁移期用
@app.get("/old-tasks", tags=["tasks"], deprecated=True,
         summary="旧版任务列表（已弃用，请用 /tasks/）")
def old_tasks():
    return []


# include_in_schema=False：接口存在但不进 OpenAPI 文档（内部接口常用）
@app.get("/internal/health-detail", include_in_schema=False)
def health_detail():
    return {"db": "ok", "queue": 0}


# operation_id：给生成客户端用的方法名，默认由函数名+路径生成，可显式指定
@app.post("/tasks/", tags=["tasks"], operation_id="createTask",
          summary="创建任务")
def create_task(title: str):
    return {"id": 1, "title": title}


if __name__ == "__main__":
    client = TestClient(app)
    print("GET /tasks/1 ->", client.get("/tasks/1").json())
    assert client.get("/tasks/1").json() == {"id": 1, "title": "写周报"}

    # 弃用接口仍可调用
    assert client.get("/old-tasks").status_code == 200
    # 隐藏接口也可调用，只是不出现在文档里
    assert client.get("/internal/health-detail").status_code == 200

    spec = client.get("/openapi.json").json()
    paths = spec["paths"]
    print("openapi paths ->", sorted(paths))
    assert "/internal/health-detail" not in paths
    get_op = paths["/tasks/{task_id}"]["get"]
    print("summary/tags ->", get_op["summary"], get_op["tags"])
    assert get_op["summary"] == "按 id 查任务" and get_op["tags"] == ["tasks"]
    assert paths["/old-tasks"]["get"]["deprecated"] is True
    assert paths["/tasks/"]["post"]["operationId"] == "createTask"
    print("OK 25-path-operation-configuration")
