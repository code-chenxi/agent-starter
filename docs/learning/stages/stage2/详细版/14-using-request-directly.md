# 直接使用 Request 对象

清单：[阶段2 14-using-request-directly](../../../fastapi-prerequisites.md#阶段-2进阶主题)

官方链接：https://fastapi.tiangolo.com/zh/advanced/using-request-directly/（MIT 许可）

## 本节目标

- 能用 Request 读原始 body 验签
- 会 url_for 反查
- 知道何时不该用 Request

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **Request 是逃生舱**：能用参数声明就别直接摸 Request，文档与校验都靠声明
- **await request.json()/body()**：读原始请求体，适合签名校验、透传转发
- **request.headers/query_params**：动态头名、未知参数时用；已知参数仍走声明
- **request.client.host**：客户端 IP；代理后要看 X-Forwarded-For（18节）
- **request.url_for 反查**：按路由 name 生成 URL，改路径不用改引用处
- **body 只能读一次**：流式读取后缓存，重复读要靠框架缓存机制，别自己再读原始流

</details>

至此，我们已经使用多种类型声明了请求的各种组件。

并从以下对象中提取数据：

* 路径参数
* 请求头
* Cookies
* 等

**FastAPI** 使用这种方式验证数据、转换数据，并自动生成 API 文档。

但有时，我们也需要直接访问 `Request` 对象。

### `Request` 对象的细节 { #details-about-the-request-object }

实际上，**FastAPI** 的底层是 **Starlette**，**FastAPI** 只不过是在 **Starlette** 顶层提供了一些工具，所以能直接使用 Starlette 的 [`Request`](https://starlette.dev/requests/) 对象。

但直接从 `Request` 对象提取数据时（例如，读取请求体），这些数据不会被 **FastAPI** 验证、转换或文档化（使用 OpenAPI，为自动的 API 用户界面）。

不过，仍可以验证、转换与注释（使用 Pydantic 模型的请求体等）其它正常声明的参数。

但在某些特定情况下，还是需要提取 `Request` 对象。

### 直接使用 `Request` 对象 { #use-the-request-object-directly }

假设要在*路径操作函数*中获取客户端 IP 地址/主机。

此时，需要直接访问请求。

```python
from fastapi import FastAPI, Request

app = FastAPI()

@app.get("/items/{item_id}")
def read_root(item_id: str, request: Request):
    client_host = request.client.host
    return {"client_host": client_host, "item_id": item_id}
```

把*路径操作函数*的参数类型声明为 `Request`，**FastAPI** 就能把 `Request` 传递到参数里。

> **提示：提示**
>
>
> 注意，本例除了声明请求参数之外，还声明了路径参数。
>
> 因此，能够提取、验证路径参数、并转换为指定类型，还可以用 OpenAPI 注释。
>
> 同样，你也可以正常声明其它参数，而且还可以提取 `Request`。
>

### `Request` 文档 { #request-documentation }

你可以在[Starlette 官方文档站点的 `Request` 对象](https://starlette.dev/requests/)中阅读更多细节。

> **注意：技术细节**
>
>
> 你也可以使用 `from starlette.requests import Request`。
>
> **FastAPI** 直接提供它只是为了方便开发者，但它直接来自 Starlette。
>

## 标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.post(&#x27;/webhook&#x27;)<br>
async def webhook(request: <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Request</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;raw = <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">await</span> request.body()<br>
&nbsp;&nbsp;&nbsp;&nbsp;verify(<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">request.headers</span>[&#x27;x-signature&#x27;], raw)
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Request 是逃生舱</b>：能用参数声明就别直接摸 Request，文档与校验都靠声明</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">await request.json()/body()</b>：读原始请求体，适合签名校验、透传转发</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">request.headers/query_params</b>：动态头名、未知参数时用；已知参数仍走声明</span></div>
</div>
</div>

## 一问一答

**问**：验签为什么要原始 body？

<details><summary>看答案</summary>
签名对原始字节算，重新序列化会变。
</details>

**问**：url_for 的好处？

<details><summary>看答案</summary>
改路径不改引用，自动带 root_path。
</details>

**问**：Request 与参数声明能混用吗？

<details><summary>看答案</summary>
能，各管一段。
</details>

## 项目对照（agent-starter）

对照 agent-starter：接第三方 webhook 回调时要拿原始 body 验签，必须用 Request；普通 /chat 参数继续声明式，别全改成摸 Request。

## 动手任务

1. 按官方示例在 Windows 上把本节代码跑起来，在 /docs 或浏览器里验证本节行为。
2. 改一处本节核心代码，先预测结果再刷新验证；对照示例 `examples/stage2/` 同编号文件。

## 总结

声明式参数不够用时注入 Request：原始头、原始 body、客户端地址、url_for 反查路由，全在它身上。

- 全接口摸 Request，丢掉校验与文档
- 验签时用解析后的 JSON 重新序列化，签名对不上

## 本章自检

- [ ] 能用 Request 读原始 body 验签
- [ ] 会 url_for 反查
- [ ] 知道何时不该用 Request
- [ ] 示例 `examples/stage2/14_using_request_directly.py` 能独立跑通并看懂每条断言
