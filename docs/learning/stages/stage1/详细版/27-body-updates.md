# 请求体更新 PUT/PATCH（清单 阶段1 27-body-updates）

详细版。提炼版见 `../提炼版/27-body-updates.md`。
配套代码：`examples/stage1/27_body_updates.py`（TestClient 自测，直接运行）。
官方链接：https://fastapi.tiangolo.com/tutorial/body-updates/

## 学习目标

- 能说清 PUT 全量替换与 PATCH 部分更新的语义区别。
- 会用全可选模型 + `exclude_unset` 实现正确的 PATCH。
- 理解「没传」与「传了 null」的区别及测试覆盖点。

## 1. 两种更新语义

- **PUT**：请求体是资源的新完整状态。服务端用它整体替换旧对象，没传的字段按默认值或报错，旧值不保留。
- **PATCH**：请求体只含要改的字段，未提及的字段保持原样。
选哪个看调用方手里有什么：编辑表单拿到完整对象用 PUT；列表里点一下「完成」只改一个状态用 PATCH，强迫前端先查全量再回写既啰嗦又有并发覆盖风险。
两者都应幂等：同一请求重发结果不变，PATCH 传目标值（`done: true`）而非增量（`toggle`）就满足。

## 2. PUT 实现

```python
class Task(BaseModel):
    title: str
    done: bool = False
    note: str | None = None

@app.put("/tasks/{task_id}", response_model=Task)
def replace_task(task_id: int, task: Task):
    tasks[task_id] = task
    return task
```

入参就是完整模型，校验自动完成：缺 `title` 直接 422。示例验证了 PUT `{"title": "写月报"}` 后 `done` 回 False、`note` 回 None——旧值被冲掉是替换语义的必然结果，调用方必须知情。
资源不存在时 PUT 怎么办：可创建（upsert，id 由客户端指定时常见）或 404，选一种并写进接口文档，不要两种混用。

## 3. PATCH 实现与 exclude_unset

```python
class TaskPatch(BaseModel):
    title: str | None = None
    done: bool | None = None
    note: str | None = None

@app.patch("/tasks/{task_id}", response_model=Task)
def patch_task(task_id: int, patch: TaskPatch):
    stored = tasks[task_id]
    update = patch.model_dump(exclude_unset=True)
    updated = stored.model_copy(update=update)
    tasks[task_id] = updated
    return updated
```

关键在 `exclude_unset=True`：Pydantic 记录了哪些字段被显式传入，只导出这些。于是三种情况分得清清楚楚：

- 没传 `note`：不在 update 里，旧值保留。
- 传 `{"note": null}`：在 update 里且值为 None，字段被清空。
- 传 `{"note": "新备注"}`：更新为新值。

若误用 `exclude_none=True`，第二种情况的清空意图会被吞掉，字段永远清不掉——这是 PATCH 最常见的 bug。
合并用 `model_copy(update=...)` 生成新对象再整体存回，避免直接改原对象影响其他引用；存数据库时则把 update 字典交给 ORM 更新对应列。

## 4. PATCH 模型的字段约束

全可选不等于无约束：`title: str | None = Field(default=None, min_length=1)` 可防止把标题改成空串。但要注意约束只在传了值时生效，传 null 时是否允许由 `| None` 决定。
若某字段不允许清空，就不要写 `| None`，用哨兵默认值区分未传——进阶写法，本节先掌握标准形态。
另外 PATCH 模型与完整模型字段要保持同步，字段增删时两处一起改；可用继承加覆盖或代码生成减少漂移，小项目手动同步并写测试兜底。

## 5. 落到 agent-starter

- 待办任务「标记完成」「改标题」用 PATCH，前端与 Agent 工具都只传变更字段。
- 会话设置部分更新（标题、模型选项）同理，避免全量回写覆盖并发修改。
- 若给 Agent 暴露 update 工具，工具参数语义要写明是部分更新，模型才不会把没提的字段传成空值冲掉数据。
- 测试三例必备：单字段更新其余不变、显式 null 清空、PUT 冲旧值，示例已覆盖，可直接搬进项目测试。

## 6. 常见坑

- **PATCH 用 exclude_none**：清空意图被吞，字段清不掉。
- **PATCH 模型照抄完整模型带必填**：客户端被迫传全量，PATCH 名存实亡。
- **PUT 以为是部分更新**：没传字段回默认值，数据被冲掉才发现。
- **直接改原对象字段再存**：引用共享时改一处动全身，用 model_copy 生成新对象。
- **更新不存在资源不处理**：PATCH 应 404，别默默创建出残缺对象。

## 本章自检

- [ ] 能说清 PUT/PATCH 语义与各自适用场景。
- [ ] 能默写 PATCH 三行核心：全可选模型、exclude_unset、model_copy 合并。
- [ ] 能解释没传与传 null 的区别及 exclude_none 的坑。
- [ ] 运行示例，确认 PATCH 两例、PUT 冲值、PUT 缺字段 422 四处断言通过。

官方链接：https://fastapi.tiangolo.com/tutorial/body-updates/
