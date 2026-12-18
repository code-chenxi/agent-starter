# 路径参数（清单 阶段1 02-path-params） ⭐（12 周计划必学）

官方链接：https://fastapi.tiangolo.com/tutorial/path-params/

把 URL 里的一段变成函数参数：`/sessions/{session_id}`。类型注解决定它被转成 int 还是 str，转换失败自动 422，不用手写校验。

## 本节目标

- 能写 int 路径参数并预判非法值的 422
- 知道固定路径优先注册的原因
- 能用 Enum 限定合法取值
- 知道 :path 转换器的用途与代价

## 核心要点速览

- **路径里 `{名字}` 与函数参数同名**，FastAPI 把该段字符串按注解类型转换后传入，如 `session_id: int` 收到的是整数。
- **转换失败返回 422** 并在 detail 里指出位置（loc 含 path），函数根本不会被执行。
- **固定路径必须写在参数路径前面**：先定义 `/sessions/me` 再定义 `/sessions/{session_id}`，否则 me 会被当成 session_id 去转 int 而 422。
- **枚举参数用 `Enum` 子类**：`class ModelName(str, Enum)`，传非法值 422，/docs 里自动变成下拉选项。
- **想捕获含斜杠的整段路径用 `:path` 转换器**：`/files/{file_path:path}` 能匹配 `a/b/c.txt`。
- **路径参数永远必填**——它在 URL 里，没有就不匹配路由（404），不存在「可选路径参数」的概念，可选就用查询参数。
- **和 Spring 对照**：`{session_id}` + 参数 ≈ `@GetMapping("/sessions/{id}")` + `@PathVariable`，只是 FastAPI 靠同名自动绑定。

## 类型转换与校验

注解写 int，URL 里的 '42' 转成整数 42；写 float、bool、UUID、datetime 也都能转，规则由 Pydantic 负责。

注解写 str 则原样传入（已做 URL 解码，如 %20 变空格）。

校验失败的 422 detail 是列表，每项含 loc（位置）、msg（原因）、type（错误类型），前端可据此定位字段。

```python
@app.get('/calls/{call_id}')
def get_call(call_id: int): ...
# GET /calls/7 -> call_id == 7 (int); GET /calls/x -> 422
```

## 路由顺序的坑

FastAPI 按装饰器执行顺序逐个匹配，第一条路径模板对上的就用它，哪怕后面有更精确的固定路径。

典型事故：`/users/me` 写在 `/users/{user_id}` 后面，me 被当 user_id。解法是固定路径提前，或 user_id 用 int 时 me 转不过去直接 422 暴露问题。

同理 `/items/{item_id}` 与 `/items/{name}` 两条参数路由无法共存区分，先注册的赢。

## 枚举与 path 转换器

枚举类继承 `str, Enum` 后，参数值既是枚举成员又能当字符串比较；`tool.value` 取原始字符串，`tool.name` 取成员名。

枚举的合法值会进 OpenAPI，/docs 里是下拉框，调用方不用猜有哪些工具。

`{file_path:path}` 让参数吃掉后续所有斜杠，适合文件路径类接口；代价是它后面的固定段再也匹配不到，慎用。

```python
@app.get('/files/{file_path:path}')
def read_file(file_path: str):
    return {'file_path': file_path}  # /files/a/b.txt -> 'a/b.txt'
```

## 完整示例

运行 `examples/stage1/02_path_params.py`，它用 TestClient 自测并打印结果，核心片段：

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

## 常见坑

- 固定路径写在参数路径后面被吞。
- 路径参数名与函数参数名不一致导致报错/拿不到值。
- 以为路径参数可可选，给它写默认值却仍 404。
- 枚举忘了继承 str，序列化/比较时行为怪异。

## 项目对照（agent-starter）

- 以后 Agent 要支持多会话时，`/sessions/{session_id}/messages` 就是典型路径参数用法。
- 工具名若放路径里，用 Enum 限定 calc/search 等合法工具，比拿到字符串再查 TOOLS 字典更早拦截非法值。
- app.py 现在没有路径参数；加「查某次调用记录 /calls/{call_id}」时 call_id 标 int，非法 id 自动 422。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 本章自检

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

- [ ] 能写 int 路径参数并预判非法值的 422
- [ ] 知道固定路径优先注册的原因
- [ ] 能用 Enum 限定合法取值
- [ ] 知道 :path 转换器的用途与代价
