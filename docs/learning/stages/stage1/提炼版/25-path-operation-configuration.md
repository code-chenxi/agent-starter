# 路径操作配置（清单 阶段1 25-path-operation-configuration）

提炼版。详细版见 `../详细版/25-path-operation-configuration.md`。
配套代码：`examples/stage1/25_path_operation_configuration.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/path-operation-configuration/

## 一句话

**装饰器参数决定接口在 OpenAPI 文档里的样子：分组、标题、说明、弃用、是否展示**，配置与实现同处一地，文档永不脱节。

## 要点

- `tags=["tasks"]`：文档里按组折叠，接口多了靠它找；一个接口可挂多个 tag。
- `summary` 是短标题，`description` 是长说明；不写 summary 时默认由函数名生成，往往是英文蛇形，不好看。
- 函数 docstring 会自动成为 description；显式写了 `description=` 时以显式为准，二选一别两处维护。
- `response_description` 说明成功响应是什么，与 `response_model` 的结构说明互补。
- `deprecated=True`：文档标灰提示弃用，**接口仍可调用**，迁移期给调用方留缓冲。
- `include_in_schema=False`：接口存在但不进文档，内部/调试接口常用；注意它只是不展示，不是鉴权。
- `operation_id`：生成客户端代码时的方法名，默认自动生成，跨语言对接时显式指定更稳。
- 这些配置只影响文档与生成代码，不改变接口行为；改配置不用改实现。
- 文档质量就是对接效率：summary 写人话、description 写清边界与错误情况，比事后补 wiki 可靠。

## 最小代码

```python
@app.get("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"],
         summary="按 id 查任务",
         description="返回单个任务详情，不存在时 404。",
         response_description="查到的任务对象")
def get_task(task_id: int):
    return {"id": task_id, "title": "写周报"}

@app.get("/old-tasks", deprecated=True, summary="旧版列表（已弃用）")
def old_tasks():
    return []
```

## 项目对照（agent-starter）

- 给 `/health`、`/agent` 加 tags 与中文 summary，`/docs` 页面立刻可读，演示时不用口头解释。
- 将来接口分组：agent、tools、sessions、admin 各一 tag；内部调试接口 `include_in_schema=False` 并另加鉴权。
- 旧版接口迁移时先标 deprecated 给调用方缓冲期，而不是直接删。
- 类比 Spring：Swagger 注解 `@Operation/@Tag` 就是这组参数，FastAPI 把它们收进装饰器。

## 自测题

1. summary 与 description 分工是什么？
2. `deprecated=True` 后接口还能调用吗？
3. `include_in_schema=False` 能当安全措施吗？

<details><summary>答案</summary>

1. summary 是列表里的短标题，description 是展开后的长说明。
2. 能，只是文档标灰提示迁移，行为不变。
3. 不能，只是不进文档，知道路径的人照样能调，鉴权要另做。

</details>

## 延伸

官方链接：https://fastapi.tiangolo.com/tutorial/path-operation-configuration/
应用级标题、版本、文档地址等元数据在 46-metadata 节。
