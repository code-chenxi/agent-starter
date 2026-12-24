# 查询参数字符串校验 ⭐

清单：[阶段1 05-query-params-str-validations](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/query-params-str-validations/

光有类型不够：搜索词不能太长、不能全是空格、格式要合规。用 `Annotated[str, Query(...)]` 给查询参数加长度、正则、别名等校验与文档信息。

## 本节目标

- 能用 Annotated + Query 写限长校验
- 知道 pattern 的匹配语义与锚点
- 会用 alias 处理连字符参数名
- 会接收列表型查询参数

## 核心要点速览

- **现代写法 `Annotated[str | None, Query(max_length=50)] = None`**：类型和校验规则分开写，默认值仍在等号后。
- **字符串校验三件套**：`min_length`、`max_length`、`pattern`（正则，旧版叫 regex）；不满足返回 422。
- **`Query()` 还能带文档信息**：title、description、examples 会进 /docs，让调用方知道怎么传。
- **别名 alias**：URL 里想用 `item-query` 这种带连字符的名字（Python 变量名不能有连字符），用 `Query(alias='item-query')` 映射。
- **列表查询参数**：`Annotated[list[str], Query()] = []` 对应 `?tag=a&tag=b`，同名参数重复出现收成列表。
- **deprecated=True** 标记参数已弃用，文档里划线提示，适合接口演进时过渡。
- **校验写在参数声明处而非函数体里**：非法请求在进函数前就被 422 挡掉，函数只处理合法数据。

## 1. Annotated + Query 的结构

`Annotated[类型, Query(规则)]` 把「是什么类型」和「有什么约束」分开，编辑器和类型检查器都认。

旧写法 `q: str = Query(max_length=50)` 把默认值位置塞了 Query 对象，现已不推荐，新代码一律 Annotated。

同样的 Annotated 模式后面反复出现：Path、Body、Field、Cookie、Header 全是这个套路，学一次通全程。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/search&quot;)<br>
def search(q: <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Annotated[str, Query(<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">min_length=1</span>,</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;max_length=50, <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">pattern=r&quot;^[\w ]+$&quot;</span>)]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;q&quot;: q}<br>
<br>
@app.get(&quot;/calls&quot;)<br>
def list_calls(tag: Annotated[<span style="border:2.5px dashed #f97316;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(249,115,22,.16);color:#f97316">list[str]</span>, Query()] = []):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;tag&quot;: tag}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Annotated + Query</b>：类型和校验规则分开写：str 是类型，Query 里是约束</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">min_length/max_length</b>：长度校验，不满足直接 422，约等于 Bean Validation 的 @Size</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">pattern</b>：正则校验，只允许字母数字下划线和空格</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #f97316;border-radius:5px;margin-top:4px;background:rgba(249,115,22,.25)"></span><span><b style="color:#f97316">list[str]</b>：同名参数重复传 ?tag=a&tag=b，自动收成列表</span></div>
</div>
</div>

![FastAPI 官方文档示意图](../assets/05-query-params-str-validations-image01.png)

![FastAPI 官方文档示意图](../assets/05-query-params-str-validations-image02.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/)（MIT 许可）</small>

**问**：Annotated 里 Query 的位置和默认值位置分别是？

<details><summary>看答案</summary>
校验规则在 Annotated 第二个参数的 Query() 里，默认值写在等号后。
</details>

## 2. 长度与正则校验

min_length/max_length 按字符数算；pattern 是正则，用 re.search 语义匹配，想全串匹配自己加 ^...$。

正则里写原始字符串 r'...' 避免转义坑；pattern 不匹配返回 422，msg 会说明不满足 pattern。

校验是防滥用的第一道闸：限长防超大输入，pattern 防注入字符，但别把业务规则全塞正则，可读性会崩。

```python
q: Annotated[str, Query(min_length=1, max_length=50)]
# ?q=  -> 422(太短); ?q=超长... -> 422(太长)
```

**问**：URL 参数名带连字符怎么办？

<details><summary>看答案</summary>
Query(alias='item-query')，函数内仍用合法变量名。
</details>

## 3. 别名、列表与弃用标记

alias 后 URL 里必须用别名传参，原变量名传参会被当未知参数忽略（必填时就 422）。

列表参数不传时用默认值 []；注意可变默认值在这里安全，因为 FastAPI/Pydantic 会拷贝，不像普通函数那样共享。

deprecated=True 只影响文档展示，不影响功能；真要下线参数先 deprecated 过渡一版再删。

**问**：?tag=a&tag=b 怎么接收？

<details><summary>看答案</summary>
Annotated[list[str], Query()]，得到 ['a','b']。
</details>

## 4. 完整示例

运行 `examples/stage1/05_query_params_str_validations.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from typing import Annotated
from fastapi import Query

@app.get("/search")
def search(q: Annotated[str, Query(min_length=1, max_length=50, pattern=r"^[\w ]+$")]):
    return {"q": q}

@app.get("/calls")
def list_calls(tag: Annotated[list[str], Query()] = []):
    return {"tag": tag}  # ?tag=calc&tag=search
```

## 5. 常见坑

- 用旧写法 q: str = Query(...) 导致类型检查报错/默认值语义混乱。
- pattern 忘了 ^$ 锚点，以为全串校验实际只匹配子串。
- alias 后还用变量名传参，查半天为何 422。
- 列表参数忘了 Query()，同名多值收不全。

## 6. 项目对照（agent-starter）

- Agent 历史搜索接口的 keyword 应限长（如 max_length=100），防止超长查询打爆日志/数据库。
- 工具名过滤参数若用查询参数，可用 pattern 限定字符集，或更推荐 Enum（第2节思路）。
- app.py 的 text 限长用的是 Field（请求体版），Query 是查询参数版，规则参数名一致、学一套通两处。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 总结

一句话：**字符串校验用 Annotated + Query 声明**。长度、正则不满足直接 422，列表参数靠同名重复传。

## 本章自检

- [ ] 能用 Annotated + Query 写限长校验
- [ ] 知道 pattern 的匹配语义与锚点
- [ ] 会用 alias 处理连字符参数名
- [ ] 会接收列表型查询参数
