# 额外状态码

清单：[阶段2 03-additional-status-codes](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/additional-status-codes/（MIT 许可）

## 本节目标

- 能为增删异步三场景选对状态码
- 知道 204 不能带 body
- 会用 status 常量

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **status_code 写在装饰器**：@app.post(..., status_code=201) 同时进文档，客户端一看便知
- **204 不能带响应体**：删除成功返回 Response(status_code=204)，带 body 会被客户端/代理嫌弃
- **202 表示已受理未完成**：异步任务入队返回 202+任务 id，轮询或回调拿结果
- **状态码是契约不是装饰**：前端按状态码分支，乱用 200 包错误会让所有调用方写特判
- **from fastapi import status**：用 status.HTTP_201_CREATED 常量比裸数字可读、好搜索

</details>

**FastAPI** 默认使用 `JSONResponse` 返回一个响应，将你的 *路径操作* 中的返回内容放到该 `JSONResponse` 中。

**FastAPI** 会自动使用默认的状态码或者使用你在 *路径操作* 中设置的状态码。

### 额外的状态码 { #additional-status-codes_1 }

如果你想要返回主要状态码之外的状态码，你可以通过直接返回一个 `Response` 来实现，比如 `JSONResponse`，然后直接设置额外的状态码。

例如，假设你想有一个 *路径操作* 能够更新条目，并且更新成功时返回 200 「成功」 的 HTTP 状态码。

但是你也希望它能够接受新的条目。并且当这些条目不存在时，会自动创建并返回 201 「创建」的 HTTP 状态码。

要实现它，导入 `JSONResponse`，然后在其中直接返回你的内容，并将 `status_code` 设置为你要的值。

```python
from typing import Annotated

from fastapi import Body, FastAPI, status
from fastapi.responses import JSONResponse

app = FastAPI()

items = {"foo": {"name": "Fighters", "size": 6}, "bar": {"name": "Tenders", "size": 3}}

@app.put("/items/{item_id}")
async def upsert_item(
    item_id: str,
    name: Annotated[str | None, Body()] = None,
    size: Annotated[int | None, Body()] = None,
):
    if item_id in items:
        item = items[item_id]
        item["name"] = name
        item["size"] = size
        return item
    else:
        item = {"name": name, "size": size}
        items[item_id] = item
        return JSONResponse(status_code=status.HTTP_201_CREATED, content=item)
```

> **警告：警告**
>
>
> 当你直接返回一个像上面例子中的 `Response` 对象时，它会直接返回。
>
> 它不会用模型等进行序列化。
>
> 确保其中有你想要的数据，且返回的值为合法的 JSON（如果你使用 `JSONResponse` 的话）。
>

> **注意：技术细节**
>
>
> 你也可以使用 `from starlette.responses import JSONResponse`。　
>
> 出于方便，**FastAPI** 为开发者提供同 `starlette.responses` 一样的 `fastapi.responses`。但是大多数可用的响应都是直接来自 Starlette。`status` 也是一样。
>

### OpenAPI 和 API 文档 { #openapi-and-api-docs }

如果你直接返回额外的状态码和响应，它们不会包含在 OpenAPI 方案（API 文档）中，因为 FastAPI 没办法预先知道你要返回什么。

但是你可以使用：[额外的响应](https://fastapi.tiangolo.com/zh/additional-responses/)，在代码中记录这些内容。

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">from</span> fastapi import status<br>
@app.post(&#x27;/sessions&#x27;, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">status_code</span>=status.HTTP_201_CREATED)<br>
def create(): return {&#x27;id&#x27;: 1}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">status_code 写在装饰器</b>：@app.post(..., status_code=201) 同时进文档，客户端一看便知</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">from fastapi import status</b>：用 status.HTTP_201_CREATED 常量比裸数字可读、好搜索</span></div>
</div>
</div>

## 一问一答

**问**：创建成功用哪个码？

<details><summary>看答案</summary>
201 Created。
</details>

**问**：202 和 200 区别？

<details><summary>看答案</summary>
202 已受理未完成，200 已完成。
</details>

**问**：204 能带 JSON 吗？

<details><summary>看答案</summary>
不能，无响应体。
</details>

## 项目对照（agent-starter）

对照 agent-starter：新建会话 201、删除会话 204、提交长任务（如批量评估）202 返回 job_id；聊天成功才是 200。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

默认 200 不是唯一答案：创建 201、无内容 204、已接受 202，用 status_code 参数声明，用 Response 返回无体响应。

- 删除接口返回 200+{'ok':true}，与团队约定不一致
- 204 还塞 JSON body

## 本章自检

- [ ] 能为增删异步三场景选对状态码
- [ ] 知道 204 不能带 body
- [ ] 会用 status 常量
- [ ] 示例 `examples/stage2/03_additional_status_codes.py` 能独立跑通并看懂每条断言
