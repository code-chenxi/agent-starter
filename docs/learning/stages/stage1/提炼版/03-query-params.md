# 查询参数（清单 阶段1 03-query-params） ⭐

官方链接：https://fastapi.tiangolo.com/tutorial/query-params/

URL 问号后面的 `?limit=10&offset=0` 就是查询参数。函数参数只要不在路径模板里、又是简单类型，FastAPI 自动把它当查询参数。

## 核心要点

- **不在路径里的简单类型参数 = 查询参数**：`def list_calls(limit: int = 10)` 对应 `?limit=10`，不用任何装饰器标注。
- **有默认值 = 可选，没默认值 = 必填**：必填查询参数缺失返回 422；`str | None = None` 是可选且可为空的惯用写法。
- **类型同样自动转换**：`?limit=abc` 而 limit: int 时 422；bool 参数接受 true/false/1/0/on/off 等多种写法。
- **路径参数与查询参数可混用**：`/sessions/{session_id}/messages?limit=20`，前者定位资源、后者控制返回方式。
- **查询参数适合过滤、分页、排序**这类「不改变资源身份」的选项；定位某个资源用路径参数。
- **默认值写在函数签名里就是文档默认值**，/docs 会展示，调用方不传就用它。
- **和 Spring 对照**：≈ `@RequestParam`，只是 FastAPI 靠「不在路径里」自动推断，不用逐个标注。

## 最小示例

```python
@app.get("/sessions/{session_id}/messages")
def list_messages(session_id: int, limit: int = 10, keyword: str | None = None):
    return {"session_id": session_id, "limit": limit, "keyword": keyword}
# GET /sessions/3/messages?limit=5&keyword=calc
```

完整可运行示例：`examples/stage1/03_query_params.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- 给 Agent 加调用历史列表时，`GET /calls?limit=20&tool=calc` 的 limit/tool 就是查询参数。
- 分页三件套 limit/offset 或 page/size 是查询参数的经典场景，默认值给合理上限防止一次拉爆。
- 调试开关如 `?debug=true` 也放查询参数，但别把密钥放 URL 里（会进日志）。

## 自测题

1. 参数有默认值和没默认值，调用方不传时分别怎样？
   <details><summary>看答案</summary>
   有默认值用默认值继续；没默认值是必填，缺失返回 422。
   </details>
2. `?verbose=1` 而 verbose: bool，结果是？
   <details><summary>看答案</summary>
   True；bool 解析接受 1/true/on/yes 等。
   </details>
3. 过滤条件该放路径还是查询？
   <details><summary>看答案</summary>
   查询参数；路径用于定位资源本身。
   </details>
