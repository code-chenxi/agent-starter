# 查询参数 ⭐

清单：[阶段1 03-query-params](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/query-params/

URL 问号后面的 `?limit=10&offset=0` 就是查询参数。函数参数只要不在路径模板里、又是简单类型，FastAPI 自动把它当查询参数。

## 本节目标

- 能区分路径/查询/请求体参数的判定规则
- 能写可选与必填查询参数并预判 422
- 知道 bool 查询参数的解析范围
- 能为列表接口设计分页查询参数

## 核心要点速览

- **不在路径里的简单类型参数 = 查询参数**：`def list_calls(limit: int = 10)` 对应 `?limit=10`，不用任何装饰器标注。
- **有默认值 = 可选，没默认值 = 必填**：必填查询参数缺失返回 422；`str | None = None` 是可选且可为空的惯用写法。
- **类型同样自动转换**：`?limit=abc` 而 limit: int 时 422；bool 参数接受 true/false/1/0/on/off 等多种写法。
- **路径参数与查询参数可混用**：`/sessions/{session_id}/messages?limit=20`，前者定位资源、后者控制返回方式。
- **查询参数适合过滤、分页、排序**这类「不改变资源身份」的选项；定位某个资源用路径参数。
- **默认值写在函数签名里就是文档默认值**，/docs 会展示，调用方不传就用它。
- **和 Spring 对照**：≈ `@RequestParam`，只是 FastAPI 靠「不在路径里」自动推断，不用逐个标注。

## 1. 可选、必填与默认值

`limit: int = 10`：不传用 10，传了用传的并转 int。

`q: str | None = None`：不传是 None，函数里据此判断「没给过滤条件」。

`token: str`（无默认值）：必填，缺失 422，detail 的 loc 是 ['query','token']。

注意 Python 语法：有默认值的参数必须排在无默认值参数后面，路径参数通常写前面。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/sessions/{session_id}/messages&quot;)<br>
def list_messages(<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">session_id: int</span>, <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">limit: int = 10</span>,<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">keyword: str | None = None</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;session_id&quot;: session_id, &quot;limit&quot;: limit}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">无默认值</b>：不在路径里又没默认值 = 必填查询参数，缺了 422</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">limit = 10</b>：有默认值 = 可选，不传用 10，传了自动转 int</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">str | None = None</b>：可选且可空，约等于 Spring @RequestParam(required=false)</span></div>
</div>
</div>

**问**：参数有默认值和没默认值，调用方不传时分别怎样？

<details><summary>看答案</summary>
有默认值用默认值继续；没默认值是必填，缺失返回 422。
</details>

## 2. 类型转换细节

查询字符串本质全是文本，转换规则与路径参数相同：int/float/bool/datetime 都由 Pydantic 解析。

bool 的可接受值较宽：true/false、1/0、yes/no、on/off（大小写不敏感），传 'maybe' 则 422。

列表型查询参数要写 `list[str]` 并配合 Query()（第5节），裸写在旧版本行为不同，记住用 Annotated + Query。

```python
@app.get('/calls')
def list_calls(limit: int = 10, only_failed: bool = False):
    return {'limit': limit, 'only_failed': only_failed}
```

**问**：`?verbose=1` 而 verbose: bool，结果是？

<details><summary>看答案</summary>
True；bool 解析接受 1/true/on/yes 等。
</details>

## 3. 与路径参数的搭配与分工

一个接口可同时有路径、查询、请求体三类参数，FastAPI 按声明位置和类型自动分拣：路径模板里的进路径，简单类型进查询，BaseModel 进请求体。

分工原则：资源身份进路径（/sessions/3），展示/过滤选项进查询（?limit=20），结构化数据进请求体（POST 的 JSON）。

把过滤条件塞进路径（如 /calls/tool/calc）会让组合爆炸，查询参数天然支持任意组合。

**问**：过滤条件该放路径还是查询？

<details><summary>看答案</summary>
查询参数；路径用于定位资源本身。
</details>

## 4. 完整示例

运行 `examples/stage1/03_query_params.py`，它用 TestClient 自测并打印结果，核心片段：

```python
@app.get("/sessions/{session_id}/messages")
def list_messages(session_id: int, limit: int = 10, keyword: str | None = None):
    return {"session_id": session_id, "limit": limit, "keyword": keyword}
# GET /sessions/3/messages?limit=5&keyword=calc
```

## 5. 常见坑

- 必填查询参数忘了给默认值，调用方不传就 422 还以为是 bug。
- 用 `q: str = None` 而不写 `str | None`，类型标注与实际不符。
- 把密钥/令牌放查询参数，进访问日志和浏览器历史。
- limit 不设上限，调用方传 1000000 把接口拖垮（校验见第5/6节思路）。

## 6. 项目对照（agent-starter）

- 给 Agent 加调用历史列表时，`GET /calls?limit=20&tool=calc` 的 limit/tool 就是查询参数。
- 分页三件套 limit/offset 或 page/size 是查询参数的经典场景，默认值给合理上限防止一次拉爆。
- 调试开关如 `?debug=true` 也放查询参数，但别把密钥放 URL 里（会进日志）。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 总结

一句话：**不在路径里、又是简单类型的参数就是查询参数**。有默认值可选、没默认值必填，`str | None = None` 是可选可空的标准写法。

## 本章自检

- [ ] 能区分路径/查询/请求体参数的判定规则
- [ ] 能写可选与必填查询参数并预判 422
- [ ] 知道 bool 查询参数的解析范围
- [ ] 能为列表接口设计分页查询参数
