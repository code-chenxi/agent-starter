# 响应状态码⭐

清单：[阶段1 19-response-status-code](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/response-status-code/

## 本节目标

- 能为创建、受理、删除、查询四类操作选对成功状态码。
- 会在装饰器声明状态码，也会用注入 `Response` 动态改码。
- 理解状态码是契约而非装饰，能落到 agent-starter 的接口设计。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- 默认成功码是 200，但语义不对时要改：**新建资源 201 Created** 是最常见的修正。
- **202 Accepted**：请求已受理但还没处理完，长任务、异步 Agent 执行适合它，客户端之后再查结果。
- **204 No Content**：成功且没有返回体，典型是 DELETE；此时函数不要再 return 内容。
- 写法：`@app.post("/tasks/", status_code=status.HTTP_201_CREATED)`，**用 `status` 常量不用裸数字**，可读且防打错。
- 也可以直接写整数 `status_code=201`，但团队代码里常量更清楚，IDE 还能补全。
- 状态码声明同时进 OpenAPI 文档，调用方看文档就知道成功时回什么码。
- 需要按情况动态改码时，注入 `Response` 参数改 `response.status_code`，同时仍可 `return` 数据。
- 错误码别用这招硬凑：找不到资源抛 `HTTPException(404)`（24 节），校验失败框架自动 422。
- 2xx 是成功、4xx 是调用方错、5xx 是服务端错；**把业务失败伪装成 200 + `{"ok": false}` 会让监控和重试逻辑全部失效**。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

与指定响应模型的方式相同，在以下任意*路径操作*中，可以使用 `status_code` 参数声明用于响应的 HTTP 状态码：

* `@app.get()`
* `@app.post()`
* `@app.put()`
* `@app.delete()`
* 等。

```python
from fastapi import FastAPI

app = FastAPI()

@app.post("/items/", status_code=201)
async def create_item(name: str):
    return {"name": name}
```

> **注意：注意**
>
>
> 注意，`status_code` 是（`get`、`post` 等）**装饰器**方法中的参数。与之前的参数和请求体不同，不是*路径操作函数*的参数。
>

`status_code` 参数接收表示 HTTP 状态码的数字。

> **注意：注意**
>
>
> `status_code` 还能接收 `IntEnum` 类型，比如 Python 的 [`http.HTTPStatus`](https://docs.python.org/3/library/http.html#http.HTTPStatus)。
>

它可以：

* 在响应中返回状态码
* 在 OpenAPI schema（以及用户界面）中将其记录为该状态码：

![官方示意图](../assets/19-response-status-code-official-image01.png)

> **注意：注意**
>
>
> 某些响应状态码表示响应没有响应体（参阅下一节）。
>
> FastAPI 可以进行识别，并生成表明无响应体的 OpenAPI 文档。
>

### 关于 HTTP 状态码 { #about-http-status-codes }

> **注意：注意**
>
>
> 如果已经了解 HTTP 状态码，请跳到下一节。
>

在 HTTP 协议中，发送 3 位数的数字状态码是响应的一部分。

这些状态码都具有便于识别的关联名称，但是重要的还是数字。

简言之：

* `100 - 199` 用于返回“信息”。这类状态码很少直接使用。具有这些状态码的响应不能包含响应体
* **`200 - 299`** 用于表示“成功”。这些状态码是最常用的
    * `200` 是默认状态码，表示一切“OK”
    * `201` 表示“已创建”，通常在数据库中创建新记录后使用
    * `204` 是一种特殊的例子，表示“无内容”。该响应在没有为客户端返回内容时使用，因此，该响应不能包含响应体
* **`300 - 399`** 用于“重定向”。具有这些状态码的响应不一定包含响应体，但 `304`“未修改”是个例外，该响应不得包含响应体
* **`400 - 499`** 用于表示“客户端错误”。这些可能是第二常用的类型
    * `404`，用于“未找到”响应
    * 对于来自客户端的一般错误，可以只使用 `400`
* `500 - 599` 用于表示服务器端错误。几乎永远不会直接使用这些状态码。应用代码或服务器出现问题时，会自动返回这些状态码

> **提示：提示**
>
>
> 想了解每个状态码的更多信息以及适用场景，请参阅 [<abbr title="Mozilla Developer Network - Mozilla 开发者网络">MDN</abbr> 的 HTTP 状态码文档](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status)。
>

### 状态码名称快捷方式 { #shortcut-to-remember-the-names }

再看下之前的例子：

```python
from fastapi import FastAPI

app = FastAPI()

@app.post("/items/", status_code=201)
async def create_item(name: str):
    return {"name": name}
```

`201` 表示“已创建”的状态码。

但我们没有必要记住所有代码的含义。

可以使用 `fastapi.status` 中的快捷变量。

```python
from fastapi import FastAPI, status

app = FastAPI()

@app.post("/items/", status_code=status.HTTP_201_CREATED)
async def create_item(name: str):
    return {"name": name}
```

这只是一种快捷方式，具有相同的数字代码，但它可以使用编辑器的自动补全功能：

![官方示意图](../assets/19-response-status-code-official-image02.png)

> **注意：技术细节**
>
>
> 也可以使用 `from starlette import status`。
>
> 为了让开发者更方便，**FastAPI** 提供了与 `starlette.status` 完全相同的 `fastapi.status`。但它直接来自于 Starlette。
>

### 更改默认状态码 { #changing-the-default }

稍后在[高级用户指南](https://fastapi.tiangolo.com/zh/tutorial/.advanced/response-change-status-code/)中，你将看到如何返回与此处声明的默认状态码不同的状态码。

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&quot;/tasks&quot;, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">status_code=status.HTTP_201_CREATED</span>)<br>
def create_task(task: TaskIn):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return save(task)<br>
<br>
@app.get(&quot;/tasks/{task_id}/peek&quot;)<br>
def peek_task(task_id: int, <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">response: Response</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;if task_id not in _tasks:<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">response.status_code = status.HTTP_404_NOT_FOUND</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;detail&quot;: &quot;task not found&quot;}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">status_code=201</b>：创建成功用 201，声明在装饰器里，文档同步显示</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">注入 Response</b>：需要运行时动态改码时注入 Response 对象</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">动态改码</b>：改的是这次响应的状态码，业务错误更推荐抛 HTTPException</span></div>
</div>
</div>

## 增补：一问一答

**问**：创建资源成功为什么不用默认的 200？

<details><summary>看答案</summary>
201 明确表示「新建了资源」，调用方与监控可据此区分普通成功与创建成功，符合 HTTP 语义。
</details>

**问**：204 响应里能带 JSON 返回体吗？

<details><summary>看答案</summary>
不能，204 表示无内容，带了也会被忽略或引起客户端解析问题。
</details>

**问**：动态改状态码又想 return 数据，怎么做？

<details><summary>看答案</summary>
注入 `Response` 参数，改 `response.status_code` 后照常 `return` 数据。
</details>

## 增补：项目对照（agent-starter）

当前 `app.py` 只有 `/health` 与 `/agent`，成功一律 200、失败抛 422。按本节规划后续接口：

- `POST /agent` 同步执行保持 200；若改成「提交任务、异步执行」，应回 **202 + task_id**，另设 `GET /tasks/{id}` 查状态与结果——这正是 Agent 产品常见的形态。
- 将来「创建会话」「保存待办」回 **201** 并带新对象；「删除会话」回 **204** 无体。
- 失败分界要想清：模型输出结构不合法、未知工具属于调用/模型侧问题，现用 422 合理；工具内部未预料的崩溃应是 **500** 并记录日志，不要一律压成 422 把服务端 bug 藏起来。
- 前端与测试按码断言：示例里每个接口都断言了状态码，这应成为项目测试的习惯（49-testing 已学）。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**固定成功码写装饰器 status_code，动态改码注入 Response**。创建 201、删除无内容 204、默认 200。

## 本章自检

- [ ] 能说清 200/201/202/204 各自的适用场景并各举一例。
- [ ] 能写出装饰器声明与注入 Response 两种改码方式，并说清何时用哪种。
- [ ] 能指出 agent-starter 哪个未来接口该用 202、哪个该用 201/204。
- [ ] 运行示例，确认 201/202/404/204 四处断言通过。
