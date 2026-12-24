# 路径参数数值校验 ⭐

清单：[阶段1 06-path-params-numeric-validations](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/path-params-numeric-validations/

路径参数除了转类型，还能限定数值范围：id 必须为正、页码不能为 0。用 `Annotated[int, Path(gt=0)]` 把范围校验写进声明。

## 本节目标

- 能用 Path 写数值范围校验并预判边界
- 知道 Query 数值校验与 Path 同构
- 能区分 422 格式层与 404 业务层

## 核心要点速览

- **`Path()` 是路径参数版的 Query()**：`Annotated[int, Path(gt=0)]` 表示该路径参数必须大于 0。
- **数值约束四件套**：`gt` 大于、`ge` 大于等于、`lt` 小于、`le` 小于等于，对 int/float 都适用。
- **不满足范围返回 422**，和类型转换失败一样在进函数前拦截，detail 的 loc 指向 path。
- **Path() 也能带 title/description** 进文档，说明这个 id 是什么。
- **查询参数的数值校验同理用 Query(gt=...)**：如 limit 限定 1~100，防一次拉爆，写法与 Path 完全一致只是换函数名。
- **浮点参数同样可限范围**：如 temperature 路径/查询参数 ge=0, le=2。
- **范围校验不替代业务校验**：id>0 是格式层；id 对应的记录存不存在是业务层，要自己查后抛 404。

## 1. gt/ge/lt/le 的组合

四个约束可任意组合：`Path(ge=1, le=100)` 是闭区间，`Path(gt=0, lt=1)` 是开区间，混搭也行。

约束会写进 OpenAPI 的 minimum/maximum/exclusiveMinimum，/docs 和客户端生成工具都认。

对 float 参数同样有效，如 `Path(ge=0.0, le=1.0)` 限定概率值。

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

**问**：Path(gt=0) 与 Path(ge=0) 区别？

<details><summary>看答案</summary>
gt 严格大于 0（0 不合法），ge 大于等于 0（0 合法）。
</details>

## 2. Path 与 Query 的分工再确认

参数在路径模板里用 Path()，在问号后面用 Query()，用错了校验不生效或直接报错。

两者参数集几乎一致（数值约束、title、description、deprecated），差别在字符串校验：Path 参数是路径段，min_length 等也能用但少见。

记住 Annotated 模式统一：`Annotated[类型, 来源函数(规则)]`，后面 Body/Cookie/Header 全同构。

```python
call_id: Annotated[int, Path(gt=0)]        # 路径里
limit:   Annotated[int, Query(ge=1, le=100)] = 10  # 问号后
```

**问**：id 合法但记录不存在，返回 422 还是 404？

<details><summary>看答案</summary>
404；422 是格式/范围校验，存在性是业务校验自己抛 HTTPException。
</details>

## 3. 校验分层意识

格式层（类型、范围、长度、正则）交给框架声明式校验，非法直接 422。

业务层（记录存在、权限、状态允许）写在函数里，抛 HTTPException 给 404/403/409。

分层的好处：函数体只面对合法数据，业务代码不用先写一堆 if 挡非法输入。

**问**：limit 封顶用哪个函数？

<details><summary>看答案</summary>
查询参数用 Query(ge=1, le=100)，规则参数与 Path 相同。
</details>

## 4. 完整示例

运行 `examples/stage1/06_path_params_numeric_validations.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from typing import Annotated
from fastapi import Path, Query

@app.get("/calls/{call_id}")
def get_call(call_id: Annotated[int, Path(gt=0, title="调用记录 ID")]):
    return {"call_id": call_id}

@app.get("/calls")
def list_calls(limit: Annotated[int, Query(ge=1, le=100)] = 10):
    return {"limit": limit}
```

## 5. 常见坑

- Path/Query 用反，校验静默不生效。
- gt/ge 混淆，边界值 0 该过不过或不该过过了。
- 以为范围校验能挡住不存在的 id，忘了业务层 404。
- limit 不封顶被传天文数字。

## 6. 项目对照（agent-starter）

- 以后 /calls/{call_id}、/sessions/{session_id} 都应加 Path(gt=0)，负数 id 直接 422 不进业务代码。
- 历史列表 limit 用 Query(ge=1, le=100) 封顶，这是防滥用的基本功。
- temperature 若做查询参数，ge=0/le=2 与 LLM 接口的合法范围对齐，非法值在自家接口就拦掉。
- ⭐ 项要求落进项目：学完本节后，对照 app.py 找到对应代码行，能讲清它为什么这样写、改错会怎样，才算过关。

## 总结

一句话：**数值范围用 gt/ge/lt/le 声明在 Path/Query 里**。校验在进函数前完成，函数里拿到的永远是合法值。

## 本章自检

- [ ] 能用 Path 写数值范围校验并预判边界
- [ ] 知道 Query 数值校验与 Path 同构
- [ ] 能区分 422 格式层与 404 业务层
