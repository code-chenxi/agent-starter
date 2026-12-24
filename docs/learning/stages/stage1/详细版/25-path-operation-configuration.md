# 路径操作配置

清单：[阶段1 25-path-operation-configuration](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/path-operation-configuration/

## 本节目标

- 会用 tags/summary/description/response_description 写可读的接口文档。
- 理解 deprecated 与 include_in_schema 的作用与边界。
- 知道 operation_id 对生成客户端的意义。

## 核心要点速览

- `tags=["tasks"]`：文档里按组折叠，接口多了靠它找；一个接口可挂多个 tag。
- `summary` 是短标题，`description` 是长说明；不写 summary 时默认由函数名生成，往往是英文蛇形，不好看。
- 函数 docstring 会自动成为 description；显式写了 `description=` 时以显式为准，二选一别两处维护。
- `response_description` 说明成功响应是什么，与 `response_model` 的结构说明互补。
- `deprecated=True`：文档标灰提示弃用，**接口仍可调用**，迁移期给调用方留缓冲。
- `include_in_schema=False`：接口存在但不进文档，内部/调试接口常用；注意它只是不展示，不是鉴权。
- `operation_id`：生成客户端代码时的方法名，默认自动生成，跨语言对接时显式指定更稳。
- 这些配置只影响文档与生成代码，不改变接口行为；改配置不用改实现。
- 文档质量就是对接效率：summary 写人话、description 写清边界与错误情况，比事后补 wiki 可靠。

## 1. 文档即配置

FastAPI 的 `/docs` 页面由 OpenAPI 描述生成，而描述来自代码：路径、参数类型、模型、以及本节这组装饰器参数。
**配置与实现同处一地**的好处是文档不会脱节——改接口时顺手改 summary，比维护一份独立 wiki 可靠得多。
类比 Spring：Swagger 的 `@Operation`、`@Tag`、`@ApiResponse` 注解组，FastAPI 把它们收成装饰器关键字参数。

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

![FastAPI 官方文档示意图](../assets/25-path-operation-configuration-image01.png)

![FastAPI 官方文档示意图](../assets/25-path-operation-configuration-image02.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/path-operation-configuration/)（MIT 许可）</small>

**问**：summary 与 description 分工是什么？

<details><summary>看答案</summary>
summary 是列表里的短标题，description 是展开后的长说明。
</details>

## 2. 分组与标题

```python
@app.get("/tasks/{task_id}", response_model=TaskOut, tags=["tasks"],
         summary="按 id 查任务",
         description="返回单个任务的详情。任务不存在时返回 404，"
                     "调用方应先用列表接口确认 id。",
         response_description="查到的任务对象")
def get_task(task_id: int):
    return {"id": task_id, "title": "写周报"}
```

- `tags` 决定文档分组折叠，接口一多全靠它导航；命名用稳定的业务域（tasks、agent、admin），别按版本乱分。
- `summary` 是列表短标题，写人话；不写时由函数名生成（如 Get Task），对中文团队不友好。
- `description` 是长说明，写清边界：什么情况 404、参数有什么隐含约束、副作用是什么。支持 Markdown。
- 函数 docstring 会自动成为 description；显式参数优先。**二选一**：要么 docstring 要么显式参数，两处都写必然漂移。
- `response_description` 说明成功响应语义，结构本身由 `response_model` 描述，两者互补。

**问**：`deprecated=True` 后接口还能调用吗？

<details><summary>看答案</summary>
能，只是文档标灰提示迁移，行为不变。
</details>

## 3. 弃用与隐藏

```python
@app.get("/old-tasks", tags=["tasks"], deprecated=True,
         summary="旧版任务列表（已弃用，请用 /tasks/）")
def old_tasks():
    return []

@app.get("/internal/health-detail", include_in_schema=False)
def health_detail():
    return {"db": "ok", "queue": 0}
```

- `deprecated=True` 只在文档标灰，**接口行为不变、仍可调用**。迁移流程：标弃用 → 通知调用方 → 观察调用量归零 → 删除。直接删接口是事故来源。
- `include_in_schema=False` 让接口不进 OpenAPI：内部探活、调试接口常用。但它**不是安全措施**——路径可猜、日志可见，敏感接口必须另加鉴权（依赖注入，28 节起）。
- 示例用断言验证：弃用与隐藏接口都可调用，但隐藏接口不在 `/openapi.json` 的 paths 里。

**问**：`include_in_schema=False` 能当安全措施吗？

<details><summary>看答案</summary>
不能，只是不进文档，知道路径的人照样能调，鉴权要另做。
</details>

## 4. operation_id 与客户端生成

OpenAPI 描述可生成各语言客户端代码，生成的方法名来自 `operation_id`。
默认由函数名加路径拼成，长且随重构变化；对外发布的 API 显式指定稳定名字（如 `createTask`），调用方升级生成代码时方法名不乱跳。
内部小项目可不管；一旦有外部对接方，它就是契约的一部分。

## 5. 落到 agent-starter

- 给 `/health`、`/agent` 补 tags 与中文 summary/description，`/docs` 打开即可演示与自测。
- 接口增长后按域分组：agent（对话）、tools（工具清单）、sessions（会话）、admin（管理）；admin 组接口考虑隐藏或加鉴权。
- 旧接口迁移先 deprecated 后删除，summary 里写明替代路径。
- 文档写清错误情况：`/agent` 的 description 应列明三类 422 的 code（24 节），调用方照文档写分支。

## 6. 常见坑

- **summary 不写**：文档里一排英文函数名，没人看得懂。
- **description 与 docstring 两处维护**：内容漂移，以显式参数为准、删掉另一处。
- **把隐藏当鉴权**：`include_in_schema=False` 的接口照样能被调用。
- **弃用即删除**：没给迁移期，调用方直接故障。
- **tags 命名随意**：大小写、单复数混用会拆出多个组，定好规范（如全小写复数）。

## 7. 怎么验证文档配置

不用打开浏览器，拉 `/openapi.json` 断言即可，示例就是这么做的：

```python
spec = client.get("/openapi.json").json()
assert "/internal/health-detail" not in spec["paths"]
assert spec["paths"]["/tasks/{task_id}"]["get"]["summary"] == "按 id 查任务"
assert spec["paths"]["/old-tasks"]["get"]["deprecated"] is True
```

把关键接口的 summary/tags/deprecated 写进测试，文档契约就不会被重构悄悄改掉。

## 总结

一句话：**文档即配置：tags 分组、summary/description 说明、deprecated 弃用**。都写在装饰器里，OpenAPI 自动生成。

## 本章自检

- [ ] 能写出带 tags/summary/description 的接口并在 /docs 里核对效果。
- [ ] 能说清 deprecated 与 include_in_schema 的区别及各自边界。
- [ ] 知道 operation_id 何时需要显式指定。
- [ ] 运行示例，确认 openapi.json 相关断言通过。
