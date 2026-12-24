# 请求体更新 PUT/PATCH

清单：[阶段1 27-body-updates](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/body-updates/

## 本节目标

- 能说清 PUT 全量替换与 PATCH 部分更新的语义区别。
- 会用全可选模型 + `exclude_unset` 实现正确的 PATCH。
- 理解「没传」与「传了 null」的区别及测试覆盖点。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- PUT 入参用完整模型：必填字段缺失 422，可选字段没传就回默认值，旧值被冲掉——这是替换语义，不是 bug。
- PATCH 入参用全可选模型：所有字段 `| None = None`，客户端只传要改的。
- **`patch.model_dump(exclude_unset=True)` 只取客户端真正传了的字段**，这是区分「没传」与「传了 null」的唯一可靠办法。
- 合并写法：`updated = stored.model_copy(update=update_dict)`，生成新对象再存回，不直接改原对象。
- 显式传 `{"note": null}` 表示清空该字段，`exclude_unset` 能识别它传了；用 `exclude_none` 则会把清空意图吞掉，别用错。
- PUT 幂等：同一请求重复发结果相同；PATCH 一般也应设计成幂等（传目标状态而非增量）。
- 更新不存在的资源：PATCH 回 404；PUT 可按约定创建（upsert）或 404，团队内统一并写进文档。
- 并发更新防覆盖：进阶可加版本号/ETag，本节先掌握语义区别。
- 类比 Spring：PUT/PATCH 语义与框架无关，是 HTTP 约定；FastAPI 提供的是 `exclude_unset` 这把钥匙。

</details>

## 最小示例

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

## 项目对照（agent-starter）

- 待办工具的任务将来要支持「标记完成」：PATCH `{"done": true}` 只改状态，不必回传整个任务。
- 会话设置（标题、模型选项）部分更新同理，PATCH 避免前端先查再全量回写。
- Agent 工具若提供 update 类操作，参数设计应区分全量与部分，语义写清防模型误用。
- 测试要覆盖三例：只改一字段其余不变、显式 null 清空、PUT 冲掉旧值，示例已含。

## 增补：一问一答（自测题）

1. PUT 没传可选字段会怎样？
   <details><summary>看答案</summary>
   回默认值，旧值被替换冲掉，这是全量语义。
   </details>
2. `exclude_unset` 与 `exclude_none` 区别，PATCH 该用哪个？
   <details><summary>看答案</summary>
   unset 按「传没传」过滤，none 按「值是不是 null」过滤；PATCH 要区分没传与传 null，用 exclude_unset。
   </details>
3. 为什么合并时用 `model_copy(update=...)` 而不是直接改原对象字段？
   <details><summary>看答案</summary>
   生成新对象更干净，避免原对象被多处引用时改一处动全身，也方便校验后整体存回。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**PUT 全量、PATCH 部分；PATCH 靠 exclude_unset 只更新传了的字段**。PATCH 模型字段全可选。

## 延伸

下一节 28 进入依赖注入，这是 FastAPI 最重要的机制之一。
