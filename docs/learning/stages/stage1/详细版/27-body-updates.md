# 请求体更新 PUT/PATCH

清单：[阶段1 27-body-updates](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/body-updates/

## 本节目标

- 能说清 PUT 全量替换与 PATCH 部分更新的语义区别。
- 会用全可选模型 + `exclude_unset` 实现正确的 PATCH。
- 理解「没传」与「传了 null」的区别及测试覆盖点。

## 核心要点速览

- PUT 入参用完整模型：必填字段缺失 422，可选字段没传就回默认值，旧值被冲掉——这是替换语义，不是 bug。
- PATCH 入参用全可选模型：所有字段 `| None = None`，客户端只传要改的。
- **`patch.model_dump(exclude_unset=True)` 只取客户端真正传了的字段**，这是区分「没传」与「传了 null」的唯一可靠办法。
- 合并写法：`updated = stored.model_copy(update=update_dict)`，生成新对象再存回，不直接改原对象。
- 显式传 `{"note": null}` 表示清空该字段，`exclude_unset` 能识别它传了；用 `exclude_none` 则会把清空意图吞掉，别用错。
- PUT 幂等：同一请求重复发结果相同；PATCH 一般也应设计成幂等（传目标状态而非增量）。
- 更新不存在的资源：PATCH 回 404；PUT 可按约定创建（upsert）或 404，团队内统一并写进文档。
- 并发更新防覆盖：进阶可加版本号/ETag，本节先掌握语义区别。
- 类比 Spring：PUT/PATCH 语义与框架无关，是 HTTP 约定；FastAPI 提供的是 `exclude_unset` 这把钥匙。

## 1. 两种更新语义

- **PUT**：请求体是资源的新完整状态。服务端用它整体替换旧对象，没传的字段按默认值或报错，旧值不保留。
- **PATCH**：请求体只含要改的字段，未提及的字段保持原样。
选哪个看调用方手里有什么：编辑表单拿到完整对象用 PUT；列表里点一下「完成」只改一个状态用 PATCH，强迫前端先查全量再回写既啰嗦又有并发覆盖风险。
两者都应幂等：同一请求重发结果不变，PATCH 传目标值（`done: true`）而非增量（`toggle`）就满足。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">@app.patch</span>(&quot;/tasks/{task_id}&quot;, response_model=Task)<br>
def patch_task(task_id: int, patch: TaskPatch):<br>
&nbsp;&nbsp;&nbsp;&nbsp;stored = tasks[task_id]<br>
&nbsp;&nbsp;&nbsp;&nbsp;update = patch.model_dump(<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">exclude_unset=True</span>)<br>
&nbsp;&nbsp;&nbsp;&nbsp;updated = stored.<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">model_copy(update=update)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;tasks[task_id] = updated<br>
&nbsp;&nbsp;&nbsp;&nbsp;return updated
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">PATCH</b>：官方：PATCH 部分更新，PUT 全量替换，语义别混</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">exclude_unset</b>：只取客户端真传了的字段，没传的不覆盖旧值，这是 PATCH 的关键</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">model_copy</b>：在旧对象上套更新生成新对象，不原地改</span></div>
</div>
</div>

**问**：PUT 没传可选字段会怎样？

<details><summary>看答案</summary>
回默认值，旧值被替换冲掉，这是全量语义。
</details>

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

**问**：`exclude_unset` 与 `exclude_none` 区别，PATCH 该用哪个？

<details><summary>看答案</summary>
unset 按「传没传」过滤，none 按「值是不是 null」过滤；PATCH 要区分没传与传 null，用 exclude_unset。
</details>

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

**问**：为什么合并时用 `model_copy(update=...)` 而不是直接改原对象字段？

<details><summary>看答案</summary>
生成新对象更干净，避免原对象被多处引用时改一处动全身，也方便校验后整体存回。
</details>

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

## 总结

一句话：**PUT 全量、PATCH 部分；PATCH 靠 exclude_unset 只更新传了的字段**。PATCH 模型字段全可选。

## 本章自检

- [ ] 能说清 PUT/PATCH 语义与各自适用场景。
- [ ] 能默写 PATCH 三行核心：全可选模型、exclude_unset、model_copy 合并。
- [ ] 能解释没传与传 null 的区别及 exclude_none 的坑。
- [ ] 运行示例，确认 PATCH 两例、PUT 冲值、PUT 缺字段 422 四处断言通过。
