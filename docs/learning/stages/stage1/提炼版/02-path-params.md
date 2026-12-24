# 路径参数 ⭐

清单：[阶段1 02-path-params](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/path-params/

把 URL 里的一段变成函数参数：`/sessions/{session_id}`。类型注解决定它被转成 int 还是 str，转换失败自动 422，不用手写校验。

## 本节目标

- 能写 int 路径参数并预判非法值的 422
- 知道固定路径优先注册的原因
- 能用 Enum 限定合法取值
- 知道 :path 转换器的用途与代价

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **路径里 `{名字}` 与函数参数同名**，FastAPI 把该段字符串按注解类型转换后传入，如 `session_id: int` 收到的是整数。
- **转换失败返回 422** 并在 detail 里指出位置（loc 含 path），函数根本不会被执行。
- **固定路径必须写在参数路径前面**：先定义 `/sessions/me` 再定义 `/sessions/{session_id}`，否则 me 会被当成 session_id 去转 int 而 422。
- **枚举参数用 `Enum` 子类**：`class ModelName(str, Enum)`，传非法值 422，/docs 里自动变成下拉选项。
- **想捕获含斜杠的整段路径用 `:path` 转换器**：`/files/{file_path:path}` 能匹配 `a/b/c.txt`。
- **路径参数永远必填**——它在 URL 里，没有就不匹配路由（404），不存在「可选路径参数」的概念，可选就用查询参数。
- **和 Spring 对照**：`{session_id}` + 参数 ≈ `@GetMapping("/sessions/{id}")` + `@PathVariable`，只是 FastAPI 靠同名自动绑定。

</details>

## 最小示例

```python
from enum import Enum

class ToolName(str, Enum):
    calc = "calc"
    search = "search"

@app.get("/sessions/{session_id}")
def get_session(session_id: int):
    return {"session_id": session_id, "type": type(session_id).__name__}

@app.get("/tools/{tool}")
def get_tool(tool: ToolName):
    return {"tool": tool.value}
```

完整可运行示例：`examples/stage1/02_path_params.py`（TestClient 自测，直接运行看输出）。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/sessions/<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">{session_id}</span>&quot;)<br>
def get_session(<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">session_id: int</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;session_id&quot;: session_id}<br>
<br>
@app.get(&quot;/tools/{tool}&quot;)<br>
def get_tool(<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">tool: ToolName</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;tool&quot;: tool.value}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">{session_id}</b>：路径里的占位段，和函数参数同名对应</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">session_id: int</b>：类型注解即校验：传 abc 转不了 int，直接 422，函数不执行</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">ToolName 枚举</b>：限定合法取值，非法工具名在进函数前被拦下，约等于 Spring 的 @PathVariable + 枚举转换</span></div>
</div>
</div>

## 项目对照（agent-starter）

- 以后 Agent 要支持多会话时，`/sessions/{session_id}/messages` 就是典型路径参数用法。
- 工具名若放路径里，用 Enum 限定 calc/search 等合法工具，比拿到字符串再查 TOOLS 字典更早拦截非法值。
- app.py 现在没有路径参数；加「查某次调用记录 /calls/{call_id}」时 call_id 标 int，非法 id 自动 422。

## 增补：一问一答（自测题）

1. GET /sessions/abc 而 session_id: int，会发生什么？
   <details><summary>看答案</summary>
   422 校验错误，函数不执行；detail 的 loc 为 ['path','session_id']。
   </details>
2. 为什么 /sessions/me 要定义在 /sessions/{session_id} 前面？
   <details><summary>看答案</summary>
   路由按注册顺序匹配，me 若先被参数路由吞掉会转 int 失败 422，永远到不了 me 的函数。
   </details>
3. 路径参数能设默认值变可选吗？
   <details><summary>看答案</summary>
   不能；路径段不存在则路由不匹配 404。可选参数用查询参数。
   </details>

## 增补：动手任务

1. 写 /items/{item_id} int 参数，分别访问 /items/3、/items/foo 看 200 与 422。
2. 把固定路径 /items/me 写到参数路径后面，观察是否被吞。

## 总结

一句话：**路径参数靠同名绑定、靠类型注解校验**。固定路径（如 /sessions/me）必须写在参数路径前面，枚举能把非法取值挡在函数外。
