# 额外数据类型

清单：[阶段1 12-extra-data-types](../../../fastapi-prerequisites.md#阶段-1官方教程)

官方链接：https://fastapi.tiangolo.com/tutorial/extra-data-types/

除了 str/int/float，字段还能直接标 UUID、datetime、date、timedelta、Decimal 等类型，解析与序列化全自动，非法格式 422。

## 本节目标

- 能用 UUID/datetime/timedelta 声明字段
- 知道金额用 Decimal 的原因
- 知道这些类型跨参数位置通用

## 核心要点速览

- **`UUID` 字段**：校验 UUID 格式并转 UUID 对象，做资源 id 比 str 严谨；传非法串 422。
- **`datetime` / `date` / `time`**：接受 ISO 8601 字符串（如 2026-12-18T10:00:00），转成时间对象，返回时自动转回 ISO 字符串。
- **`timedelta`**：接受秒数或 ISO 8601 时长（如 PT1H30M），适合超时、有效期字段。
- **`Decimal`**：金额类字段用它避免 float 精度问题，JSON 里以数字或字符串传输。
- **`bytes`**：JSON 里以字符串传入转 bytes；二进制大文件别走 JSON，走文件上传（第22节）。
- **`frozenset` / `set`**：集合字段去重（第10节）；**`Path`** 类型可表示文件路径（注意与 fastapi.Path 撞名，导入时改名）。
- **这些类型在路径/查询/请求体/响应里通用**，规则一致，学会一处处处可用。

## 1. 时间类类型

datetime 带时区信息时保留 tzinfo；不带时区是 naive 时间，跨系统传输建议统一带时区（UTC）。

date 只到天、time 只到时刻，选粒度匹配业务，别全用 datetime 硬凑。

timedelta 序列化为秒数（float）或 ISO 时长，取决于配置；读文档确认调用方预期。

<div class="code-annot" style="margin:0 0 18px;text-align:center">
<div style="font-family:var(--font-code);font-size:13.5px;line-height:2.1;background:var(--code-bg);border:1px solid var(--border);border-radius:12px;padding:14px 18px;overflow-x:auto;white-space:nowrap;display:inline-block;text-align:left;max-width:100%">
class CallRecord(BaseModel):<br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #3b82f6;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(59,130,246,.16);color:#3b82f6">call_id: UUID</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;<span style="border:2.5px dashed #22c55e;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(34,197,94,.16);color:#22c55e">started_at: datetime</span><br>
&nbsp;&nbsp;&nbsp;&nbsp;timeout: <span style="border:2.5px dashed #a855f7;border-radius:7px;padding:2px 6px;font-weight:700;background:rgba(168,85,247,.16);color:#a855f7">timedelta = timedelta(seconds=30)</span><br>
<br>
@app.post(&quot;/calls&quot;)<br>
def create(rec: CallRecord):<br>
&nbsp;&nbsp;&nbsp;&nbsp;return {&quot;call_id&quot;: str(rec.call_id)}
</div>
<div style="margin-top:12px;display:grid;gap:8px;line-height:1.6;text-align:left">
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #3b82f6;border-radius:5px;margin-top:4px;background:rgba(59,130,246,.25)"></span><span><b style="color:#3b82f6">UUID</b>：字符串自动转 UUID 对象，格式不对 422</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #22c55e;border-radius:5px;margin-top:4px;background:rgba(34,197,94,.25)"></span><span><b style="color:#22c55e">datetime</b>：ISO 时间字符串自动解析成 datetime，带时区更稳</span></div>
<div style="display:flex;gap:9px;align-items:flex-start"><span style="flex:none;width:16px;height:16px;border:2.5px dashed #a855f7;border-radius:5px;margin-top:4px;background:rgba(168,85,247,.25)"></span><span><b style="color:#a855f7">timedelta</b>：时长类型，传秒数或 ISO 8601 时长都能解析</span></div>
</div>
</div>

**问**：datetime 字段传什么格式？

<details><summary>看答案</summary>
ISO 8601 字符串，如 2026-12-18T10:00:00，非法格式 422。
</details>

## 2. 标识与数值类

UUID 字段在路径参数里同样可用：`/calls/{call_id}` 标 UUID，格式不对直接 422，连数据库都不用查。

Decimal 从字符串解析最精确；传 JSON 数字会先经 float 可能引入误差，金额接口约定传字符串。

大整数超出 JS 安全范围时，前端会丢精度，这类 id 用字符串传输（UUID 天然是字符串）。

```python
@app.get('/calls/{call_id}')
def get_call(call_id: UUID): ...  # 格式非法直接 422
```

**问**：金额为什么用 Decimal 不用 float？

<details><summary>看答案</summary>
float 二进制浮点有精度误差，Decimal 十进制精确。
</details>

## 3. 字节与集合类

bytes 字段在 JSON 里是字符串（按 utf-8 编码），适合小段文本型字节；真二进制走 multipart 上传。

set/frozenset 去重且无序；需要保序去重自己在 validator 里处理。

类型选得越精确，校验越靠前：能在声明层挡掉的非法数据，不要拖到业务层。

**问**：timedelta 能传哪些写法？

<details><summary>看答案</summary>
秒数数字或 ISO 8601 时长字符串如 PT1H30M。
</details>

## 4. 完整示例

运行 `examples/stage1/12_extra_data_types.py`，它用 TestClient 自测并打印结果，核心片段：

```python
from datetime import datetime, timedelta
from uuid import UUID
from pydantic import BaseModel

class CallRecord(BaseModel):
    call_id: UUID
    started_at: datetime
    timeout: timedelta = timedelta(seconds=30)

@app.post("/calls")
def create(rec: CallRecord):
    return {"call_id": str(rec.call_id), "started_at": rec.started_at.isoformat()}
```

## 5. 常见坑

- datetime 不带时区跨系统对时出错。
- 金额用 float 算出 0.30000000004。
- bytes 字段传大文件把 JSON 撑爆。
- pathlib.Path 与 fastapi.Path 撞名导入混淆。

## 6. 项目对照（agent-starter）

- 调用记录 id 用 UUID、开始时间用 datetime、LLM 超时用 timedelta，都是这一节的直接应用。
- 会话过期时间、token 有效期用 timedelta 表达，比裸 int 秒数自带单位、不易误读。
- 以后算费用/额度用 Decimal，避免 float 的 0.1+0.2 精度坑。

## 总结

一句话：**UUID、datetime、timedelta 等类型标上注解就自动解析校验**。函数里拿到的是真对象，返回时再序列化。

## 本章自检

- [ ] 能用 UUID/datetime/timedelta 声明字段
- [ ] 知道金额用 Decimal 的原因
- [ ] 知道这些类型跨参数位置通用
