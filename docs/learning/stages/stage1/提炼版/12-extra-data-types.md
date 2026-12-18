# 额外数据类型（清单 阶段1 12-extra-data-types）

官方链接：https://fastapi.tiangolo.com/tutorial/extra-data-types/

除了 str/int/float，字段还能直接标 UUID、datetime、date、timedelta、Decimal 等类型，解析与序列化全自动，非法格式 422。

## 核心要点

- **`UUID` 字段**：校验 UUID 格式并转 UUID 对象，做资源 id 比 str 严谨；传非法串 422。
- **`datetime` / `date` / `time`**：接受 ISO 8601 字符串（如 2026-12-18T10:00:00），转成时间对象，返回时自动转回 ISO 字符串。
- **`timedelta`**：接受秒数或 ISO 8601 时长（如 PT1H30M），适合超时、有效期字段。
- **`Decimal`**：金额类字段用它避免 float 精度问题，JSON 里以数字或字符串传输。
- **`bytes`**：JSON 里以字符串传入转 bytes；二进制大文件别走 JSON，走文件上传（第22节）。
- **`frozenset` / `set`**：集合字段去重（第10节）；**`Path`** 类型可表示文件路径（注意与 fastapi.Path 撞名，导入时改名）。
- **这些类型在路径/查询/请求体/响应里通用**，规则一致，学会一处处处可用。

## 最小示例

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

完整可运行示例：`examples/stage1/12_extra_data_types.py`（TestClient 自测，直接运行看输出）。

## 项目对照（agent-starter）

- 调用记录 id 用 UUID、开始时间用 datetime、LLM 超时用 timedelta，都是这一节的直接应用。
- 会话过期时间、token 有效期用 timedelta 表达，比裸 int 秒数自带单位、不易误读。
- 以后算费用/额度用 Decimal，避免 float 的 0.1+0.2 精度坑。

## 自测题

1. datetime 字段传什么格式？
   <details><summary>看答案</summary>
   ISO 8601 字符串，如 2026-12-18T10:00:00，非法格式 422。
   </details>
2. 金额为什么用 Decimal 不用 float？
   <details><summary>看答案</summary>
   float 二进制浮点有精度误差，Decimal 十进制精确。
   </details>
3. timedelta 能传哪些写法？
   <details><summary>看答案</summary>
   秒数数字或 ISO 8601 时长字符串如 PT1H30M。
   </details>
