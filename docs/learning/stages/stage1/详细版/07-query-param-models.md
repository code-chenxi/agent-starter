# 查询参数模型

清单：[阶段1 07-query-param-models](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/query-param-models/

查询参数一多（分页+过滤+排序七八个），逐个写在函数签名里又长又难复用。把它们收进一个 BaseModel，用 `Annotated[Model, Query()]` 一次注入。

## 本节目标

- 能定义并注入查询参数模型
- 知道 extra='forbid' 的作用
- 能判断逐个参数与模型的取舍

## 核心要点速览

- **查询参数模型 = 普通 BaseModel + `Annotated[FilterParams, Query()]`**，字段即查询参数，默认值/校验规则写在模型里。
- **模型里可用 Field 加约束**：`limit: int = Field(10, ge=1, le=100)`，和请求体字段同一套写法。
- **`model_config = ConfigDict(extra='forbid')`** 让未知查询参数直接 422，拼错参数名不再被静默忽略。
- **模型可跨接口复用**：多个列表接口共用同一套分页过滤参数，改一处全生效。
- **函数里拿到的是模型对象**：`params.limit`、`params.offset` 属性访问，有补全。
- **与逐个参数的取舍**：参数 ≤3 个逐个写更直白；成组出现、要复用、要 forbid 未知参数时用模型。
- **字段名即参数名**，要别名（如 order-by）用 Field(alias=...) 并配 populate_by_name。

## 1. 模型定义与字段约束

字段默认值、Field 约束、类型注解与请求体模型完全一致，之前学的 BaseModel 知识直接迁移。

必填查询参数在模型里就是无默认值字段，缺失 422，loc 指向 query 下的字段名。

Literal 类型可限定枚举式取值：`order_by: Literal['created_at','tool'] = 'created_at'`，非法值 422 且文档有下拉。

```python
class PageParams(BaseModel):
    model_config = ConfigDict(extra='forbid')
    limit: int = Field(10, ge=1, le=100)
    offset: int = Field(0, ge=0)
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class PageParams(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;model_config = ConfigDict(<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">extra=&quot;forbid&quot;</span>)<br>
&nbsp;&nbsp;&nbsp;&nbsp;limit: int = <span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">Field(10, ge=1, le=100)</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;offset: int = Field(0, ge=0)<br>
&nbsp;&nbsp;&nbsp;&nbsp;keyword: str | None = None<br>
<br>
@app.get(&quot;/calls&quot;)<br>
def list_calls(params: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">Annotated[PageParams, Query()]</span>):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return params.model_dump()
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">extra=&quot;forbid&quot;</b>：多传未知参数直接 422，拼写错误当场暴露</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">Field 约束</b>：默认值和范围写在一起，模型字段自带校验</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">Query() 注入模型</b>：一组查询参数打包成模型注入，约等于 Spring 的 @ModelAttribute</span></div>
</div>
</div>

![FastAPI 官方文档示意图](../assets/07-query-param-models-image01.png)

<small>图源：[FastAPI 官方文档](https://fastapi.tiangolo.com/tutorial/query-param-models/)（MIT 许可）</small>

**问**：查询参数模型怎么注入函数？

<details><summary>看答案</summary>
参数标注 Annotated[模型类, Query()]。
</details>

## 2. 注入与使用

`Annotated[PageParams, Query()]` 告诉 FastAPI：这个模型从查询字符串组装，而不是请求体——少了 Query() 它会被当请求体，这是最常见的坑。

函数内 params 是校验完毕的对象；转 dict 用 model_dump()，方便拼查询条件。

模型参数可与路径参数共存：`/sessions/{id}/messages` + PageParams 模型，没问题。

**问**：extra='forbid' 解决什么问题？

<details><summary>看答案</summary>
未知/拼错的查询参数直接 422，而不是被忽略用默认值。
</details>

## 3. 复用与演进

分页模型被多个接口共用后，加字段（如 keyword）所有接口同时获得，要确认这是否符合预期。

不同接口需要略有差异时可继承：`class CallParams(PageParams): tool: str | None = None`。

模型即文档：字段的 description 会进 /docs，分页语义写一处处处可见。

**问**：什么时候不值得用模型？

<details><summary>看答案</summary>
参数很少且不复用时，逐个写更直白。
</details>

## 4. 完整示例

运行 `examples/stage1/07_query_param_models.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from typing import Annotated
from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field

class PageParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    limit: int = Field(10, ge=1, le=100)
    offset: int = Field(0, ge=0)
    keyword: str | None = None

@app.get("/calls")
def list_calls(params: Annotated[PageParams, Query()]):
    return params.model_dump()
```

## 5. 常见坑

- 忘了 Query()，模型被当请求体，GET 带参却 422。
- 没开 extra='forbid'，拼错参数名被静默忽略。
- 把只用一次的两个参数也抽模型，过度设计。
- 继承扩展时忘了父类 extra 配置是否符合新接口。

## 6. 项目对照（agent-starter）

- Agent 调用历史、会话列表、工具列表将来都用同一套分页参数，抽 PageParams 模型复用正合适。
- extra='forbid' 能抓出调用方把 limit 拼成 limt 的错误，而不是默默返回默认 10 条让人困惑。
- 排序字段 order_by 若限定取值，可在模型里用 Literal['time','tool'] 约束。

## 总结

一句话：**一组查询参数打包成 BaseModel，用 Annotated[..., Query()] 注入**。分页参数这类组合复用最划算，extra=forbid 防拼写错误。

## 本章自检

- [ ] 能定义并注入查询参数模型
- [ ] 知道 extra='forbid' 的作用
- [ ] 能判断逐个参数与模型的取舍
