# JSON 编码器 jsonable_encoder

清单：[阶段1 26-encoder](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/zh/tutorial/encoder/

## 本节目标

- 能说清哪些类型不能直接 JSON 序列化，jsonable_encoder 如何处理。
- 知道什么时候框架自动编码、什么时候必须手动调。
- 理解编码单向性与读回还原的方式，留意 Decimal 精度细节。

## 核心要点速览

<details><summary>点击展开核心要点速览</summary>

- JSON 只认 dict/list/str/int/float/bool/None；`datetime`、`UUID`、`Decimal`、`set`、Pydantic 模型都不能直接 `json.dumps`。
- `jsonable_encoder(obj)` 递归转换：datetime→ISO 字符串、UUID→字符串、set→list、模型→dict，嵌套结构一并处理。
- 典型场景：存进文档型/NoSQL 存储（只接受 JSON 类型）、写 JSON 文件、拼日志、传给只认 JSON 的下游。
- 接口直接 `return` 模型或含 datetime 的 dict 时框架自动编码，**不需要手动调**；手动调是给「不经响应通道」的场合。
- 细节：裸 `Decimal` 编成 float，模型里的 `Decimal` 字段编成字符串保精度——金额场景要留意，别默认 float。
- 转换是单向的：编码后 datetime 变字符串，读回来要靠模型校验还原（`Model.model_validate(stored)`）。
- 可传 `exclude`/`by_alias` 等参数控制字段，与 `model_dump` 的选项相通。
- 它解决的是「类型兼容」不是「校验」：数据合不合法仍靠 Pydantic 模型把关。
- 类比 Java：Jackson 的 `ObjectMapper.convertValue` 把对象转 Map，思路相同。

</details>

## 最小示例

```python
from fastapi.encoders import jsonable_encoder

task = Task(id=uuid.uuid4(), title="写周报",
            created_at=datetime.now(timezone.utc),
            price=Decimal("19.90"), tags={"work"})
stored = jsonable_encoder(task)   # 纯 dict/str/list，可 json.dumps
fake_db[stored["id"]] = stored
```

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
from fastapi.encoders import jsonable_encoder<br>
<br>
task = Task(id=uuid.uuid4(), created_at=datetime.now(),<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;price=<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">Decimal(&quot;19.90&quot;)</span>, tags={&quot;work&quot;})<br>
stored = <span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">jsonable_encoder(task)</span><br>
<span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">fake_db[stored[&quot;id&quot;]] = stored</span>
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">jsonable_encoder</b>：官方：把模型/UUID/datetime/Decimal/set 转成 JSON 兼容的 dict</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">Decimal</b>：转成 float，注意精度；金额敏感场景自己处理</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">存 JSON 型存储</b>：典型场景：存进只认 JSON 的存储前先编码</span></div>
</div>
</div>

## 项目对照（agent-starter）

- Agent 会话/任务若存 JSON 文件或文档型存储，落盘前用它编码，读回用模型 `model_validate` 还原。
- 工具结果里常混 datetime、Decimal 等类型，写日志或回前端前统一编码，避免序列化报错。
- 与 `model_dump(mode="json")` 的分工：纯模型用后者，混合结构（dict 里嵌模型、set、UUID）用 jsonable_encoder 更顺手。
- 不要在每个 return 前手动编码，框架已自动做，重复编码只添乱。

## 增补：一问一答（自测题）

1. 接口 return 含 datetime 的 dict，为什么不用手动编码？
   <details><summary>看答案</summary>
   框架响应通道自动做 JSON 编码，手动调是重复劳动。
   </details>
2. 什么场合必须手动调 jsonable_encoder？
   <details><summary>看答案</summary>
   不经响应通道时：存 JSON 型存储、写文件、拼日志、传下游。
   </details>
3. 编码后的数据读回来怎么还原成模型？
   <details><summary>看答案</summary>
   `Model.model_validate(stored)`，字符串会被校验转换回 datetime/UUID 等类型。
   </details>

## 增补：动手任务

1. 在 Windows 上按官方示例把代码抄进 `main.py`，`fastapi dev main.py` 跑起来，在 /docs 里试一次本节接口。
2. 改一处本节核心代码（参数名/类型/默认值任选），先预测返回或报错，再刷新验证。

## 总结

一句话：**jsonable_encoder 把任意对象转成 JSON 兼容结构**。响应返回框架自动做，手动存存储时才需要它。

## 延伸

下一节 27 讲 PUT 全量替换与 PATCH 部分更新的区别。
