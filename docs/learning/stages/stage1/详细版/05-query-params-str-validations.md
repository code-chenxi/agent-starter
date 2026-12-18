# 查询参数字符串校验（清单 阶段1 05-query-params-str-validations） ⭐（12 周计划必学）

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

## Annotated + Query 的结构

`Annotated[类型, Query(规则)]` 把「是什么类型」和「有什么约束」分开，编辑器和类型检查器都认。

旧写法 `q: str = Query(max_length=50)` 把默认值位置塞了 Query 对象，现已不推荐，新代码一律 Annotated。

同样的 Annotated 模式后面反复出现：Path、Body、Field、Cookie、Header 全是这个套路，学一次通全程。

## 长度与正则校验

min_length/max_length 按字符数算；pattern 是正则，用 re.search 语义匹配，想全串匹配自己加 ^...$。

正则里写原始字符串 r'...' 避免转义坑；pattern 不匹配返回 422，msg 会说明不满足 pattern。

校验是防滥用的第一道闸：限长防超大输入，pattern 防注入字符，但别把业务规则全塞正则，可读性会崩。

```python
q: Annotated[str, Query(min_length=1, max_length=50)]
# ?q=  -> 422(太短); ?q=超长... -> 422(太长)
```

## 别名、列表与弃用标记

alias 后 URL 里必须用别名传参，原变量名传参会被当未知参数忽略（必填时就 422）。

列表参数不传时用默认值 []；注意可变默认值在这里安全，因为 FastAPI/Pydantic 会拷贝，不像普通函数那样共享。

deprecated=True 只影响文档展示，不影响功能；真要下线参数先 deprecated 过渡一版再删。

## 完整示例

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

## 常见坑

- 用旧写法 q: str = Query(...) 导致类型检查报错/默认值语义混乱。
- pattern 忘了 ^$ 锚点，以为全串校验实际只匹配子串。
- alias 后还用变量名传参，查半天为何 422。
- 列表参数忘了 Query()，同名多值收不全。

## 项目对照（agent-starter）

- Agent 历史搜索接口的 keyword 应限长（如 max_length=100），防止超长查询打爆日志/数据库。
- 工具名过滤参数若用查询参数，可用 pattern 限定字符集，或更推荐 Enum（第2节思路）。
- app.py 的 text 限长用的是 Field（请求体版），Query 是查询参数版，规则参数名一致、学一套通两处。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 本章自检

1. Annotated 里 Query 的位置和默认值位置分别是？
   <details><summary>看答案</summary>
   校验规则在 Annotated 第二个参数的 Query() 里，默认值写在等号后。
   </details>
2. URL 参数名带连字符怎么办？
   <details><summary>看答案</summary>
   Query(alias='item-query')，函数内仍用合法变量名。
   </details>
3. ?tag=a&tag=b 怎么接收？
   <details><summary>看答案</summary>
   Annotated[list[str], Query()]，得到 ['a','b']。
   </details>

- [ ] 能用 Annotated + Query 写限长校验
- [ ] 知道 pattern 的匹配语义与锚点
- [ ] 会用 alias 处理连字符参数名
- [ ] 会接收列表型查询参数
