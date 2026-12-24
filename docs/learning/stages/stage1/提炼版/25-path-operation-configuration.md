# 路径操作配置

清单：[阶段1 25-path-operation-configuration](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/path-operation-configuration/

## 本节目标

- 会用 tags/summary/description/response_description 写可读的接口文档。
- 理解 deprecated 与 include_in_schema 的作用与边界。
- 知道 operation_id 对生成客户端的意义。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- `tags=["tasks"]`：文档里按组折叠，接口多了靠它找；一个接口可挂多个 tag。
- `summary` 是短标题，`description` 是长说明；不写 summary 时默认由函数名生成，往往是英文蛇形，不好看。
- 函数 docstring 会自动成为 description；显式写了 `description=` 时以显式为准，二选一别两处维护。
- `response_description` 说明成功响应是什么，与 `response_model` 的结构说明互补。
- `deprecated=True`：文档标灰提示弃用，**接口仍可调用**，迁移期给调用方留缓冲。
- `include_in_schema=False`：接口存在但不进文档，内部/调试接口常用；注意它只是不展示，不是鉴权。
- `operation_id`：生成客户端代码时的方法名，默认自动生成，跨语言对接时显式指定更稳。
- 这些配置只影响文档与生成代码，不改变接口行为；改配置不用改实现。
- 文档质量就是对接效率：summary 写人话、description 写清边界与错误情况，比事后补 wiki 可靠。

</details>

## 最小示例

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

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/items/&quot;, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">tags=[&quot;items&quot;]</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">summary=&quot;Read items&quot;</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;description=&quot;Get a list of items.&quot;,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">deprecated=False</span>)<br>
def read_items():<br>
&nbsp;&nbsp;&nbsp;&nbsp;return [{&quot;name&quot;: &quot;Foo&quot;}]
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">tags</b>：官方：文档页按 tags 分组，约等于 Swagger 的 @Tag</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">summary</b>：文档里接口标题一行，description 是详细说明</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">deprecated</b>：标记弃用，文档里划线显示；include_in_schema=False 可隐藏</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 给 `/health`、`/agent` 加 tags 与中文 summary，`/docs` 页面立刻可读，演示时不用口头解释。
- 将来接口分组：agent、tools、sessions、admin 各一 tag；内部调试接口 `include_in_schema=False` 并另加鉴权。
- 旧版接口迁移时先标 deprecated 给调用方缓冲期，而不是直接删。
- 类比 Spring：Swagger 注解 `@Operation/@Tag` 就是这组参数，FastAPI 把它们收进装饰器。

## 增补：一问一答（自测题）

1. summary 与 description 分工是什么？
   <details><summary>看答案</summary>
   summary 是列表里的短标题，description 是展开后的长说明。
   </details>
2. `deprecated=True` 后接口还能调用吗？
   <details><summary>看答案</summary>
   能，只是文档标灰提示迁移，行为不变。
   </details>
3. `include_in_schema=False` 能当安全措施吗？
   <details><summary>看答案</summary>
   不能，只是不进文档，知道路径的人照样能调，鉴权要另做。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**文档即配置：tags 分组、summary/description 说明、deprecated 弃用**。都写在装饰器里，OpenAPI 自动生成。

## 延伸

应用级标题、版本、文档地址等元数据在 46-metadata 节。
