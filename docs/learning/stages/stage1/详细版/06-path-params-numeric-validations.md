# 路径参数数值校验 ⭐

清单：[阶段1 06-path-params-numeric-validations](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/path-params-numeric-validations/

路径参数除了转类型，还能限定数值范围：id 必须为正、页码不能为 0。用 `Annotated[int, Path(gt=0)]` 把范围校验写进声明。

## 本节目标

- 能用 Path 写数值范围校验并预判边界
- 知道 Query 数值校验与 Path 同构
- 能区分 422 格式层与 404 业务层

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- **`Path()` 是路径参数版的 Query()**：`Annotated[int, Path(gt=0)]` 表示该路径参数必须大于 0。
- **数值约束四件套**：`gt` 大于、`ge` 大于等于、`lt` 小于、`le` 小于等于，对 int/float 都适用。
- **不满足范围返回 422**，和类型转换失败一样在进函数前拦截，detail 的 loc 指向 path。
- **Path() 也能带 title/description** 进文档，说明这个 id 是什么。
- **查询参数的数值校验同理用 Query(gt=...)**：如 limit 限定 1~100，防一次拉爆，写法与 Path 完全一致只是换函数名。
- **浮点参数同样可限范围**：如 temperature 路径/查询参数 ge=0, le=2。
- **范围校验不替代业务校验**：id>0 是格式层；id 对应的记录存不存在是业务层，要自己查后抛 404。

</details>

## 官方教程原文

> 以下为 FastAPI 官方中文教程原文（MIT 许可），章节顺序、讲解、代码示例与图片均以官方为准。

与使用 `Query` 为查询参数声明更多的校验和元数据的方式相同，你也可以使用 `Path` 为路径参数声明相同类型的校验和元数据。

### 导入 `Path` { #import-path }

首先，从 `fastapi` 导入 `Path`，并导入 `Annotated`：

```python
from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get")],
    q: Annotated[str | None, Query(alias="item-query")] = None,
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

> **注意：注意**
>
>
> FastAPI 在 0.95.0 版本添加了对 `Annotated` 的支持（并开始推荐使用它）。
>
> 如果你使用的是更旧的版本，尝试使用 `Annotated` 会报错。
>
> 请确保在使用 `Annotated` 之前，将 FastAPI 版本[升级](https://fastapi.tiangolo.com/zh/tutorial/.deployment/versions/#upgrading-the-fastapi-versions)到至少 0.95.1。
>

### 声明元数据 { #declare-metadata }

你可以声明与 `Query` 相同的所有参数。

例如，要为路径参数 `item_id` 声明 `title` 元数据值，你可以这样写：

```python
from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get")],
    q: Annotated[str | None, Query(alias="item-query")] = None,
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

> **注意：注意**
>
>
> 路径参数总是必需的，因为它必须是 URL 路径的一部分。在其类型中添加 `None` 并不会使其变为可选参数。使用 `Path` 声明的参数不能有默认值。
>

### 按需对参数排序 { #order-the-parameters-as-you-need }

> **提示：提示**
>
>
> 如果你使用 `Annotated`，这点可能不那么重要或必要。
>

假设你想要将查询参数 `q` 声明为必需的 `str`。

并且你不需要为该参数声明其他内容，所以实际上不需要用到 `Query`。

但是你仍然需要为路径参数 `item_id` 使用 `Path`。并且出于某些原因你不想使用 `Annotated`。

如果你将带有“默认值”的参数放在没有“默认值”的参数之前，Python 会报错。

不过你可以重新排序，让没有默认值的参数（查询参数 `q`）放在最前面。

对 **FastAPI** 来说这无关紧要。它会通过参数的名称、类型和默认值声明（`Query`、`Path` 等）来检测参数，而不关心顺序。

因此，你可以将函数声明为：

```python
from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(q: str, item_id: int = Path(title="The ID of the item to get")):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

但请记住，如果你使用 `Annotated`，你就不会遇到这个问题，因为你没有使用 `Query()` 或 `Path()` 作为函数参数的默认值。

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    q: str, item_id: Annotated[int, Path(title="The ID of the item to get")]
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

### 按需对参数排序的技巧 { #order-the-parameters-as-you-need-tricks }

> **提示：提示**
>
>
> 如果你使用 `Annotated`，这点可能不那么重要或必要。
>

这里有一个**小技巧**，可能会很方便，但你并不会经常需要它。

如果你想要：

* 在没有 `Query` 且没有任何默认值的情况下声明查询参数 `q`
* 使用 `Path` 声明路径参数 `item_id`
* 让它们的顺序与上面不同
* 不使用 `Annotated`

...Python 为此有一个小的特殊语法。

在函数的第一个参数位置传入 `*`。

Python 不会对这个 `*` 做任何事，但它会知道之后的所有参数都应该作为关键字参数（键值对）来调用，也被称为 <abbr title="来自：K-ey W-ord Arg-uments - 关键字参数"><code>kwargs</code></abbr>。即使它们没有默认值。

```python
from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(*, item_id: int = Path(title="The ID of the item to get"), q: str):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

#### 使用 `Annotated` 更好 { #better-with-annotated }

请记住，如果你使用 `Annotated`，因为你没有使用函数参数的默认值，所以你不会有这个问题，你大概率也不需要使用 `*`。

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get")], q: str
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

### 数值校验：大于等于 { #number-validations-greater-than-or-equal }

使用 `Query` 和 `Path`（以及你稍后会看到的其他类）你可以声明数值约束。

在这里，使用 `ge=1` 后，`item_id` 必须是一个整数，值要大于等于（`g`reater than or `e`qual）`1`。

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get", ge=1)], q: str
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

### 数值校验：大于和小于等于 { #number-validations-greater-than-and-less-than-or-equal }

同样适用于：

* `gt`：大于（`g`reater `t`han）
* `le`：小于等于（`l`ess than or `e`qual）

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    item_id: Annotated[int, Path(title="The ID of the item to get", gt=0, le=1000)],
    q: str,
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    return results
```

### 数值校验：浮点数、大于和小于 { #number-validations-floats-greater-than-and-less-than }

数值校验同样适用于 `float` 值。

能够声明 <abbr title="greater than - 大于"><code>gt</code></abbr> 而不仅仅是 <abbr title="greater than or equal - 大于等于"><code>ge</code></abbr> 在这里变得很重要。例如，你可以要求一个值必须大于 `0`，即使它小于 `1`。

因此，`0.5` 将是有效值。但是 `0.0` 或 `0` 不是。

对于 <abbr title="less than - 小于"><code>lt</code></abbr> 也是一样的。

```python
from typing import Annotated

from fastapi import FastAPI, Path, Query

app = FastAPI()

@app.get("/items/{item_id}")
async def read_items(
    *,
    item_id: Annotated[int, Path(title="The ID of the item to get", ge=0, le=1000)],
    q: str,
    size: Annotated[float, Query(gt=0, lt=10.5)],
):
    results = {"item_id": item_id}
    if q:
        results.update({"q": q})
    if size:
        results.update({"size": size})
    return results
```

### 总结 { #recap }

你能够以与[查询参数和字符串校验](https://fastapi.tiangolo.com/zh/tutorial/query-params-str-validations/)相同的方式使用 `Query`、`Path`（以及其他你还没见过的类）声明元数据和字符串校验。

而且你还可以声明数值校验：

* `gt`：大于（`g`reater `t`han）
* `ge`：大于等于（`g`reater than or `e`qual）
* `lt`：小于（`l`ess `t`han）
* `le`：小于等于（`l`ess than or `e`qual）

> **注意：注意**
>
>
> `Query`、`Path` 以及你后面会看到的其他类，都是一个通用 `Param` 类的子类。
>
> 它们都共享相同的参数，用于你已看到的额外校验和元数据。
>

> **注意：技术细节**
>
>
> 当你从 `fastapi` 导入 `Query`、`Path` 和其他对象时，它们实际上是函数。
>
> 当被调用时，它们会返回同名类的实例。
>
> 也就是说，你导入的是函数 `Query`。当你调用它时，它会返回一个同名的 `Query` 类的实例。
>
> 之所以使用这些函数（而不是直接使用类），是为了让你的编辑器不要因为它们的类型而标记错误。
>
> 这样你就可以使用常规的编辑器和编码工具，而不必添加自定义配置来忽略这些错误。
>

## 增补：标注图

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
@app.get(&quot;/calls/{call_id}&quot;)<br>
def get_call(call_id: Annotated[int, <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">Path(gt=0)</span>]):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;call_id&quot;: call_id}<br>
<br>
@app.get(&quot;/calls&quot;)<br>
def list_calls(limit: Annotated[int, <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">Query(ge=1, le=100)</span>] <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">= 10</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;limit&quot;: limit}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">Path(gt=0)</b>：路径参数数值约束：必须大于 0，传 0 或负数 422</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">ge/le</b>：查询参数范围：1~100，ge 是 ≥、le 是 ≤，gt/lt 是严格大于/小于</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">= 10</b>：校验和默认值共存：不传用 10，传了先校验再用</span></div>
</div>
</div>

## 增补：一问一答

**问**：Path(gt=0) 与 Path(ge=0) 区别？

<details><summary>看答案</summary>
gt 严格大于 0（0 不合法），ge 大于等于 0（0 合法）。
</details>

**问**：id 合法但记录不存在，返回 422 还是 404？

<details><summary>看答案</summary>
404；422 是格式/范围校验，存在性是业务校验自己抛 HTTPException。
</details>

**问**：limit 封顶用哪个函数？

<details><summary>看答案</summary>
查询参数用 Query(ge=1, le=100)，规则参数与 Path 相同。
</details>

## 增补：项目对照（agent-starter）

- 以后 /calls/{call_id}、/sessions/{session_id} 都应加 Path(gt=0)，负数 id 直接 422 不进业务代码。
- 历史列表 limit 用 Query(ge=1, le=100) 封顶，这是防滥用的基本功。
- temperature 若做查询参数，ge=0/le=2 与 LLM 接口的合法范围对齐，非法值在自家接口就拦掉。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**数值范围用 gt/ge/lt/le 声明在 Path/Query 里**。校验在进函数前完成，函数里拿到的永远是合法值。

## 本章自检

- [ ] 能用 Path 写数值范围校验并预判边界
- [ ] 知道 Query 数值校验与 Path 同构
- [ ] 能区分 422 格式层与 404 业务层
