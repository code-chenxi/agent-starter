# 修改响应状态码

清单：[阶段2 09-response-change-status-code](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/response-change-status-code/（MIT 许可）

## 本节目标

- 能写 upsert 双状态码
- 知道改码不影响 response_model
- 会用 responses 补声明

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **response.status_code 可改**：注入 Response 参数，逻辑分支里赋值
- **文档默认仍是装饰器值**：运行时改的码不自动进 OpenAPI，要用 responses 补声明（06节）
- **典型场景：upsert**：新建返回 201、更新已有返回 200，客户端据此提示
- **直接返回 Response 也能定码**：JSONResponse(..., status_code=...) 是另一条路，但绕过 response_model
- **改码别改语义**：成功别改成 4xx，错误仍应 raise HTTPException

</details>

你可能之前已经了解到，你可以设置默认的[响应状态码](https://fastapi.tiangolo.com/zh/.tutorial/response-status-code/)。

但在某些情况下，你需要返回一个不同于默认值的状态码。

### 使用场景 { #use-case }

例如，假设你想默认返回一个HTTP状态码为“OK”`200`。

但如果数据不存在，你想创建它，并返回一个HTTP状态码为“CREATED”`201`。

但你仍然希望能够使用`response_model`过滤和转换你返回的数据。

对于这些情况，你可以使用一个`Response`参数。

### 使用 `Response` 参数 { #use-a-response-parameter }

你可以在你的*路径操作函数*中声明一个`Response`类型的参数（就像你可以为cookies和头部做的那样）。

然后你可以在这个*临时*响应对象中设置`status_code`。

```python
from fastapi import FastAPI, Response, status

app = FastAPI()

tasks = {"foo": "Listen to the Bar Fighters"}

@app.put("/get-or-create-task/{task_id}", status_code=200)
def get_or_create_task(task_id: str, response: Response):
    if task_id not in tasks:
        tasks[task_id] = "This didn't exist before"
        response.status_code = status.HTTP_201_CREATED
    return tasks[task_id]
```

然后你可以像平常一样返回任何你需要的对象（一个`dict`、一个数据库模型等）。

如果你声明了一个`response_model`，它仍然会被用来过滤和转换你返回的对象。

**FastAPI**将使用这个*临时*响应来提取状态码（也包括cookies和头部），并将它们放入包含你返回的值的最终响应中，该响应由任何`response_model`过滤。

你也可以在依赖项中声明`Response`参数，并在其中设置状态码。但请注意，最后设置的状态码将会生效。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.put(&#x27;/items/{id}&#x27;)<br>
def upsert(id: int, response: Response):<br>
&nbsp;&nbsp;&nbsp;&nbsp;if id not in DB:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">response.status_code</span> = 201<br>
&nbsp;&nbsp;&nbsp;&nbsp;DB[id] = ...<br>
&nbsp;&nbsp;&nbsp;&nbsp;return DB[id]
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">response.status_code 可改</b>：注入 Response 参数，逻辑分支里赋值</span></div>
</div>
</div>

## 一问一答

**问**：注入 Response 改状态码还过 response_model 吗？

<details><summary>看答案</summary>
过，只改码不接管 body。
</details>

**问**：运行时改的码进文档吗？

<details><summary>看答案</summary>
不自动进，要 responses 声明。
</details>

**问**：错误情况该改码还是抛异常？

<details><summary>看答案</summary>
抛 HTTPException。
</details>

## 项目对照（agent-starter）

对照 agent-starter：保存会话时新建 201/覆盖 200；工具调用结果已缓存时可回 200 并带头说明，别全用一个码糊弄前端。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

状态码不必写死在装饰器：注入 Response 后按运行时结果改，如新建 201、已存在 200，同一接口两种结局。

- 改了运行时状态码却没补 responses 文档
- 用改码代替抛异常，错误响应格式不一致

## 本章自检

- [ ] 能写 upsert 双状态码
- [ ] 知道改码不影响 response_model
- [ ] 会用 responses 补声明
- [ ] 示例 `examples/stage2/09_response_change_status_code.py` 能独立跑通并看懂每条断言
